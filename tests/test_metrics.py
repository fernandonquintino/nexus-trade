"""Metric tests: drawdown, undefined metrics and summary consistency (synthetic data)."""

import math

import pandas as pd
import pytest

from conftest import DAY, bar_index, config, make_session, make_signals
from nexus_trade.backtest import run_backtest
from nexus_trade.metrics import daily_performance, max_drawdown, sharpe_ratio, summarize


def metric(summary: pd.DataFrame, name: str):
    return summary.set_index("metric").loc[name, "value"]


def test_max_drawdown_hand_computed():
    equity = pd.Series([100.0, 120.0, 90.0, 130.0, 110.0])
    dd_brl, dd_pct = max_drawdown(equity, initial_capital=100.0)
    assert dd_brl == pytest.approx(30.0)  # 120 -> 90
    assert dd_pct == pytest.approx(0.25)  # 30 / 120


def test_max_drawdown_counts_initial_capital_as_first_peak():
    equity = pd.Series([95.0, 90.0, 99.0])
    assert max_drawdown(equity, initial_capital=100.0) == pytest.approx((10.0, 0.10))


def test_summary_with_no_trades_reports_undefined_not_zero():
    data = make_session()
    summary = summarize(run_backtest(data, make_signals(data, {}), config()))
    assert metric(summary, "Completed trades") == 0
    for name in ["Win rate", "Average winning trade", "Average losing trade",
                 "Average net P&L per trade", "Profit factor", "Sharpe ratio",
                 "Average trade duration", "Profitable trading days"]:
        assert metric(summary, name) is None, name
    assert metric(summary, "Maximum drawdown") == 0.0
    assert metric(summary, "Total return") == 0.0


def test_profit_factor_is_infinite_without_losses(step_up_session):
    data = step_up_session
    signals = make_signals(data, {f"{DAY} 10:30": 1, f"{DAY} 11:00": -1})
    summary = summarize(run_backtest(data, signals, config()))
    assert math.isinf(metric(summary, "Profit factor"))
    assert metric(summary, "Win rate") == 1.0
    assert metric(summary, "Average losing trade") is None
    assert metric(summary, "Net P&L (after execution costs)") == pytest.approx(1000.0)


def test_summary_reconciles_with_trades():
    # Trade 1: 1,000 shares 10.00 -> 11.00 (+1,000). Cash is then 11,000, so
    # trade 2 buys 1,100 shares at 10.00 and sells at 9.50 (-550).
    prices = [10.0] * 84
    for i in range(bar_index("11:05"), bar_index("12:00")):
        prices[i] = 11.0
    for i in range(bar_index("13:05"), 84):
        prices[i] = 9.5
    data = make_session(opens=prices, closes=prices)
    signals = make_signals(data, {f"{DAY} 10:30": 1, f"{DAY} 11:00": -1,
                                  f"{DAY} 12:30": 1, f"{DAY} 13:00": -1})
    result = run_backtest(data, signals, config())
    summary = summarize(result)
    assert metric(summary, "Completed trades") == 2
    assert metric(summary, "Win rate") == pytest.approx(0.5)
    assert metric(summary, "Profit factor") == pytest.approx(1000.0 / 550.0)
    assert metric(summary, "Net P&L (after execution costs)") == pytest.approx(450.0)
    daily = daily_performance(result)
    assert daily["pnl"].sum() == pytest.approx(result.trades["net_pnl"].sum())


def test_sharpe_requires_enough_observations_and_variability():
    assert sharpe_ratio(pd.Series([0.01] * 5))[0] is None
    assert sharpe_ratio(pd.Series([0.0] * 30))[0] is None  # no variability
    value, _ = sharpe_ratio(pd.Series([0.01, -0.005] * 15))
    assert value is not None and value > 0
