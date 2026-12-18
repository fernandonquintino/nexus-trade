"""Engine: costs, hold vs flat, reversals, entry rules and intrabar risk exits.

All prices are SYNTHETIC WIN index points (1 point = R$ 0.20 per contract).
"""

import dataclasses

import numpy as np
import pandas as pd
import pytest

from conftest import DAY, DAY2, TZ, targets_at, win_bars, win_config
from nexus_trade.backtest import CostModel, risk_levels, round_to_tick, run_backtest

FEE = 0.25  # R$ per contract and side


def slipped(points: float) -> CostModel:
    return CostModel(fixed_per_order=0.0, proportional_bps=0.0, slippage_bps=0.0,
                     per_unit=FEE, slippage_points=points)


def reconcile(result) -> None:
    """Equity = initial + sum of trade results; costs in the ledger match the orders."""
    final = result.portfolio["equity"].iloc[-1]
    assert final == pytest.approx(result.config.initial_capital + result.trades["net_pnl"].sum())
    filled = result.orders[result.orders["status"] == "filled"]
    assert filled["fees"].sum() == pytest.approx(result.trades["fees"].sum())
    assert filled["slippage_cost"].sum() == pytest.approx(result.trades["slippage_cost"].sum())


# --------------------------------------------------------------------------- costs


@pytest.mark.parametrize("direction", [1, -1])
@pytest.mark.parametrize(("slippage", "net"), [(0.0, 29.50), (5.0, 27.50)])
def test_150_point_round_trip_costs(direction, slippage, net):
    # The bar opens move 150 points in the trade's favour between entry and exit.
    entry_open, exit_open = 100_000.0, 100_000.0 + direction * 150
    data = win_bars(opens={"10:05": entry_open, "11:05": exit_open},
                    closes={"10:00": entry_open, "11:00": exit_open})
    signals = targets_at(data, {"10:00": direction, "11:00": 0})
    result = run_backtest(data, signals, win_config(costs=slipped(slippage)))
    trade = result.trades.iloc[0]
    assert trade["gross_pnl"] == pytest.approx(30.0)  # 150 points x R$ 0.20
    assert trade["fees"] == pytest.approx(0.50)  # R$ 0.25 per side, not per round trip twice
    assert trade["slippage_cost"] == pytest.approx(2 * slippage * 0.20)
    assert trade["net_pnl"] == pytest.approx(net)
    reconcile(result)


def test_losing_short_pays_the_same_costs():
    data = win_bars(opens={"10:05": 100_000.0, "11:05": 100_150.0})
    signals = targets_at(data, {"10:00": -1, "11:00": 0})
    trade = run_backtest(data, signals, win_config(costs=slipped(5.0))).trades.iloc[0]
    assert trade["direction"] == "short"
    assert trade["gross_pnl"] == pytest.approx(-30.0)
    assert trade["net_pnl"] == pytest.approx(-30.0 - 0.50 - 2.0)


# --------------------------------------------------------------------------- hold / flat / reverse


def test_nan_target_holds_and_zero_closes():
    data = win_bars()
    held = run_backtest(data, targets_at(data, {"10:00": 1}), win_config())
    assert held.trades.iloc[0]["exit_reason"] == "session_close"  # NaN = keep the position
    closed = run_backtest(data, targets_at(data, {"10:00": 1, "10:30": 0}), win_config())
    trade = closed.trades.iloc[0]
    assert trade["exit_reason"] == "signal"
    assert trade["exit_time"] == pd.Timestamp(f"{DAY} 10:35", tz=TZ)


def test_legacy_signal_zero_is_hold_not_close():
    data = win_bars()
    signals = pd.Series(0, index=data.index)
    signals.iloc[12] = 1
    result = run_backtest(data, signals, win_config())
    assert len(result.trades) == 1
    assert result.trades.iloc[0]["exit_reason"] == "session_close"


def test_reversal_trades_twice_the_position_at_one_open():
    data = win_bars()
    signals = targets_at(data, {"10:00": 1, "11:00": -1})
    result = run_backtest(data, signals, win_config(contracts=2))
    at_reversal = result.orders[result.orders["fill_time"] == pd.Timestamp(f"{DAY} 11:05", tz=TZ)]
    assert list(at_reversal["action"]) == ["exit", "entry"]
    assert at_reversal["quantity"].sum() == 4  # close 2 and open 2
    assert at_reversal["fees"].sum() == pytest.approx(4 * FEE)
    assert list(result.trades["direction"]) == ["long", "short"]
    reconcile(result)


