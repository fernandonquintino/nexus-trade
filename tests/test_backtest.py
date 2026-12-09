"""Engine tests on synthetic data with hand-computed expected values."""

import pandas as pd
import pytest

from conftest import DAY, DAY2, TZ, bar_index, config, make_session, make_signals
from nexus_trade.backtest import CostModel, run_backtest

ENTRY_EXIT = {f"{DAY} 10:30": 1, f"{DAY} 11:00": -1}  # fills at 10:35 and 11:05 opens


def ts(stamp: str) -> pd.Timestamp:
    return pd.Timestamp(stamp, tz=TZ)


def assert_accounting_invariants(result):
    p = result.portfolio
    initial = result.config.initial_capital
    assert (p["cash"] >= -1e-9).all(), "cash went negative"
    pd.testing.assert_series_equal(p["equity"], p["cash"] + p["quantity"] * p["close"],
                                   check_names=False)
    pd.testing.assert_series_equal(p["equity"], initial + p["realized_pnl"] + p["unrealized_pnl"],
                                   check_names=False)
    last_bars = p.groupby("session").tail(1)
    assert (last_bars["quantity"] == 0).all(), "position held at a session end"
    final = p["equity"].iloc[-1]
    assert final == pytest.approx(initial + result.trades["net_pnl"].sum())


def test_profitable_trade(step_up_session):
    data = step_up_session
    result = run_backtest(data, make_signals(data, ENTRY_EXIT), config())
    trade = result.trades.iloc[0]
    assert len(result.trades) == 1
    assert trade["entry_time"] == ts(f"{DAY} 10:35")  # next bar after the 10:30 signal
    assert trade["exit_time"] == ts(f"{DAY} 11:05")
    assert trade["quantity"] == 1000  # 10,000 / 10.00, multiple of 100
    assert trade["net_pnl"] == pytest.approx(1000.0)  # 1000 * (11 - 10)
    assert trade["exit_reason"] == "signal"
    assert result.portfolio["equity"].iloc[-1] == pytest.approx(11_000.0)
    assert_accounting_invariants(result)


def test_unprofitable_trade():
    prices = [10.0 if i < bar_index("11:05") else 9.0 for i in range(84)]
    data = make_session(opens=prices, closes=prices)
    result = run_backtest(data, make_signals(data, ENTRY_EXIT), config())
    trade = result.trades.iloc[0]
    assert trade["net_pnl"] == pytest.approx(-1000.0)
    assert trade["return_pct"] == pytest.approx(-0.10)
    assert result.portfolio["equity"].iloc[-1] == pytest.approx(9_000.0)
    assert_accounting_invariants(result)


def test_capital_accounting_and_transaction_costs(step_up_session):
    data = step_up_session
    costs = CostModel(fixed_per_order=5.0, proportional_bps=10.0, slippage_bps=0.0)
    result = run_backtest(data, make_signals(data, ENTRY_EXIT), config(costs=costs))
    trade = result.trades.iloc[0]
    # Sizing: (10,000 - 5) / (10 * 1.001) = 998.5 shares -> 900 (lots of 100)
    assert trade["quantity"] == 900
    # Entry: 9,000 + fees (5 + 9.00) -> cash 986.00; exit: 9,900 - fees (5 + 9.90)
    in_trade = result.portfolio.loc[ts(f"{DAY} 10:35")]
    assert in_trade["cash"] == pytest.approx(986.0)
    assert in_trade["unrealized_pnl"] == pytest.approx(900 * 10 - 9014.0)
    assert trade["fees"] == pytest.approx(14.0 + 14.9)
    assert trade["gross_pnl"] == pytest.approx(900.0)
    assert trade["net_pnl"] == pytest.approx(900.0 - 28.9)
    assert result.portfolio["cash"].iloc[-1] == pytest.approx(10_871.1)
    assert result.portfolio["cum_fees"].iloc[-1] == pytest.approx(28.9)
    assert_accounting_invariants(result)


def test_slippage_on_entry_and_exit(step_up_session):
    data = step_up_session
    costs = CostModel(fixed_per_order=0.0, proportional_bps=0.0, slippage_bps=50.0)
    result = run_backtest(data, make_signals(data, ENTRY_EXIT), config(costs=costs))
    trade = result.trades.iloc[0]
    assert trade["quantity"] == 900  # 10,000 / (10 * 1.005) = 995 -> 900
    assert trade["entry_price"] == pytest.approx(10.05)  # buy 0.5% above the open
    assert trade["exit_price"] == pytest.approx(10.945)  # sell 0.5% below the open
    assert trade["slippage_cost"] == pytest.approx(900 * 0.05 + 900 * 0.055)
    assert trade["net_pnl"] == pytest.approx(900.0 - 94.5)
    assert_accounting_invariants(result)


@pytest.mark.parametrize(
    ("lot_size", "fixed", "expected"),
    [(100, 0.0, 300), (1, 0.0, 316), (1, 10.0, 316), (100, 10.0, 300)],
)
def test_position_sizing_respects_allocation_lots_and_costs(lot_size, fixed, expected):
    data = make_session(price=30.0)
    costs = CostModel(fixed_per_order=fixed, proportional_bps=0.0, slippage_bps=0.0)
    cfg = config(capital_allocation=0.95, lot_size=lot_size, costs=costs)
    result = run_backtest(data, make_signals(data, ENTRY_EXIT), cfg)
    # budget 9,500 -> 316.67 shares (fixed 10: 316.33) at R$ 30
    assert result.trades.iloc[0]["quantity"] == expected


