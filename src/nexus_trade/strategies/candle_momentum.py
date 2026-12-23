"""Candle momentum - consecutive positive candles above a fast average, in an uptrend."""

import pandas as pd

from nexus_trade.strategies.common import (
    bar_minutes,
    check_integer,
    rolling,
    segment_ids,
    targets_from_events,
)
from nexus_trade.strategies.registry import register

BASELINE_RISK_POINTS = 400.0  # WIN index points (stop and target), from the user's rule


def _minutes(hhmm: int) -> int:
    check_integer("time", hhmm, minimum=0)
    hours, minutes = divmod(hhmm, 100)
    if hours > 23 or minutes > 59:
        raise ValueError(f"{hhmm} is not a valid HHMM time")
    return hours * 60 + minutes


@register(
    name="candle_momentum",
    slug_prefix="candles",
    description="""
        Candle momentum (trend following). Three averages of the close: fast (`fast_window`,
        9 bars), mid (`mid_window`, 50) and slow (`slow_window`, 200). Buy when all three hold
        at a bar's close: the last `n_candles` bars (3) of the session are positive (close
        above open), each closes above its own fast average (with `whole_candle`, its low is
        above it), and the mid average is above the slow one. The order fills at the next
        bar's open, which must start inside the entry window [`window_start`, `window_end`)
        (10:00 to 11:00). With `both_sides`, the mirror image sells. Only while flat, at most
        one entry per session. Exits: 400-point stop, 400-point target, otherwise the session
        close. The averages run across sessions (bars before the backtest warm them up); with
        `reset_on_roll` they restart when a continuous futures series changes contract.
    """,
    abbreviations={"n_candles": "n", "fast_window": "fw", "mid_window": "mw",
                   "slow_window": "sw", "window_start": "ws", "window_end": "we",
                   "whole_candle": "wc", "both_sides": "bs", "reset_on_roll": "rr"},
    execution={"entries_only_when_flat": True, "max_entries_per_session": 1,
               "stop_loss_points": BASELINE_RISK_POINTS,
               "take_profit_points": BASELINE_RISK_POINTS},
)
def candle_momentum(
    data: pd.DataFrame, n_candles: int = 3, fast_window: int = 9, mid_window: int = 50,
    slow_window: int = 200, window_start: int = 1000, window_end: int = 1100,
    whole_candle: bool = False, both_sides: bool = False, reset_on_roll: bool = False,
) -> pd.DataFrame:
    """+1 (and -1 with ``both_sides``) on the bar before an entry inside the window."""
    check_integer("n_candles", n_candles, minimum=1)
    for name, value in (("fast_window", fast_window), ("mid_window", mid_window),
                        ("slow_window", slow_window)):
        check_integer(name, value, minimum=1)
    if mid_window >= slow_window:
        raise ValueError("require mid_window < slow_window")
    start, end = _minutes(window_start), _minutes(window_end)
    if start >= end:
        raise ValueError("require window_start < window_end")
    segments = segment_ids(data, reset_on_roll=reset_on_roll)
    close, open_ = data["close"], data["open"]
    fast = rolling(close, fast_window, "mean", segments)
    mid = rolling(close, mid_window, "mean", segments)
    slow = rolling(close, slow_window, "mean", segments)

    session = data["session"] if "session" in data.columns else pd.Series(
        data.index.date, index=data.index)

    same_session = session.eq(session.shift(n_candles - 1))

    def last_n(condition: pd.Series) -> pd.Series:
        """``condition`` held on this bar and the previous n-1 bars of the same session."""
        run = condition.astype(int).rolling(n_candles, min_periods=n_candles).sum()
        return run.eq(n_candles) & same_session

    up_bar = (close > open_) & ((data["low"] if whole_candle else close) > fast)
    down_bar = (close < open_) & ((data["high"] if whole_candle else close) < fast)
    next_open = data.index + pd.Timedelta(minutes=bar_minutes(data))
    minute = next_open.hour * 60 + next_open.minute
    in_window = pd.Series((minute >= start) & (minute < end), index=data.index)
    buy = in_window & last_n(up_bar) & (mid > slow)
    sell = (in_window & last_n(down_bar) & (mid < slow)) if both_sides else buy & False
    out = targets_from_events(buy, sell)
    out.insert(0, "sma_fast", fast)
    out.insert(1, "sma_mid", mid)
    out.insert(2, "sma_slow", slow)
    return out
