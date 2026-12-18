"""WIN futures engine tests on SYNTHETIC bars (never real market data).

Synthetic WIN session: 2026-10-05, 09:00-18:25 -> 113 five-minute bars 09:00 -> 18:20.
Prices are index points; 1 point = R$ 0.20 per contract.
"""

import dataclasses
from datetime import date, time

import numpy as np
import pandas as pd
import pytest

from conftest import DAY, DAY2, TZ, bar_index, make_session
from nexus_trade import mt5 as m
from nexus_trade.backtest import BacktestConfig, CostModel, run_backtest, to_targets
from nexus_trade.data import prepare_data
from nexus_trade.market import CASH_EQUITY, WIN, b3_session_hours, b3_win_session_hours
from nexus_trade.strategies import check_no_lookahead, moving_average_crossover

N_WIN = 113
NO_COSTS = CostModel(fixed_per_order=0.0, proportional_bps=0.0, slippage_bps=0.0)


def win_session(day=DAY, steps=None, price=100_000.0):
    """WIN bars with open = close = price, changed from each "HH:MM" in ``steps`` onwards."""
    prices = [price] * N_WIN
    for hhmm, value in sorted((steps or {}).items()):
        for i in range(bar_index(hhmm, start="09:00"), N_WIN):
            prices[i] = value
    return make_session(day=day, opens=prices, closes=prices, n=N_WIN, start="09:00")


def targets(data, events):
    """``target`` frame: {"HH:MM": value} on DAY, NaN (keep) elsewhere."""
    out = pd.Series(np.nan, index=data.index)
    for hhmm, value in events.items():
        out.loc[pd.Timestamp(f"{DAY} {hhmm}", tz=TZ)] = value
    return pd.DataFrame({"target": out})


def win_config(**overrides):
    params = {"initial_capital": 10_000.0, "costs": NO_COSTS, "capital_allocation": 1.0,
              "instrument": WIN, "entry_cutoff": "17:30", "flatten_time": "18:00"}
    params.update(overrides)
    return BacktestConfig(**params)


def test_long_trade_pnl_uses_point_value_per_contract_fees_and_point_slippage():
    data = win_session(steps={"10:05": 100_500.0})
    costs = CostModel(0.0, 0.0, 0.0, per_unit=0.25, slippage_points=5.0)
    result = run_backtest(data, targets(data, {"09:00": 1, "10:00": 0}),
                          win_config(costs=costs, contracts=2))
    trade = result.trades.iloc[0]
    assert trade["direction"] == "long" and trade["quantity"] == 2
    assert trade["entry_price"] == 100_005.0 and trade["exit_price"] == 100_495.0
    assert trade["gross_pnl"] == pytest.approx(2 * 500 * 0.20)  # 200
    assert trade["slippage_cost"] == pytest.approx(2 * 2 * 5 * 0.20)  # 4
    assert trade["fees"] == pytest.approx(2 * 2 * 0.25)  # 1
    assert trade["net_pnl"] == pytest.approx(195.0)
    assert result.portfolio["equity"].iloc[-1] == pytest.approx(10_195.0)


def test_short_trade_profits_when_price_falls():
    data = win_session(steps={"10:05": 99_500.0})
    costs = CostModel(0.0, 0.0, 0.0, per_unit=0.25, slippage_points=5.0)
    result = run_backtest(data, targets(data, {"09:00": -1, "10:00": 0}), win_config(costs=costs))
    trade = result.trades.iloc[0]
    assert trade["direction"] == "short"
    assert trade["entry_price"] == 99_995.0  # sell below the open
    assert trade["exit_price"] == 99_505.0  # buy back above the open
    assert trade["net_pnl"] == pytest.approx((99_995 - 99_505) * 0.20 - 0.50)  # 97.5
    orders = result.orders
    assert list(orders["side"]) == ["sell", "buy"] and list(orders["action"]) == ["entry", "exit"]


