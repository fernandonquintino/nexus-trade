"""Research runner, splits and new metrics on SYNTHETIC data."""

import json
import math

import numpy as np
import pandas as pd
import pytest

from conftest import DAY, DAY2, TZ, targets_at, win_bars, win_config
from nexus_trade.backtest import run_backtest
from nexus_trade.experiment import Experiment
from nexus_trade.metrics import (
    annualized_return,
    calmar_ratio,
    compact_metrics,
    monthly_pnl,
    sortino_ratio,
    summarize,
)
from nexus_trade.research import (
    Split,
    baseline_experiments,
    chronological_splits,
    evaluate_frozen,
    experiment_from_record,
    experiment_record,
    experiments_by_id,
    experiments_for,
    freeze_selection,
    heatmap_table,
    period_comparison,
    run_grid,
    run_id,
    select_candidates,
    sma_full_grid,
    sma_pairs,
    sma_quick_grid,
    strategy_presets,
)

DAYS = ["2026-10-05", "2026-10-06", "2026-10-07", "2026-10-08"]


def study_data(seed: int = 2) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    frames = []
    for day in DAYS:
        closes = 100_000 + np.round(np.cumsum(rng.normal(0, 30, 113)) / 5) * 5
        frame = win_bars(day, closes=closes, opens=np.r_[closes[0], closes[:-1]])
        frame["high"] = frame[["open", "close"]].max(axis=1) + 10
        frame["low"] = frame[["open", "close"]].min(axis=1) - 10
        frames.append(frame)
    data = pd.concat(frames)
    data["contract"] = 0
    return data


def base() -> Experiment:
    return Experiment.win(DAYS[0], DAYS[-1], source="file", data_file="synthetic.csv")


def test_grid_enumeration():
    assert len(sma_pairs()) == 87
    assert len(sma_full_grid()) == 174
    assert 2 * len(sma_full_grid()) == 348  # two bar sizes before feasibility filtering
    assert len(sma_quick_grid()) == 24
    presets = strategy_presets()
    assert set(presets) == {"moving_average_crossover", "ema_crossover", "donchian_breakout",
                            "bollinger_reversion", "rsi_reversion", "opening_range_breakout",
                            "opening_gap_reversal"}
    assert all(p["short_window"] < p["long_window"] for p in sma_full_grid())


def test_run_id_is_deterministic_and_record_round_trips():
    exp = base()
    split = Split("development", pd.Timestamp(DAYS[0]).date(), pd.Timestamp(DAYS[1]).date())
    assert run_id(exp, split) == run_id(base(), split)
    assert run_id(exp, split) != run_id(exp.with_(params={"short_window": 5,
                                                          "long_window": 21}), split)
    # Defaults spelled out or not: the same configuration.
    explicit = exp.with_(params={**exp.params, "reset_on_roll": False, "legacy_equality": False})
    assert run_id(explicit, split) == run_id(exp, split)
    assert experiment_from_record(experiment_record(exp)).slug == exp.slug


def test_run_grid_statuses(tmp_path):
    data = study_data()
    split = Split("development", pd.Timestamp(DAYS[0]).date(), pd.Timestamp(DAYS[-1]).date())
    sma = experiments_for(base(), "moving_average_crossover", [
        {"short_window": 9, "long_window": 21, "reset_each_session": False},
        {"short_window": 50, "long_window": 200, "reset_each_session": True},  # needs 202 bars
        {"short_window": 21, "long_window": 9},  # invalid
        {"short_window": 9, "long_window": 21, "reset_each_session": False},  # duplicate
    ])
    gap = experiments_for(base(), "opening_gap_reversal", [{"min_gap": 100_000.0}])  # no gaps
    grid = run_grid(sma + gap, {"5m": data}, split, study="test", out_dir=tmp_path,
                    progress=False)
    assert grid.results["status"].tolist() == ["ok", "skipped", "invalid", "duplicate",
                                               "ok_no_trades"]
    assert "entry cutoff" in grid.results.loc[1, "reason"]
    assert "short_window" in grid.results.loc[2, "reason"]
    assert grid.trials == 4
    assert (tmp_path / "test" / "development" / "results.csv").exists()
    lines = (tmp_path / "test" / "development" / "runs.jsonl").read_text().splitlines()
    assert len(lines) == 5


def test_run_grid_records_failures(monkeypatch):
    import nexus_trade.research as research

    def broken(*args, **kwargs):
        raise RuntimeError("engine exploded")

    monkeypatch.setattr(research, "run_backtest", broken)
    data = study_data()
    split = Split("development", pd.Timestamp(DAYS[0]).date(), pd.Timestamp(DAYS[-1]).date())
    grid = run_grid(baseline_experiments(base())[:2], {"5m": data}, split, out_dir=None,
                    progress=False)
    assert (grid.results["status"] == "failed").all()
    assert grid.results["reason"].str.contains("engine exploded").all()
    with pytest.raises(RuntimeError):
        run_grid(baseline_experiments(base())[:1], {"5m": data}, split, out_dir=None,
                 progress=False, raise_errors=True)


