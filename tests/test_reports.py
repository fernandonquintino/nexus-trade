"""Strategy registry, taxes, broker forced close and Markdown reports (SYNTHETIC data only)."""

import shutil
import subprocess
from datetime import date

import numpy as np
import pandas as pd
import pytest

from conftest import DAY, DAY2, TZ, make_session
from nexus_trade import strategies
from nexus_trade.backtest import BacktestConfig, BacktestResult, CostModel, run_backtest
from nexus_trade.data import PROJECT_ROOT
from nexus_trade.experiment import Experiment, report_path, run_experiment, write_report
from nexus_trade.market import WIN
from nexus_trade.strategies import (
    STRATEGIES,
    check_no_lookahead,
    get_spec,
    moving_average_crossover,
    register,
    run_strategy,
    strategy_slug,
)
from nexus_trade.taxes import after_tax_equity, day_trade_taxes

# --------------------------------------------------------------------------- strategies


def test_strategies_package_discovers_modules_and_keeps_old_imports():
    assert STRATEGIES["moving_average_crossover"] is moving_average_crossover
    assert callable(run_strategy) and callable(check_no_lookahead)
    spec = get_spec(moving_average_crossover)
    assert spec.slug_prefix == "moving_average" and "crossover" in spec.description.lower()


@pytest.mark.parametrize(("params", "slug"), [
    ({}, "moving_average_sw_9_lw_21"),
    ({"short_window": 9, "long_window": 21}, "moving_average_sw_9_lw_21"),
    ({"short_window": 5, "long_window": 30, "reset_each_session": True},
     "moving_average_sw_5_lw_30_rs"),
    ({"reset_each_session": False}, "moving_average_sw_9_lw_21"),
])
def test_report_slug_lists_parameters(params, slug):
    assert strategy_slug("moving_average_crossover", params) == slug


def test_register_requires_an_abbreviation_for_every_parameter():
    def needs_abbr(data, window=3):
        return pd.DataFrame({"signal": 0}, index=data.index)

    with pytest.raises(ValueError, match="abbreviation"):
        register("tmp_strategy", "tmp", "test", {})(needs_abbr)
    try:
        register("tmp_strategy", "tmp", "test", {"window": "w"})(needs_abbr)
        assert strategy_slug("tmp_strategy", {"window": 0.5}) == "tmp_w_0p5"
    finally:
        strategies.STRATEGIES.pop("tmp_strategy", None)
        strategies.SPECS.pop("tmp_strategy", None)


# --------------------------------------------------------------------------- taxes


def fake_result(session_pnls: dict[str, float], initial: float = 10_000.0) -> BacktestResult:
    """A minimal result: one bar per session (equity after that session) and one trade each."""
    days = sorted(session_pnls)
    index = pd.DatetimeIndex([pd.Timestamp(f"{d} 17:00", tz=TZ) for d in days], name="timestamp")
    pnl = np.array([session_pnls[d] for d in days])
    portfolio = pd.DataFrame({"session": [date.fromisoformat(d) for d in days],
                              "equity": initial + np.cumsum(pnl)}, index=index)
    trades = pd.DataFrame({"session": portfolio["session"].to_numpy(), "net_pnl": pnl})
    config = BacktestConfig(initial_capital=initial, costs=CostModel(0, 0, 0))
    return BacktestResult(portfolio, trades, pd.DataFrame(), pd.DataFrame(), config)


def test_day_trade_taxes_follow_the_monthly_rules():
    result = fake_result({
        "2026-01-05": 1000.0, "2026-01-06": -200.0,   # Jan: +800, IRRF 10, tax 160, DARF 150
        "2026-02-02": -500.0,                         # Feb: loss carried 500
        "2026-03-02": 600.0, "2026-03-03": -50.0,     # Mar: +550 - 500 = 50 taxable, tax 10,
                                                      #      IRRF 6 used, 4 < R$ 10 deferred
        "2026-04-01": 100.0,                          # Apr: tax 20 - IRRF 1 + 4 deferred = 23
        "2026-05-04": 300.0, "2026-05-05": -400.0,    # May: -100, IRRF 3 left as credit
    })
    t = day_trade_taxes(result)
    jan, feb, mar, apr, may = (t.loc[pd.Period(m, "M")] for m in
                               ("2026-01", "2026-02", "2026-03", "2026-04", "2026-05"))
    assert (jan.tax_due, jan.irrf_withheld, jan.darf_paid) == pytest.approx((160, 10, 150))
    assert (feb.loss_carry_out, feb.darf_paid) == pytest.approx((500, 0))
    assert (mar.taxable, mar.tax_due, mar.irrf_credit_used) == pytest.approx((50, 10, 6))
    assert (mar.darf_paid, mar.darf_deferred, mar.loss_carry_out) == pytest.approx((0, 4, 0))
    assert (apr.tax_due, apr.darf_paid, apr.darf_deferred) == pytest.approx((20, 23, 0))
    assert (may.loss_carry_out, may.irrf_credit_out, may.darf_paid) == pytest.approx((100, 3, 0))
    assert t["tax_paid"].sum() == pytest.approx(t["irrf_withheld"].sum() + t["darf_paid"].sum())
    # Total paid = tax due + credit left - deferred liability.
    assert t["tax_paid"].sum() == pytest.approx(t["tax_due"].sum() + 3)
    equity = after_tax_equity(result, t)
    assert equity.iloc[-1] == pytest.approx(result.portfolio["equity"].iloc[-1]
                                            - t["tax_paid"].sum())
    assert equity.iloc[0] == pytest.approx(10_000 + 1000 - 10)  # IRRF at the session end