def test_signal_minus_one_reverses_long_into_short_at_the_same_open():
    data = win_session(steps={"10:05": 100_500.0, "11:05": 100_200.0})
    signals = pd.Series(0, index=data.index)
    signals.loc[pd.Timestamp(f"{DAY} 09:00", tz=TZ)] = 1
    signals.loc[pd.Timestamp(f"{DAY} 10:00", tz=TZ)] = -1
    result = run_backtest(data, signals, win_config())
    long, short = result.trades.iloc[0], result.trades.iloc[1]
    assert long["direction"] == "long" and short["direction"] == "short"
    assert long["exit_time"] == short["entry_time"] == pd.Timestamp(f"{DAY} 10:05", tz=TZ)
    assert long["net_pnl"] == pytest.approx(500 * 0.20)
    assert short["exit_reason"] == "session_close"
    assert short["exit_time"] == pd.Timestamp(f"{DAY} 18:00", tz=TZ)
    assert short["net_pnl"] == pytest.approx(300 * 0.20)
    assert result.portfolio["equity"].iloc[-1] == pytest.approx(10_160.0)


@pytest.mark.parametrize(("capital", "contracts", "expected"), [(400.0, 3, 2), (1_000.0, 3, 3)])
def test_contracts_are_limited_by_margin(capital, contracts, expected):
    data = win_session()
    instrument = dataclasses.replace(WIN, margin_per_unit=155.0)
    result = run_backtest(data, targets(data, {"09:00": 1}),
                          win_config(initial_capital=capital, contracts=contracts,
                                     instrument=instrument))
    assert result.trades["quantity"].tolist() == [expected]


def test_entry_without_margin_for_one_contract_is_cancelled():
    data = win_session()
    result = run_backtest(data, targets(data, {"09:00": 1}), win_config(initial_capital=100.0))
    assert result.trades.empty
    assert result.orders["reason"].tolist() == ["insufficient margin for one lot"]


def test_reversal_without_margin_still_exits():
    data = win_session(steps={"09:10": 99_950.0})  # long loses 10 BRL: equity 150 < 155
    instrument = dataclasses.replace(WIN, margin_per_unit=155.0)
    result = run_backtest(data, targets(data, {"09:00": 1, "09:30": -1}),
                          win_config(initial_capital=160.0, instrument=instrument))
    assert len(result.trades) == 1
    assert result.trades.iloc[0]["exit_reason"] == "signal"
    assert result.trades.iloc[0]["exit_time"] == pd.Timestamp(f"{DAY} 09:35", tz=TZ)
    cancelled = result.orders[result.orders["status"] == "cancelled"]
    assert cancelled["reason"].tolist() == ["insufficient margin for one lot"]
    assert not result.portfolio["in_position"].iloc[-1]


def test_cash_moves_only_by_realized_pnl_and_fees_and_equity_reconciles():
    rng = np.random.default_rng(7)
    days = [DAY, DAY2, "2026-10-07"]
    raw = pd.concat([win_session(day=d) for d in days])
    walk = 100_000 + 5 * np.cumsum(rng.integers(-3, 4, len(raw)))
    raw["open"], raw["close"] = walk, np.roll(walk, -1)
    raw["high"] = raw[["open", "close"]].max(axis=1) + 5
    raw["low"] = raw[["open", "close"]].min(axis=1) - 5
    signals = pd.Series(rng.choice([-1, 0, 0, 0, 1], len(raw)), index=raw.index)
    costs = CostModel(0.0, 0.0, 0.0, per_unit=0.25, slippage_points=2.5)
    result = run_backtest(raw, signals, win_config(costs=costs, contracts=2))
    p = result.portfolio
    assert len(result.trades) > 10 and set(result.trades["direction"]) == {"long", "short"}
    assert p["equity"].iloc[-1] == pytest.approx(10_000 + result.trades["net_pnl"].sum())
    assert p.groupby("session")["quantity"].last().eq(0).all()
    flat = p[~p["in_position"]]
    assert np.allclose(flat["equity"], flat["cash"])
    # Cash never jumps by the notional (about R$ 40,000 for 2 contracts).
    assert p["cash"].diff().abs().max() < 1_000


def test_long_only_instrument_reads_minus_one_as_exit_and_rejects_short_targets():
    signal = pd.Series([1, -1, 0])
    assert to_targets(signal, allow_short=False).tolist()[:2] == [1.0, 0.0]
    assert np.isnan(to_targets(signal, allow_short=False).iloc[2])
    assert to_targets(signal, allow_short=True).tolist()[:2] == [1.0, -1.0]
    data = make_session()
    bad = pd.DataFrame({"target": -1.0}, index=data.index)
    with pytest.raises(ValueError, match="short"):
        run_backtest(data, bad, BacktestConfig(initial_capital=10_000.0, costs=NO_COSTS,
                                               instrument=CASH_EQUITY))


