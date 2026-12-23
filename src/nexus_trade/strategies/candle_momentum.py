"""Candle momentum - consecutive candles beyond a fast average, in the direction of the trend."""

import pandas as pd

from nexus_trade.strategies.common import (
    bar_minutes,
    check_integer,
    ewm_mean,
    rolling,
    segment_ids,
    targets_from_events,
    weighted_mean,
)
from nexus_trade.strategies.registry import register

BASELINE_RISK_POINTS = 400.0  # WIN index points (stop and target), from the user's rule
AVERAGES = ("sma", "ema", "wma")
FAST_CHECKS = ("last", "all")


def _minutes(hhmm: int) -> int:
    check_integer("time", hhmm, minimum=0)
    hours, minutes = divmod(hhmm, 100)
    if hours > 23 or minutes > 59:
        raise ValueError(f"{hhmm} is not a valid HHMM time")
    return hours * 60 + minutes


def moving_average(close: pd.Series, window: int, kind: str, segments) -> pd.Series:
    """Simple (``sma``), exponential (``ema``, span = window) or linearly weighted (``wma``)."""
    if kind == "sma":
        return rolling(close, window, "mean", segments)
    if kind == "ema":
        return ewm_mean(close, window, segments)
    return weighted_mean(close, window, segments)


@register(
    name="candle_momentum",
    slug_prefix="candles",
    description="""
        Candle momentum (trend following). Three averages of the close, of type `average`
        (simple, exponential or linearly weighted): fast (`fast_window`, 9 bars), mid
        (`mid_window`, 50) and slow (`slow_window`, 200). Buy when, at a bar's close, the last
        `n_candles` bars (3) of the session are positive (close above open), the latest closes
        above the fast average (with `fast_check="all"` every one of them must close above its
        own; with `whole_candle` the low must be above it instead of the close), and the mid
        average is above the slow one. Sell on the mirror image (negative candles, the latest
        below the fast average, mid below slow); `both_sides=False` buys only. The order fills
        at the next bar's open, which must be inside the entry window [`window_start`,
        `window_end`], both included (10:00 to 11:00: the last signal bar is 10:55-11:00).
        Only while flat, at most one entry per session. Exits: 400-point stop, 400-point
        target, otherwise the session close. The averages run across sessions (bars before the
        backtest warm them up); with `reset_on_roll` they restart when a continuous futures
        series changes contract.
    """,
    abbreviations={"n_candles": "n", "fast_window": "fw", "mid_window": "mw",
                   "slow_window": "sw", "window_start": "ws", "window_end": "we",
                   "average": "avg", "fast_check": "fc", "whole_candle": "wc",
                   "both_sides": "bs", "reset_on_roll": "rr"},
    execution={"entries_only_when_flat": True, "max_entries_per_session": 1,
               "stop_loss_points": BASELINE_RISK_POINTS,
               "take_profit_points": BASELINE_RISK_POINTS},
)
def candle_momentum(
    data: pd.DataFrame, n_candles: int = 3, fast_window: int = 9, mid_window: int = 50,
    slow_window: int = 200, window_start: int = 1000, window_end: int = 1100,
    average: str = "sma", fast_check: str = "last", whole_candle: bool = False,
    both_sides: bool = True, reset_on_roll: bool = False,
) -> pd.DataFrame:
    """+1 / -1 on the bar before an entry inside the window."""
    check_integer("n_candles", n_candles, minimum=1)
    for name, value in (("fast_window", fast_window), ("mid_window", mid_window),
                        ("slow_window", slow_window)):
        check_integer(name, value, minimum=1)
    if mid_window >= slow_window:
        raise ValueError("require mid_window < slow_window")
    if average not in AVERAGES:
        raise ValueError(f"average must be one of {AVERAGES}")
    if fast_check not in FAST_CHECKS:
        raise ValueError(f"fast_check must be one of {FAST_CHECKS}")
    start, end = _minutes(window_start), _minutes(window_end)
    if start > end:
        raise ValueError("require window_start <= window_end")
    segments = segment_ids(data, reset_on_roll=reset_on_roll)
    close, open_ = data["close"], data["open"]
    fast = moving_average(close, fast_window, average, segments)
    mid = moving_average(close, mid_window, average, segments)
    slow = moving_average(close, slow_window, average, segments)

    session = data["session"] if "session" in data.columns else pd.Series(
        data.index.date, index=data.index)
    same_session = session.eq(session.shift(n_candles - 1))

    def last_n(condition: pd.Series) -> pd.Series:
        """``condition`` held on this bar and the previous n-1 bars of the same session."""
        run = condition.astype(int).rolling(n_candles, min_periods=n_candles).sum()
        return run.eq(n_candles) & same_session

    def setup(direction: int) -> pd.Series:
        body = (close > open_) if direction > 0 else (close < open_)
        edge = (data["low"] if direction > 0 else data["high"]) if whole_candle else close
        beyond = (edge > fast) if direction > 0 else (edge < fast)
        trend = (mid > slow) if direction > 0 else (mid < slow)
        if fast_check == "all":
            return last_n(body & beyond) & trend
        return last_n(body) & beyond & trend

    next_open = data.index + pd.Timedelta(minutes=bar_minutes(data))
    minute = next_open.hour * 60 + next_open.minute
    in_window = pd.Series((minute >= start) & (minute <= end), index=data.index)
    buy = in_window & setup(1)
    sell = in_window & setup(-1) if both_sides else buy & False
    out = targets_from_events(buy, sell)
    out.insert(0, "ma_fast", fast)
    out.insert(1, "ma_mid", mid)
    out.insert(2, "ma_slow", slow)
    return out