def test_same_direction_signals_do_not_pyramid():
    data = win_bars()
    signals = targets_at(data, {"10:00": 1, "10:30": 1, "11:00": 1})
    result = run_backtest(data, signals, win_config())
    assert (result.orders["action"] == "entry").sum() == 1
    assert result.portfolio["quantity"].abs().max() == 1


def test_exit_column_wins_over_entry_on_the_same_bar():
    data = win_bars()
    signals = targets_at(data, {"10:00": 1, "11:00": -1})
    signals["exit_long"] = False
    signals["exit_short"] = False
    signals.loc[pd.Timestamp(f"{DAY} 11:00", tz=TZ), "exit_long"] = True
    result = run_backtest(data, signals, win_config())
    assert len(result.trades) == 1  # flattened, no short opened on the exit bar
    assert result.trades.iloc[0]["exit_reason"] == "exit_signal"
    # exit_short does not touch a long position
    signals["exit_long"] = False
    signals.loc[pd.Timestamp(f"{DAY} 10:30", tz=TZ), "exit_short"] = True
    result = run_backtest(data, signals, win_config())
    assert result.trades.iloc[0]["exit_reason"] == "signal"  # the reversal at 11:00


def test_entries_only_when_flat_ignores_reversals():
    data = win_bars()
    signals = targets_at(data, {"10:00": 1, "11:00": -1})
    result = run_backtest(data, signals, win_config(entries_only_when_flat=True))
    assert len(result.trades) == 1
    assert result.trades.iloc[0]["direction"] == "long"
    assert result.trades.iloc[0]["exit_reason"] == "session_close"


def test_max_entries_counts_filled_entries_per_session():
    day1, day2 = win_bars(DAY), win_bars(DAY2)
    data = pd.concat([day1, day2])
    target = pd.Series(np.nan, index=data.index)
    for stamp, value in [(f"{DAY} 10:00", 1), (f"{DAY} 10:30", 0), (f"{DAY} 11:00", -1),
                         (f"{DAY2} 10:00", -1)]:
        target[pd.Timestamp(stamp, tz=TZ)] = value
    signals = pd.DataFrame({"target": target, "signal": 0})
    result = run_backtest(data, signals, win_config(max_entries_per_session=1))
    assert len(result.trades) == 2  # one per session
    cancelled = result.orders[result.orders["status"] == "cancelled"]
    assert len(cancelled) == 1
    assert "max entries per session" in cancelled.iloc[0]["reason"]


def test_signal_timestamps_differ_from_fills():
    data = win_bars()
    trade = run_backtest(data, targets_at(data, {"10:00": 1, "10:30": 0}),
                         win_config()).trades.iloc[0]
    assert trade["entry_signal_time"] < trade["entry_time"]
    assert trade["exit_signal_time"] < trade["exit_time"]


# --------------------------------------------------------------------------- risk exits


def test_levels_round_to_the_tick_away_from_the_entry():
    cfg = win_config(stop_loss_points=150.0, take_profit_points=150.0)
    assert risk_levels(100_002.5, 1, cfg) == (99_850.0, 100_155.0)
    assert risk_levels(100_002.5, -1, cfg) == (100_155.0, 99_850.0)
    assert risk_levels(100_000.0, 1, cfg) == (99_850.0, 100_150.0)
    assert round_to_tick(12.341, 0.01, -1) == pytest.approx(12.34)
    with pytest.raises(ValueError, match="positive"):
        win_config(stop_loss_points=0.0)


def entry_at_1005(**bars) -> pd.DataFrame:
    """Long entry decided at 10:00, filled at the 10:05 open (100,000)."""
    return win_bars(**bars)


def test_stop_loss_fills_at_the_level_with_slippage():
    data = win_bars(lows={"10:30": 99_840.0})
    cfg = win_config(costs=slipped(5.0), stop_loss_points=150.0)
    trade = run_backtest(data, targets_at(data, {"10:00": 1}), cfg).trades.iloc[0]
    assert trade["entry_price"] == 100_005.0
    assert trade["stop_price"] == 99_855.0
    assert trade["exit_reason"] == "stop_loss"
    assert trade["exit_time"] == pd.Timestamp(f"{DAY} 10:30", tz=TZ)
    assert trade["exit_reference_price"] == 99_855.0
    assert trade["exit_price"] == 99_850.0  # sell 5 points below the stop
    assert not trade["ambiguous_exit"]


