"""Robustness analysis, regimes and tax accounting on SYNTHETIC data only."""

import numpy as np
import pandas as pd
import pytest

from conftest import win_bars, win_config
from nexus_trade import analysis as an
from nexus_trade.backtest import run_backtest
from nexus_trade.regimes import daily_features, fit_terciles, range_levels
from nexus_trade.strategies import run_strategy
from nexus_trade.taxes import TaxAccount, darf_due_dates, tax_cash_flows, taxes_from_daily


def random_walk(days: int, seed: int = 1, step: float = 40.0) -> pd.DataFrame:
    """SYNTHETIC WIN sessions (business days from 2026-03-02), random-walk closes."""
    rng = np.random.default_rng(seed)
    frames, price = [], 100_000.0
    for day in pd.bdate_range("2026-03-02", periods=days):
        moves = np.round(rng.normal(0, step, 113) / 5) * 5
        closes = price + np.cumsum(moves)
        opens = np.r_[price, closes[:-1]]
        highs = np.maximum(opens, closes) + 5 * rng.integers(0, 6, 113)
        lows = np.minimum(opens, closes) - 5 * rng.integers(0, 6, 113)
        frames.append(win_bars(str(day.date()), closes=list(closes), opens=list(opens),
                               highs=list(highs), lows=list(lows)))
        price = closes[-1] + 5 * rng.integers(-20, 21)
    data = pd.concat(frames)
    data["contract"] = 0
    return data


def daily_net(result, sessions) -> pd.Series:
    return an.daily_from_trades(result.trades, sessions)


# --------------------------------------------------------------------------- taxes


def series(values: dict) -> pd.Series:
    s = pd.Series(values, dtype=float)
    s.index = pd.to_datetime(s.index).date
    return s


def test_irrf_credit_is_refunded_at_year_end_not_carried():
    # December: +R$ 100 then -R$ 100 -> IRRF R$ 1 withheld, no tax due: R$ 1 credit, refunded.
    # January: +R$ 100 -> tax 20, IRRF 1 that month only (no credit from December).
    net = series({"2025-12-01": 100.0, "2025-12-02": -100.0, "2026-01-05": 100.0})
    t = taxes_from_daily(net)
    dec, jan = t.iloc[0], t.iloc[1]
    assert dec["irrf_refund"] == pytest.approx(1.0) and dec["irrf_credit_out"] == 0
    assert jan["irrf_credit_used"] == pytest.approx(1.0)  # its own IRRF only
    assert jan["darf_paid"] == pytest.approx(19.0)


def test_irrf_credit_offsets_later_months_within_the_year():
    net = series({"2026-03-02": 100.0, "2026-03-03": -100.0, "2026-04-01": 100.0})
    t = taxes_from_daily(net)
    assert t.iloc[0]["irrf_credit_out"] == pytest.approx(1.0)
    assert t.iloc[1]["irrf_credit_used"] == pytest.approx(2.0)  # March credit + April IRRF
    assert t.iloc[1]["darf_paid"] == pytest.approx(18.0)


def test_darf_is_paid_on_the_last_session_of_the_next_month():
    days = pd.bdate_range("2026-03-02", "2026-04-30").date
    net = pd.Series(0.0, index=days)
    net.iloc[0] = 1_000.0
    t = taxes_from_daily(net)
    assert darf_due_dates(days)[pd.Period("2026-03", "M")] == pd.Timestamp("2026-04-30").date()
    flows = tax_cash_flows(net, t)
    assert flows.iloc[0] == pytest.approx(10.0)  # IRRF on the day
    assert flows.loc[pd.Timestamp("2026-04-30").date()] == pytest.approx(190.0)
    assert flows.sum() == pytest.approx(200.0)


def test_carried_loss_lowers_tax_compared_with_a_zero_start():
    net = series({"2026-03-02": 500.0})
    zero = taxes_from_daily(net)
    carried = taxes_from_daily(net, account=TaxAccount(loss_carry=300.0))
    assert zero["tax_due"].sum() == pytest.approx(100.0)
    assert carried["tax_due"].sum() == pytest.approx(40.0)


def test_portfolio_is_taxed_on_the_combined_result():
    idx = pd.to_datetime(["2026-03-02", "2026-04-01"]).date
    members = pd.DataFrame({"a": [100.0, 0.0], "b": [-100.0, 0.0]}, index=idx)
    taxes = an.tax_combined_vs_standalone(members)
    assert taxes["combined"] == 0.0 and taxes["standalone"] == pytest.approx(20.0)