def test_execution_uses_next_bar_open_not_signal_close():
    # Signal bar 10:30 closes at 10.00; the next bar gaps up and opens at 12.00.
    data = make_session(opens={"10:35": 12.0}, closes={"10:35": 12.0})
    result = run_backtest(data, make_signals(data, {f"{DAY} 10:30": 1}), config())
    trade = result.trades.iloc[0]
    assert trade["entry_time"] == ts(f"{DAY} 10:35")
    assert trade["entry_bar_open"] == pytest.approx(12.0)  # pays the gap: no look-ahead fill
    assert result.portfolio.loc[ts(f"{DAY} 10:30"), "quantity"] == 0  # flat on the signal bar


def test_fill_quantity_reduced_when_next_open_gaps_above_available_cash():
    # Sized at the 10.00 close (1,000 shares); the next open at 10.50 makes that unaffordable.
    data = make_session(opens={"10:35": 10.5})
    result = run_backtest(data, make_signals(data, {f"{DAY} 10:30": 1}), config())
    assert result.trades.iloc[0]["quantity"] == 900  # floor(10,000 / 10.50 / 100) * 100
    assert_accounting_invariants(result)


def test_mandatory_intraday_liquidation():
    data = pd.concat([make_session(DAY), make_session(DAY2, price=10.0)])
    result = run_backtest(data, make_signals(data, {f"{DAY} 10:30": 1}), config())
    trade = result.trades.iloc[0]
    assert len(result.trades) == 1
    assert trade["exit_time"] == ts(f"{DAY} 16:45")  # first bar at/after flatten time
    assert trade["exit_reason"] == "session_close"
    assert result.portfolio.loc[ts(f"{DAY2} 10:00"), "quantity"] == 0
    assert_accounting_invariants(result)


def test_entry_cutoff_cancels_late_entries():
    data = make_session()
    result = run_backtest(data, make_signals(data, {f"{DAY} 16:25": 1}), config())
    assert result.trades.empty
    assert result.orders.iloc[0]["reason"] == "execution bar at or after the entry cutoff"


def test_insufficient_capital():
    data = make_session(price=10.0)
    result = run_backtest(data, make_signals(data, ENTRY_EXIT), config(initial_capital=500.0))
    assert result.trades.empty  # one lot of 100 costs R$ 1,000
    assert result.orders.iloc[0]["reason"] == "insufficient capital for one lot"
    assert (result.portfolio["equity"] == 500.0).all()


def test_incomplete_session_is_not_traded():
    truncated = make_session(DAY, n=bar_index("15:00"))  # data ends at 14:55: no 16:45 bar
    data = pd.concat([truncated, make_session(DAY2)])
    signals = make_signals(data, {f"{DAY} 10:30": 1, f"{DAY2} 10:30": 1})
    result = run_backtest(data, signals, config())
    assert list(result.trades["session"]) == [pd.Timestamp(DAY2).date()]
    assert result.orders.iloc[0]["reason"].startswith("session not tradable")
    assert not result.sessions.loc[pd.Timestamp(DAY).date(), "tradable"]
    assert_accounting_invariants(result)


def test_missing_candle_cancels_entry_but_exit_waits_for_next_bar():
    full = make_session(closes={"11:10": 10.0}, opens={"11:10": 10.5})
    data = full.drop([ts(f"{DAY} 10:35"), ts(f"{DAY} 11:05")])  # two missing candles
    signals = make_signals(data, {f"{DAY} 10:30": 1, f"{DAY} 10:40": 1, f"{DAY} 11:00": -1})
    result = run_backtest(data, signals, config())
    first = result.orders.iloc[0]
    assert first["status"] == "cancelled"
    assert first["reason"] == "next candle missing (no execution on missing data)"
    trade = result.trades.iloc[0]
    assert trade["entry_time"] == ts(f"{DAY} 10:45")  # from the 10:40 signal
    assert trade["exit_time"] == ts(f"{DAY} 11:10")  # 11:05 missing -> next available bar
    assert trade["exit_bar_open"] == pytest.approx(10.5)


def test_signal_on_last_bar_does_not_carry_overnight():
    data = pd.concat([make_session(DAY), make_session(DAY2)])
    # Cutoff/flatten at 16:55 keep the session tradable; the 16:55 signal has no next bar.
    result = run_backtest(data, make_signals(data, {f"{DAY} 16:55": 1}), config(
        entry_cutoff="16:55", flatten_time="16:55"))
    assert result.trades.empty
    assert "do not carry overnight" in result.orders.iloc[0]["reason"]


def test_warmup_bars_never_trade_and_are_excluded_from_portfolio():
    data = pd.concat([make_session(DAY), make_session(DAY2)])
    signals = make_signals(data, {f"{DAY} 10:30": 1})
    result = run_backtest(data, signals, config(start=DAY2))
    assert result.trades.empty and result.orders.empty
    assert result.portfolio.index[0] == ts(f"{DAY2} 10:00")


def test_no_trades():
    data = make_session()
    result = run_backtest(data, make_signals(data, {}), config())
    assert result.trades.empty
    assert (result.portfolio["equity"] == 10_000.0).all()
    assert_accounting_invariants(result)