def test_take_profit_touch_and_entry_bar_is_checked():
    data = win_bars(highs={"10:05": 100_160.0})  # the entry bar itself reaches the target
    cfg = win_config(take_profit_points=150.0)
    result = run_backtest(data, targets_at(data, {"10:00": 1}), cfg)
    trade = result.trades.iloc[0]
    assert trade["exit_reason"] == "take_profit"
    assert trade["exit_time"] == trade["entry_time"]
    assert trade["exit_price"] == 100_150.0
    assert result.orders.iloc[-1]["order_type"] == "limit"
    reconcile(result)


def test_both_levels_in_one_bar_assume_the_stop():
    data = win_bars(highs={"10:30": 100_200.0}, lows={"10:30": 99_800.0})
    cfg = win_config(stop_loss_points=150.0, take_profit_points=150.0)
    trade = run_backtest(data, targets_at(data, {"10:00": 1}), cfg).trades.iloc[0]
    assert trade["exit_reason"] == "stop_loss"
    assert trade["exit_price"] == 99_850.0
    assert trade["ambiguous_exit"]


def test_gap_through_the_stop_fills_at_the_open():
    data = win_bars(opens={"10:30": 99_700.0}, closes={"10:30": 99_700.0})
    cfg = win_config(stop_loss_points=150.0)
    trade = run_backtest(data, targets_at(data, {"10:00": 1}), cfg).trades.iloc[0]
    assert trade["exit_reason"] == "stop_loss"
    assert trade["exit_price"] == 99_700.0  # worse than the stop: the gap is paid
    assert not trade["ambiguous_exit"]


def test_favourable_gap_beyond_target_fills_at_the_open():
    data = win_bars(opens={"10:30": 100_400.0}, closes={"10:30": 100_400.0})
    cfg = win_config(stop_loss_points=150.0, take_profit_points=150.0)
    trade = run_backtest(data, targets_at(data, {"10:00": 1}), cfg).trades.iloc[0]
    assert trade["exit_reason"] == "take_profit"
    assert trade["exit_price"] == 100_400.0


def test_short_stop_uses_the_bar_high():
    data = win_bars(highs={"10:30": 100_160.0})
    cfg = win_config(stop_loss_points=150.0)
    trade = run_backtest(data, targets_at(data, {"10:00": -1}), cfg).trades.iloc[0]
    assert trade["exit_reason"] == "stop_loss"
    assert trade["exit_price"] == 100_150.0


def test_holding_time_exit_at_the_first_open_after_the_limit():
    data = win_bars()
    cfg = win_config(max_holding_minutes=30.0)
    trade = run_backtest(data, targets_at(data, {"10:00": 1}), cfg).trades.iloc[0]
    assert trade["entry_time"] == pd.Timestamp(f"{DAY} 10:05", tz=TZ)
    assert trade["exit_time"] == pd.Timestamp(f"{DAY} 10:35", tz=TZ)
    assert trade["exit_reason"] == "max_holding"


def test_session_close_still_applies_with_risk_exits():
    data = win_bars()
    cfg = win_config(stop_loss_points=500.0, take_profit_points=500.0, max_holding_minutes=600.0)
    result = run_backtest(data, targets_at(data, {"17:00": 1}), cfg)
    assert result.trades.iloc[0]["exit_reason"] == "session_close"
    assert result.portfolio["quantity"].iloc[-1] == 0


def test_risk_exits_do_not_change_runs_without_them():
    data = win_bars(lows={"10:30": 99_000.0})
    signals = targets_at(data, {"10:00": 1, "11:00": 0})
    plain = run_backtest(data, signals, win_config())
    disabled = run_backtest(data, signals, dataclasses.replace(
        win_config(), stop_loss_points=None, take_profit_points=None))
    pd.testing.assert_frame_equal(plain.trades, disabled.trades)


# --------------------------------------------------------------------------- relative session times

SUMMER_DAY = "2023-06-14"  # WIN closed at 17:55 that day (US summer schedule)
SUMMER_BARS = 107  # 09:00 -> 17:50


def relative_config(**overrides):
    return win_config(entry_cutoff_before_close=55, flatten_before_close=25, **overrides)


def test_fixed_flatten_time_skips_sessions_that_close_earlier():
    data = win_bars(SUMMER_DAY, n=SUMMER_BARS)
    result = run_backtest(data, targets_at(data, {"10:00": 1}, SUMMER_DAY), win_config())
    assert not result.sessions["tradable"].any()
    assert result.trades.empty