def test_standalone_taxes_never_below_combined_on_random_paths():
    rng = np.random.default_rng(7)
    idx = pd.bdate_range("2024-01-01", periods=400).date
    for _ in range(50):
        members = pd.DataFrame(rng.normal(5, 80, (400, 3)), index=idx)
        taxes = an.tax_combined_vs_standalone(members)
        assert taxes["standalone"] >= taxes["combined"] - 1e-9


def test_economic_tax_matches_the_tax_table():
    rng = np.random.default_rng(3)
    idx = pd.bdate_range("2024-01-01", periods=300).date
    net = pd.Series(rng.normal(3, 60, 300), index=idx)
    table = taxes_from_daily(net)
    months = pd.PeriodIndex(pd.to_datetime(net.index), freq="M")
    econ = an.economic_tax(net.groupby(months).sum().to_numpy())
    assert econ.sum() == pytest.approx(table["tax_due"].sum())


# --------------------------------------------------------------------------- engine vs post hoc


@pytest.mark.parametrize("strategy,params,overrides", [
    ("moving_average_crossover", {"short_window": 5, "long_window": 20,
                                  "reset_each_session": True}, {}),
    ("bollinger_reversion", {"window": 20, "num_std": 1.5}, {"entries_only_when_flat": True}),
    ("opening_range_breakout", {"range_minutes": 15}, {"stop_loss_points": 150.0,
                                                       "take_profit_points": 150.0,
                                                       "max_entries_per_session": 1}),
])
@pytest.mark.parametrize("limit,losses", [(100.0, None), (None, 2), (60.0, 3)])
def test_session_limits_post_hoc_equal_the_engine(strategy, params, overrides, limit, losses):
    data = random_walk(12, seed=11)
    signals = run_strategy(strategy, data, params)
    cfg = win_config(**overrides)
    free = run_backtest(data, signals, cfg)
    engine = run_backtest(data, signals, win_config(**overrides, daily_loss_limit=limit,
                                                    max_consecutive_losses=losses))
    kept = an.trades_after_session_limits(free.trades, limit, losses)
    sessions = sorted(set(data["session"]))
    expected = an.daily_from_trades(kept, sessions)
    pd.testing.assert_series_equal(daily_net(engine, sessions), expected, check_exact=False,
                                   atol=1e-6)


def test_session_gating_post_hoc_equals_a_masked_engine_run():
    data = random_walk(10, seed=5)
    params = {"short_window": 5, "long_window": 20, "reset_each_session": False,
              "reset_on_roll": False}
    signals = run_strategy("moving_average_crossover", data, params)
    sessions = sorted(set(data["session"]))
    free = run_backtest(data, signals, win_config())
    off = set(sessions[1::3])
    masked = an.mask_sessions(signals, data, off)
    engine = run_backtest(data, masked, win_config())
    expected = daily_net(free, sessions).where(~pd.Index(sessions).isin(off), 0.0)
    pd.testing.assert_series_equal(daily_net(engine, sessions), expected, check_names=False)


# --------------------------------------------------------------------------- statistics


def test_paired_bootstrap_of_identical_series_is_exactly_zero():
    x = np.random.default_rng(0).normal(1, 10, 300)
    ci = an.bootstrap_ci(x, block=5, reps=300, y=x)
    assert ci["pnl_lo"] == ci["pnl_hi"] == 0.0


def test_paired_bootstrap_centres_on_a_known_shift():
    x = np.random.default_rng(1).normal(0, 10, 500)
    ci = an.bootstrap_ci(x + 2.0, block=5, reps=500, y=x)
    assert ci["pnl_lo"] == pytest.approx(2.0 * 21) == ci["pnl_hi"]


def test_politis_white_grows_with_autocorrelation():
    rng = np.random.default_rng(2)
    noise = rng.normal(size=2000)
    ar = np.zeros(2000)
    for t in range(1, 2000):
        ar[t] = 0.8 * ar[t - 1] + noise[t]
    assert an.politis_white_block(ar) > 3 * an.politis_white_block(noise)


def test_deflated_sharpe_falls_with_more_trials():
    x = np.random.default_rng(4).normal(0.1, 1, 750)
    trials = np.random.default_rng(5).normal(0, 0.04, 200)
    assert an.deflated_sharpe(x, trials, 2) > an.deflated_sharpe(x, trials, 200)