def test_config_validates_contracts():
    with pytest.raises(ValueError, match="margin-traded"):
        BacktestConfig(initial_capital=1.0, costs=NO_COSTS, contracts=1)
    with pytest.raises(ValueError, match="positive multiple"):
        BacktestConfig(initial_capital=1.0, costs=NO_COSTS, instrument=WIN, contracts=0)


def test_moving_average_reset_each_session_ignores_previous_session():
    first = win_session(day=DAY, price=100_000.0)
    second = win_session(day=DAY2, price=110_000.0)  # a roll-like jump between sessions
    data = pd.concat([first, second])
    close = data.columns.get_loc("close")
    # Day 1 ends in a downtrend (short SMA below long), so the jump reads as a cross up.
    data.iloc[N_WIN - 10:N_WIN, close] = [99_990.0 - 5 * k for k in range(10)]
    data.iloc[N_WIN + 8:N_WIN + 20, close] = [109_995.0 - 5 * k for k in range(12)]  # a dip,
    data.iloc[N_WIN + 20:, close] = 110_500.0  # then a real rise after the warm-up...
    data.iloc[N_WIN + 30:, close] = 109_000.0  # ...and a real dip
    carried = moving_average_crossover(data, 3, 5)
    reset = moving_average_crossover(data, 3, 5, reset_each_session=True)
    day2 = slice(N_WIN, None)
    assert carried["signal"].iloc[day2].iloc[:5].eq(1).any()  # the jump makes a false cross
    assert reset["signal"].iloc[day2].iloc[:5].eq(0).all()
    assert reset["sma_5"].iloc[N_WIN:N_WIN + 4].isna().all()
    assert reset["signal"].iloc[day2].tolist().count(1) == 1  # the real moves still signal
    assert reset["signal"].iloc[day2].tolist().count(-1) == 1
    check_no_lookahead(moving_average_crossover, data,
                       {"short_window": 3, "long_window": 5, "reset_each_session": True})


def test_win_schedule_and_prepare_data():
    assert b3_win_session_hours(date(2026, 12, 16)) == (time(9), time(18, 25))
    assert b3_win_session_hours(date(2026, 6, 16)) == (time(9), time(18, 25))
    assert b3_win_session_hours(date(2023, 6, 15)) == (time(9), time(17, 55))
    assert b3_win_session_hours(date(2023, 12, 15)) == (time(9), time(18, 25))
    raw = win_session().drop(columns="session")
    data, report = prepare_data(raw, schedule=WIN.schedule)
    assert len(data) == N_WIN and report.removed["outside_session"] == 0
    _, stock_report = prepare_data(raw, schedule=b3_session_hours)
    assert stock_report.removed["outside_session"] > 0


def test_session_shift_check_uses_the_instrument_schedule():
    bars = win_session().drop(columns="session")
    assert m.session_shift_hours(bars, WIN.schedule) == 0
    assert m.session_shift_hours(bars) == -1  # against the 10:00 stock open


class FakeDailyMT5:
    TIMEFRAME_D1 = 16408

    def __init__(self, closes):
        self.closes = closes

    def initialize(self, *args, **kwargs):
        return True

    def shutdown(self):
        pass

    def last_error(self):
        return (1, "Success")

    def symbol_select(self, symbol, enable):
        return symbol in self.closes

    def copy_rates_range(self, symbol, timeframe, date_from, date_to):
        days = pd.to_datetime(["2026-12-14", "2026-12-15", "2026-12-16", "2026-12-17"])
        out = np.zeros(len(days), dtype=[("time", "<i8"), ("close", "<f8")])
        out["time"] = (days - pd.Timestamp("1970-01-01")) // pd.Timedelta("1s")
        out["close"] = self.closes[symbol]
        return out


def test_continuous_roll_sessions_detects_the_additive_offset_change(monkeypatch):
    fake = FakeDailyMT5({"WIN$N": [163_940, 162_750, 166_600, 168_170],
                         "WIN$D": [166_910, 165_720, 166_600, 168_170]})
    monkeypatch.setattr(m, "_import_mt5", lambda: fake)
    rolls = m.continuous_roll_sessions("2026-12-01", "2026-12-17")
    assert rolls["session"].tolist() == [date(2026, 12, 16)]
    assert rolls.loc[0, "offset_before"] == 2_970 and rolls.loc[0, "offset_after"] == 0