def test_relative_times_follow_each_sessions_close():
    summer = win_bars(SUMMER_DAY, n=SUMMER_BARS)
    winter = win_bars(DAY)
    data = pd.concat([summer, winter])
    targets = pd.concat([targets_at(summer, {"10:00": 1, "17:00": 0, "17:05": -1}, SUMMER_DAY),
                         targets_at(winter, {"10:00": 1, "17:30": 0, "17:35": -1})])
    result = run_backtest(data, targets, relative_config())
    assert result.sessions["tradable"].all()
    trades = result.trades
    # Flatten 25 minutes before the close: 17:30 on a 17:55 close, 18:00 on an 18:25 close.
    assert list(trades["exit_time"].dt.strftime("%H:%M")) == ["17:05", "17:35"]
    assert list(trades["exit_reason"]) == ["signal", "signal"]
    # The short signals come at/after the cutoff (17:00 and 17:30): cancelled, not filled.
    cancelled = result.orders[result.orders["status"] != "filled"]
    assert len(cancelled) == 2


def test_relative_flatten_closes_positions_before_the_earlier_close():
    data = win_bars(SUMMER_DAY, n=SUMMER_BARS)
    result = run_backtest(data, targets_at(data, {"16:00": 1}, SUMMER_DAY), relative_config())
    trade = result.trades.iloc[0]
    assert trade["exit_reason"] == "session_close"
    assert trade["exit_time"].strftime("%H:%M") == "17:30"


def test_relative_times_need_both_values_and_session_bounds():
    with pytest.raises(ValueError, match="both"):
        win_config(flatten_before_close=25)
    with pytest.raises(ValueError, match="later"):
        win_config(entry_cutoff_before_close=10, flatten_before_close=25)
    data = win_bars().drop(columns=["session_open", "session_close"])
    with pytest.raises(ValueError, match="session_close"):
        run_backtest(data, targets_at(data, {"10:00": 1}), relative_config())


# --------------------------------------------------------------------------- ratios


def test_futures_sharpe_uses_pnl_over_initial_capital():
    from nexus_trade.metrics import daily_performance, ratio_returns, sharpe_ratio, summarize

    # Ten losing days of R$ 850, then ten winning days of R$ 800: a net loss.
    days = pd.bdate_range("2026-10-05", periods=20).strftime("%Y-%m-%d")
    moves = [-4_250] * 10 + [4_000] * 10
    frames, targets = [], []
    for day, move in zip(days, moves, strict=True):
        bars = win_bars(day, opens={"10:05": 100_000.0, "11:05": 100_000.0 + move})
        frames.append(bars)
        targets.append(targets_at(bars, {"10:00": 1, "11:00": 0}, day))
    result = run_backtest(pd.concat(frames), pd.concat(targets), win_config())
    daily = daily_performance(result)
    base, text = ratio_returns(result, daily)
    assert "initial capital" in text
    pd.testing.assert_series_equal(base, daily["pnl"] / 10_000.0)
    assert result.trades["net_pnl"].sum() < 0
    assert sharpe_ratio(base)[0] < 0
    # Percent returns on the shrinking equity weigh the later gains more: positive Sharpe.
    assert sharpe_ratio(daily["return_pct"])[0] > 0
    sharpe = summarize(result).set_index("metric").loc["Sharpe ratio", "value"]
    assert sharpe == pytest.approx(sharpe_ratio(base)[0])

    # Per-month and annual figures scale the total by the period's length (21 sessions a
    # month, 252 a year), without compounding: one contract whatever the equity.
    values = summarize(result).set_index("metric")["value"]
    net = result.trades["net_pnl"].sum()
    months = 20 / 21
    assert values["Net P&L per month"] == pytest.approx(net / months)
    assert values["Return per month"] == pytest.approx(net / 10_000.0 / months)
    assert values["Annualized return"] == pytest.approx(net / 10_000.0 * 252 / 20)
    assert values["Trades per month"] == pytest.approx(20 / months)


# ------------------------------------------------------------------ capital and session rules


def test_margin_flag_off_trades_whatever_the_equity():
    data = win_bars(opens={"10:05": 100_000.0, "11:05": 99_000.0})
    signals = targets_at(data, {"10:00": 1, "11:00": 0})
    blocked = run_backtest(data, signals, win_config(initial_capital=100.0))
    assert blocked.trades.empty  # R$ 100 < R$ 155 margin
    free = run_backtest(data, signals, win_config(initial_capital=100.0, enforce_margin=False))
    assert len(free.trades) == 1
    assert free.portfolio["equity"].iloc[-1] < 0  # -R$ 200 loss on R$ 100: negative equity
    assert (free.portfolio["equity_low"] <= free.portfolio["equity"]).all()