def test_pbo_is_low_for_a_true_edge_and_high_for_noise():
    rng = np.random.default_rng(6)
    noise = pd.DataFrame(rng.normal(0, 1, (800, 30)))
    assert 0.25 < an.pbo(noise)["pbo"] < 0.75
    edge = noise.copy()
    edge[0] += 0.5
    assert an.pbo(edge)["pbo"] < 0.05


def test_effective_trials_between_one_and_the_count():
    rng = np.random.default_rng(8)
    base = rng.normal(size=(500, 1))
    same = pd.DataFrame(base + 0.01 * rng.normal(size=(500, 10)))
    indep = pd.DataFrame(rng.normal(size=(500, 10)))
    assert an.effective_trials(same) < 1.5 and an.effective_trials(indep) > 8


def test_bh_fdr_rejects_only_small_pvalues():
    rejected = an.bh_fdr([0.001, 0.002, 0.5, 0.9, 0.04], q=0.05)
    assert rejected.tolist() == [True, True, False, False, False]


def test_breakeven_slippage_units():
    # 10 round trips = 20 executions; gross at fills 300, slippage paid 100, fees 10:
    # (300 + 100 - 10) / (20 x 0.20) = 97.5 points per execution.
    daily = pd.DataFrame({"gross": [300.0], "slippage": [100.0], "fees": [10.0],
                          "executions": [20]})
    assert an.breakeven_slippage(daily) == pytest.approx(97.5)


# --------------------------------------------------------------------------- capital


def test_capital_profile_on_a_hand_built_path():
    sessions = pd.to_datetime(["2026-03-02", "2026-03-03", "2026-03-04"]).date
    daily = pd.DataFrame({"session": sessions, "net": [-300.0, 500.0, -100.0],
                          "min_rel": [-400.0, -350.0, -150.0]})
    t = pd.Timestamp
    trades = pd.DataFrame({
        "session": sessions,
        "entry_time": [t("2026-03-02 10:00"), t("2026-03-03 10:00"), t("2026-03-04 10:00")],
        "exit_time": [t("2026-03-02 11:00"), t("2026-03-03 11:00"), t("2026-03-04 11:00")],
        "quantity": [1, 1, 1], "net_pnl": [-300.0, 500.0, -100.0]})
    cap = an.capital_profile(daily, trades, initial=500.0)
    # intraday lows of cumulative P&L: -400, -300-350 = -650, 200-150 = 50
    assert cap["required_capital"] == pytest.approx(650.0)
    assert cap["exhausted_adverse"] == sessions[1] and cap["exhausted_close"] is None
    # second entry: 500 - 300 = 200 >= 155 margin; nothing short at entry
    assert cap["shortfall_entry"] is None
    assert cap["max_dd"] == pytest.approx(300.0)


def test_portfolio_minimum_is_not_the_sum_of_member_minima():
    idx = pd.date_range("2026-03-02 10:00", periods=3, freq="5min")
    a = pd.DataFrame({"quantity": [1, 1, 0], "cum": [-100.0, 50.0, 0.0],
                      "cum_low": [-100.0, 50.0, 0.0]}, index=idx).assign(run_id="a")
    b = pd.DataFrame({"quantity": [-1, -1, 0], "cum": [60.0, -100.0, 0.0],
                      "cum_low": [60.0, -100.0, 0.0]}, index=idx).assign(run_id="b")
    port = an.portfolio_bars(pd.concat([a, b]))
    assert port["cum_low"].min() == -50.0 > -100.0 + -100.0
    assert (port["net_position"] == [0, 0, 0]).all() and port["gross_position"].max() == 2


# --------------------------------------------------------------------------- regimes and folds


def test_regime_features_use_only_earlier_sessions():
    data = random_walk(30, seed=9)
    sessions = sorted(set(data["session"]))
    full = daily_features(data)
    cut = daily_features(data[data["session"] <= sessions[25]])
    actionable = ["avg_range_points", "vol20", "trend20", "range_expansion", "gap", "volume20"]
    pd.testing.assert_frame_equal(full.loc[cut.index, actionable], cut[actionable])
    changed = data.copy()
    changed.loc[changed["session"] == sessions[-1], ["high", "low"]] += [500.0, -500.0]
    again = daily_features(changed)
    pd.testing.assert_frame_equal(again[actionable].iloc[:-1], full[actionable].iloc[:-1])


def test_terciles_are_fitted_on_training_sessions_only():
    data = random_walk(40, seed=10)
    feats = daily_features(data)
    until = sorted(set(data["session"]))[30]
    a = fit_terciles(feats, until)
    feats2 = feats.copy()
    feats2.loc[feats2.index > until, "vol20"] *= 10
    assert fit_terciles(feats2, until).edges == a.edges