def test_losses_only_pay_no_tax_but_irrf_is_withheld():
    t = day_trade_taxes(fake_result({"2026-01-05": 100.0, "2026-01-06": -300.0}))
    row = t.iloc[0]
    assert (row.tax_due, row.darf_paid, row.irrf_withheld) == pytest.approx((0, 0, 1))
    assert (row.loss_carry_out, row.irrf_credit_out) == pytest.approx((200, 1))


# --------------------------------------------------------------------------- forced close


def win_session(day=DAY, price=100_000.0):
    return make_session(day=day, n=113, start="09:00", price=price)


@pytest.mark.parametrize(("broker_time", "flatten", "charged"),
                         [("17:50", "18:00", True), ("18:10", "18:00", False),
                          (None, "18:00", False)])
def test_broker_forced_close_fee_only_when_configured(broker_time, flatten, charged):
    data = win_session()
    target = pd.DataFrame({"target": np.nan}, index=data.index)
    target.iloc[0, 0] = 1
    fee = 20.0 if broker_time else 0.0
    cfg = BacktestConfig(initial_capital=10_000.0, costs=CostModel(0, 0, 0), instrument=WIN,
                         entry_cutoff="17:30", flatten_time=flatten,
                         forced_close_fee_per_unit=fee, broker_close_time=broker_time)
    trade = run_backtest(data, target, cfg).trades.iloc[0]
    assert trade["exit_reason"] == ("broker_forced_close" if charged else "session_close")
    assert trade["fees"] == pytest.approx(20.0 if charged else 0.0)
    assert trade["net_pnl"] == pytest.approx(-20.0 if charged else 0.0)


def test_forced_close_fee_needs_the_broker_time():
    with pytest.raises(ValueError, match="broker_close_time"):
        BacktestConfig(initial_capital=1.0, costs=CostModel(0, 0, 0),
                       forced_close_fee_per_unit=20.0)


# --------------------------------------------------------------------------- experiment


def test_win_preset_converts_ticks_and_per_side_fees():
    exp = Experiment.win("2026-06-01", "2026-12-16")
    costs = exp.costs()
    assert WIN.ticks_to_points(0.5) == 2.5 and costs.slippage_points == 2.5
    assert costs.per_unit == pytest.approx(0.25)
    assert exp.with_(slippage_ticks_per_side=2).costs().slippage_points == 10
    assert report_path(exp).relative_to(PROJECT_ROOT).as_posix() == (
        "outputs/reports/WIN_N_5m/moving_average_sw_9_lw_21_rs.md")
    # Session rules relative to each session's official close (WIN hours changed over time).
    config = exp.backtest_config()
    assert (config.entry_cutoff_before_close, config.flatten_before_close) == (55, 25)
    fixed = exp.with_(entry_cutoff_before_close=None, flatten_before_close=None)
    assert not fixed.backtest_config().relative_session_times


def test_write_report_from_a_file_source(tmp_path):
    rng = np.random.default_rng(3)
    days = [DAY, DAY2, "2026-10-07", "2026-11-03", "2026-11-04"]
    bars = pd.concat([win_session(day=d) for d in days]).drop(columns="session")
    walk = 100_000 + 5 * np.cumsum(rng.integers(-4, 5, len(bars)))
    bars["open"], bars["close"] = walk, np.roll(walk, -1)
    bars["high"] = bars[["open", "close"]].max(axis=1) + 5
    bars["low"] = bars[["open", "close"]].min(axis=1) - 5
    file = tmp_path / "synthetic_win.csv"
    bars.reset_index().to_csv(file, index=False)

    exp = Experiment.win(DAY, "2026-11-04", symbol="TEST$N", source="file", data_file=str(file),
                         warmup_days=0, params={"short_window": 3, "long_window": 8,
                                                "reset_each_session": True})
    res = run_experiment(exp)
    assert len(res.result.trades) > 0 and len(res.taxes) == 2
    path = write_report(res, root=tmp_path / "reports")
    assert path == tmp_path / "reports" / "TEST_N_5m" / "moving_average_sw_3_lw_8_rs.md"
    text = path.read_text(encoding="utf-8")
    for needle in ("2026-10-05 to 2026-11-04", "`short_window` | `3`", "## Results before tax",
                   "## Results after tax", "## Monthly evolution", "| 2026-10 |", "| 2026-11 |"):
        assert needle in text, needle
    images = [line.split("](")[1].rstrip(")") for line in text.splitlines()
              if line.startswith("![")]
    assert len(images) >= 6
    assert all((path.parent / image).is_file() for image in images)
    before = res.summary.set_index("metric").loc["Net P&L (after execution costs)", "value"]
    assert f"R$ {before:,.2f}" in text


# --------------------------------------------------------------------------- repository


@pytest.mark.skipif(shutil.which("git") is None or not (PROJECT_ROOT / ".git").exists(),
                    reason="not a git checkout")
def test_notebook_outputs_are_stripped_on_commit():
    """Notebooks keep outputs locally; the nbstripout git filter keeps them out of commits.

    Fails on a clone where `nbstripout --install` was not run (see README setup).
    """
    attributes = (PROJECT_ROOT / ".gitattributes").read_text(encoding="utf-8")
    assert "*.ipynb filter=nbstripout" in attributes
    clean = subprocess.run(["git", "config", "--get", "filter.nbstripout.clean"],
                           cwd=PROJECT_ROOT, capture_output=True, text=True).stdout.strip()
    assert clean, "run `nbstripout --install` in this clone (see README setup)"