def test_split_isolation_no_pre_start_positions_or_pnl():
    data = study_data()
    first_two = Split("a", pd.Timestamp(DAYS[0]).date(), pd.Timestamp(DAYS[1]).date())
    last_two = Split("b", pd.Timestamp(DAYS[2]).date(), pd.Timestamp(DAYS[3]).date())
    exps = baseline_experiments(base())
    keep = lambda e: True  # noqa: E731
    late = run_grid(exps, {"5m": data}, last_two, out_dir=None, progress=False, keep=keep)
    for art in late.artifacts.values():
        result = art["result"]
        assert result.portfolio.index[0] >= pd.Timestamp(f"{DAYS[2]} 09:00", tz=TZ)
        # Fresh account at the split start: no position, no P&L carried in.
        assert result.portfolio["equity"].iloc[0] == 10_000
        assert result.portfolio["realized_pnl"].iloc[0] == 0
        assert (result.trades["session"] >= pd.Timestamp(DAYS[2]).date()).all()
    early = run_grid(exps, {"5m": data}, first_two, out_dir=None, progress=False)
    assert set(early.results["run_id"]).isdisjoint(late.results["run_id"])


def test_chronological_splits_follow_the_data():
    data = study_data()
    splits = chronological_splits(data)  # four sessions: proportional fallback
    assert [s.name for s in splits.values()] == ["development", "holdout"]
    ordered = list(splits.values())
    assert all(a.end < b.start for a, b in zip(ordered, ordered[1:], strict=False))
    calendar = pd.DataFrame({"session": pd.bdate_range("2022-01-03", "2026-12-16").date})
    splits = chronological_splits(calendar)
    assert [str(s.start) for s in splits.values()] == ["2022-01-03", "2025-01-01"]
    assert [str(s.end) for s in splits.values()] == ["2024-12-31",
                                                       "2026-12-16"]  # clipped to the data


def test_selection_freeze_and_holdout_guard(tmp_path):
    data = study_data()
    split = Split("development", pd.Timestamp(DAYS[0]).date(), pd.Timestamp(DAYS[-1]).date())
    exps = experiments_for(base(), "moving_average_crossover",
                           [{"short_window": s, "long_window": lw}
                            for s, lw in [(3, 9), (3, 13), (5, 9), (5, 13)]])
    grid = run_grid(exps, {"5m": data}, split, out_dir=None, progress=False)
    from nexus_trade.research import SelectionRule
    chosen = select_candidates(grid.results, SelectionRule(min_trades=1, top=2))
    assert len(chosen) <= 2 and "score" in chosen
    path = freeze_selection(chosen, experiments_by_id(exps, split), tmp_path / "sel.json",
                            trials=grid.trials)
    frozen = json.loads(path.read_text())
    assert frozen["trials_on_development"] == 4
    with pytest.raises(ValueError, match="never on development"):
        evaluate_frozen(path, {"5m": data}, split)
    with pytest.raises(FileNotFoundError):
        evaluate_frozen(tmp_path / "missing.json", {"5m": data},
                        Split("holdout", split.start, split.end))
    rerun = evaluate_frozen(path, {"5m": data}, Split("holdout", split.start, split.end),
                            out_dir=None, progress=False)
    assert len(rerun.results) == len(chosen)


def test_heatmap_marks_skipped_cells_and_leaves_untested_blank():
    results = pd.DataFrame({
        "p_short_window": [3, 3, 5], "p_long_window": [9, 13, 9],
        "status": ["ok", "skipped", "ok"], "net_pnl": [10.0, np.nan, -5.0],
    })
    values, status = heatmap_table(results)
    assert values.loc[3, 9] == 10.0 and np.isnan(values.loc[3, 13])
    assert status.loc[3, 13] == "skipped"
    assert pd.isna(status.loc[5, 13])  # not tested: no status at all


# --------------------------------------------------------------------------- metrics


def test_sortino_calmar_and_annualized_return():
    returns = pd.Series([0.01, -0.02, 0.03, 0.0] * 10)
    value, _ = sortino_ratio(returns)
    downside = math.sqrt((returns.clip(upper=0) ** 2).mean())
    assert value == pytest.approx(returns.mean() / downside * math.sqrt(252))
    assert sortino_ratio(pd.Series([0.01] * 30))[0] == math.inf
    assert sortino_ratio(pd.Series([0.0] * 30))[0] is None
    assert sortino_ratio(pd.Series([0.01] * 5))[0] is None  # too short
    annual, _ = annualized_return(10_000, 11_000, 252)
    assert annual == pytest.approx(0.10)
    assert annualized_return(10_000, -5, 252)[0] is None
    assert calmar_ratio(0.10, 0.05)[0] == pytest.approx(2.0)
    assert calmar_ratio(0.10, 0.0)[0] is None