def test_range_levels_scale_with_the_previous_sessions_range():
    data = random_walk(25, seed=12)
    sig = pd.DataFrame({"target": np.nan, "signal": 0}, index=data.index)
    out = range_levels(sig, data, 0.5, 2.0)
    feats = daily_features(data)
    day = sorted(set(data["session"]))[-1]
    expected = max(round(0.5 * feats.loc[day, "avg_range_points"] / 5) * 5, 5)
    row = out[data["session"] == day].iloc[0]
    assert row["stop_points"] == expected and row["target_points"] == 2 * expected
    first = out[data["session"] == sorted(set(data["session"]))[0]].iloc[0]
    assert np.isnan(first["stop_points"])  # not enough history: config levels


def test_walk_forward_folds_and_gate_fit_ignore_test_sessions():
    folds = an.half_year_folds("2023-01-01", "2024-12-31", "2022-01-01")
    assert [f.name for f in folds] == ["2023H1", "2023H2", "2024H1", "2024H2"]
    assert folds[1].train_end == pd.Timestamp("2023-06-30").date()
    rng = np.random.default_rng(13)
    idx = pd.bdate_range("2022-01-03", "2023-12-29").date
    net = pd.Series(rng.normal(0, 50, len(idx)), index=idx)
    buckets = pd.DataFrame({"vol20": rng.integers(0, 3, len(idx)).astype(float)}, index=idx)
    net[buckets["vol20"] == 0] += 30
    train = net.index <= folds[0].train_end
    gate = an.choose_gate(net[train], buckets[train], ["vol20"])
    net2 = net.copy()
    net2[~train] = 1e6
    assert an.choose_gate(net2[train], buckets[train], ["vol20"]) == gate
    assert gate is not None and 0.0 in gate["enabled"]


def test_suspension_and_period_limits_decide_from_earlier_sessions():
    idx = pd.bdate_range("2026-03-02", periods=8).date
    net = pd.Series([-50.0, -60.0, 10.0, 200.0, -10.0, 0.0, 0.0, 0.0], index=idx)
    mask = an.suspension_mask(net, window_sessions=2, threshold=0.0)
    assert mask.tolist() == [True, True, False, False, True, True, False, False]
    weekly = an.period_loss_mask(net, "W", 100.0)
    assert weekly.tolist() == [True, True, False, False, False, True, True, True]


# --------------------------------------------------------------------------- store


def test_store_slices_equal_direct_runs_and_until_guards_later_sessions(tmp_path):
    from nexus_trade import Experiment
    from nexus_trade.research import Split, load_store, research_accounting, run_store

    data = random_walk(14, seed=21)
    sessions = sorted(set(data["session"]))
    full = Split("full", sessions[0], sessions[-1])
    exps = [research_accounting(Experiment.win(str(full.start), str(full.end),
                                               strategy="moving_average_crossover",
                                               params={"short_window": 5, "long_window": 20,
                                                       "reset_each_session": True}))]
    index = run_store(exps, {"5m": data}, full, "t", workers=1, keep_bars=lambda e: True,
                      out_dir=tmp_path, progress=False)
    assert list(index["status"]) == ["ok"]
    again = run_store(exps, {"5m": data}, full, "t", out_dir=tmp_path, progress=False)
    assert len(again) == 1  # resumable: stored runs are not re-run
    cut = sessions[6]
    daily = load_store("t", "daily", index["run_id"], until=cut, out_dir=tmp_path)
    assert daily["session"].max() == cut
    bars = load_store("t", "bars", index["run_id"], until=cut, out_dir=tmp_path)
    assert max(bars.index.date) == cut
    part = Split("part", sessions[3], sessions[9])
    direct = run_backtest(data[(data["session"] >= part.start) & (data["session"] <= part.end)],
                          run_strategy("moving_average_crossover", data, exps[0].params).loc[
                              data["session"].between(part.start, part.end).to_numpy()],
                          exps[0].with_(start=str(part.start), end=str(part.end)
                                        ).backtest_config())
    stored = load_store("t", "daily", index["run_id"], until=None, out_dir=tmp_path)
    stored = stored.set_index("session")["net"]
    window = [s for s in sessions if part.start <= s <= part.end]
    pd.testing.assert_series_equal(stored.loc[window], an.daily_from_trades(direct.trades, window),
                                   check_names=False)