def test_daily_loss_limit_turns_a_triggering_reversal_into_an_exit():
    # Long at 10:05 (100,000); the 10:30 reversal fills at 10:35 (99,000): -1,000 points =
    # -R$ 200 realized at that open, so the short entry at the same open is refused, and so
    # is the 11:00 entry.
    data = win_bars(opens={"10:05": 100_000.0, "10:35": 99_000.0, "11:05": 99_000.0})
    signals = targets_at(data, {"10:00": 1, "10:30": -1, "11:00": 1})
    free = run_backtest(data, signals, win_config())
    assert len(free.trades) == 3
    limited = run_backtest(data, signals, win_config(daily_loss_limit=100.0))
    assert len(limited.trades) == 1
    assert limited.trades.iloc[0]["exit_time"] == free.trades.iloc[0]["exit_time"]
    refused = limited.orders[limited.orders["status"] == "cancelled"]
    assert refused["reason"].str.contains("daily loss limit").sum() == 2
    # Post hoc: keep trades up to the trigger, drop those entered at or after its exit.
    trig = free.trades.iloc[0]["exit_time"]
    kept = free.trades[free.trades["entry_time"] < trig]
    assert kept["net_pnl"].sum() == pytest.approx(limited.trades["net_pnl"].sum())


def test_consecutive_losses_stop_new_entries_for_the_day():
    opens = {"10:05": 100_000.0, "10:35": 99_900.0, "11:05": 100_000.0, "11:35": 99_900.0,
             "12:05": 100_000.0, "12:35": 100_500.0}
    data = win_bars(opens=opens)
    signals = targets_at(data, {"10:00": 1, "10:30": 0, "11:00": 1, "11:30": 0, "12:00": 1,
                                "12:30": 0})
    free = run_backtest(data, signals, win_config())
    assert len(free.trades) == 3
    limited = run_backtest(data, signals, win_config(max_consecutive_losses=2))
    assert len(limited.trades) == 2  # the third (winning) trade is never entered
    next_day = win_bars(DAY2, opens={"10:05": 100_000.0, "10:35": 100_500.0})
    both = pd.concat([data, next_day])
    sig2 = pd.concat([signals, targets_at(next_day, {"10:00": 1, "10:30": 0}, DAY2)])
    assert len(run_backtest(both, sig2, win_config(max_consecutive_losses=2)).trades) == 3


def test_per_entry_stop_points_override_the_config():
    data = win_bars(opens={"10:05": 100_000.0}, lows={"10:20": 99_850.0})
    signals = targets_at(data, {"10:00": 1, "11:00": 0})
    signals["stop_points"] = np.nan
    signals.loc[pd.Timestamp(f"{DAY} 10:00", tz=TZ), "stop_points"] = 100.0
    result = run_backtest(data, signals, win_config())
    trade = result.trades.iloc[0]
    assert trade["exit_reason"] == "stop_loss" and trade["stop_price"] == 99_900.0


def test_taxes_in_cash_feed_the_margin_check():
    # Jan: +1,000 points (R$ 200); Feb 2: -950 points; the January DARF is paid at the end of
    # the last February session, which leaves too little cash for the March entry.
    days = ["2026-01-05", "2026-02-02", "2026-02-27", "2026-03-02"]
    moves = {"2026-01-05": 1_000.0, "2026-02-02": -950.0, "2026-03-02": 100.0}
    frames, targets = [], []
    for day in days:
        if day in moves:
            bars = win_bars(day, opens={"10:05": 100_000.0, "11:05": 100_000.0 + moves[day]})
            targets.append(targets_at(bars, {"10:00": 1, "11:00": 0}, day))
        else:
            bars = win_bars(day)
            targets.append(targets_at(bars, {}, day))
        frames.append(bars)
    data, signals = pd.concat(frames), pd.concat(targets)
    untaxed = run_backtest(data, signals, win_config(initial_capital=160.0))
    assert len(untaxed.trades) == 3
    taxed = run_backtest(data, signals, win_config(initial_capital=160.0, taxes_in_cash=True))
    assert len(taxed.trades) == 2
    assert taxed.orders["reason"].str.contains("insufficient margin").any()
    jan_net = untaxed.trades.iloc[0]["net_pnl"]
    irrf = 0.01 * jan_net
    darf = 0.2 * jan_net - irrf
    assert taxed.portfolio["cum_taxes"].iloc[-1] == pytest.approx(irrf + darf)