def test_summary_payoff_months_and_compact_metrics():
    day1, day2 = win_bars(DAY), win_bars(DAY2)
    day1.loc[pd.Timestamp(f"{DAY} 11:05", tz=TZ):, ["open", "high", "low", "close"]] = 100_100.0
    data = pd.concat([day1, day2])
    target = pd.Series(np.nan, index=data.index)
    target[pd.Timestamp(f"{DAY} 10:00", tz=TZ)] = 1  # +100 points
    target[pd.Timestamp(f"{DAY} 12:00", tz=TZ)] = 0
    signals = pd.DataFrame({"target": target, "signal": 0})
    result = run_backtest(data, signals, win_config())
    summary = summarize(result).set_index("metric")["value"]
    assert summary["Payoff ratio"] is None  # no losing trade
    assert summary["Executions (filled orders)"] == 2
    assert summary["Profitable months"] == 1.0
    assert monthly_pnl(result).iloc[0] == pytest.approx(20.0 - 0.5)
    compact = compact_metrics(result)
    assert compact["trades"] == 1 and compact["net_pnl"] == pytest.approx(19.5)
    assert compact["avg_duration_min"] == pytest.approx(120.0)
    assert compact["net_long"] == pytest.approx(19.5) and compact["net_short"] == 0.0


def test_zero_trade_run_has_undefined_ratios_not_zeros():
    data = win_bars()
    result = run_backtest(data, targets_at(data, {}), win_config())
    summary = summarize(result).set_index("metric")["value"]
    assert summary["Completed trades"] == 0
    assert summary["Profit factor"] is None
    assert summary["Win rate"] is None
    assert summary["Payoff ratio"] is None


def test_period_comparison_matches_configurations_on_rate_metrics():
    def frame(rows):
        return pd.DataFrame(rows, columns=["strategy", "slug", "timeframe", "slippage_points",
                                           "status", "net_pnl", "trades_per_month",
                                           "pnl_per_month", "return_per_month",
                                           "annual_return", "sharpe", "profit_factor",
                                           "profitable_months", "max_drawdown_pct"])
    dev = frame([["sma", "a", "5m", 2.5, "ok", 3600.0, 12.0, 100.0, 0.01, 0.12, 0.7, 1.2, 0.6,
                  0.1],
                 ["rsi", "b", "5m", 2.5, "ok", 900.0, 30.0, 25.0, 0.0025, 0.03, 0.2, 1.0, 0.5,
                  0.2]])
    hold = frame([["rsi", "b", "5m", 2.5, "ok", -470.0, 31.0, -20.0, -0.002, -0.024, -0.3,
                   0.9, 0.4, 0.15],
                  ["sma", "a", "5m", 2.5, "ok", 2350.0, 11.0, 100.0, 0.01, 0.12, 0.6, 1.2, 0.5,
                   0.05]])
    table = period_comparison(dev, hold)
    assert list(table["slug"]) == ["a", "b"]  # order of the first period
    assert list(table["pnl_per_month_holdout"]) == [100.0, -20.0]
    assert "net_pnl_holdout" not in table  # totals depend on the period length


def test_study_summary_with_holdout_section(tmp_path):
    from types import SimpleNamespace

    from nexus_trade.research import SelectionRule, StudyData
    from nexus_trade.study_report import StudySummary, write_study_summary

    data = study_data()
    days = [pd.Timestamp(d).date() for d in DAYS]
    dev, hold = Split("development", days[0], days[1]), Split("holdout", days[2], days[3])
    exps = baseline_experiments(base())
    frames = {"5m": data}
    baseline = run_grid(exps, frames, dev, out_dir=None, progress=False, keep=lambda e: True)
    later = run_grid(exps, frames, hold, out_dir=None, progress=False, keep=lambda e: True)
    report = SimpleNamespace(summary=lambda: "synthetic data")
    summary = StudySummary(
        title="Synthetic study", symbol="TEST$N",
        data={"5m": StudyData(data, report, None, [])},
        splits={"development": dev, "holdout": hold}, evaluated=dev, baseline=baseline,
        grids={}, candidates=baseline.results.iloc[:0].assign(score=[]),
        rule=SelectionRule(), holdout_split=hold,
        holdout={"Baselines": (baseline.results, later)})
    path = write_study_summary(summary, tmp_path)
    text = path.read_text(encoding="utf-8")
    assert "## Holdout: 2026-10-07 to 2026-10-08" in text
    assert "Return / month (dev) | Return / month (holdout)" in text
    assert (tmp_path / "figures" / "baselines_per_month.png").exists()
    assert (tmp_path / "figures" / "baselines_equity_5m.png").exists()
