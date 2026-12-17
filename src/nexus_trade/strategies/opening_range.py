"""Opening range breakout (ORB) - session-based momentum."""

import pandas as pd

from nexus_trade.strategies.common import bar_minutes, check_integer, targets_from_events
from nexus_trade.strategies.registry import register

BASELINE_RISK_POINTS = 150.0  # WIN index points (stop and target), from the research brief


def _min_bars(params: dict, bar_minutes_: int) -> int | None:
    return params["range_minutes"] // bar_minutes_ + 1


def require_session_bounds(data: pd.DataFrame, *columns: str) -> None:
    missing = [c for c in columns if c not in data.columns]
    if missing:
        raise ValueError(f"missing {missing}: use data from prepare_data, which adds the official "
                         "session open/close (the first bar present may be late)")


@register(
    name="opening_range_breakout",
    slug_prefix="orb",
    description="""
        Opening range breakout (momentum). The opening range is the high and low of the bars
        lying entirely within the first `range_minutes` of the official session (09:00 for WIN),
        frozen when the range is complete; no position is opened while it forms. Sessions with
        any opening-range bar missing are skipped. Afterwards, a close strictly above the range
        high plus `breakout_buffer` goes long, strictly below the range low minus the buffer goes
        short. Only a new breakout counts: the close must have been back inside the range (or on
        the other side) on the previous bar, so a trend staying outside the range does not
        re-enter every bar. Executed at the next bar's open, only while flat, at most
        `max_entries_per_session` filled entries (baseline 1). Baseline exits: 150-point stop,
        150-point target, session close.
    """,
    abbreviations={"range_minutes": "rm", "breakout_buffer": "buf"},
    execution={"entries_only_when_flat": True, "max_entries_per_session": 1,
               "stop_loss_points": BASELINE_RISK_POINTS,
               "take_profit_points": BASELINE_RISK_POINTS},
    min_bars=_min_bars,
)
def opening_range_breakout(
    data: pd.DataFrame, range_minutes: int = 15, breakout_buffer: float = 0.0,
) -> pd.DataFrame:
    """+1 / -1 on a fresh close above / below the session's opening range."""
    require_session_bounds(data, "session_open")
    check_integer("range_minutes", range_minutes, minimum=1)
    if breakout_buffer < 0:
        raise ValueError("breakout_buffer must be non-negative")
    minutes = bar_minutes(data)
    if range_minutes % minutes:
        raise ValueError(f"a {range_minutes}-minute range is not a whole number of "
                         f"{minutes}-minute bars: a bar would straddle the end of the range")
    bar = pd.Timedelta(minutes=minutes)
    ts = pd.Series(data.index, index=data.index)
    start = data["session_open"]
    end = start + pd.Timedelta(minutes=range_minutes)
    session = data["session"]
    in_range = (ts >= start) & (ts + bar <= end)
    ready = ts >= end
    range_bars = in_range.groupby(session).transform("sum")
    complete = range_bars == range_minutes // minutes
    usable = ready & complete
    high = data["high"].where(in_range).groupby(session).transform("max").where(usable)
    low = data["low"].where(in_range).groupby(session).transform("min").where(usable)
    close = data["close"]
    above = usable & (close > high + breakout_buffer)
    below = usable & (close < low - breakout_buffer)
    long_entry = above & ~above.groupby(session).shift(1, fill_value=False)
    short_entry = below & ~below.groupby(session).shift(1, fill_value=False)
    out = targets_from_events(long_entry, short_entry)
    status = pd.Series("forming", index=data.index)
    status[ready & ~complete] = "skipped: incomplete opening range"
    status[usable] = "ready"
    status[ts < start] = "before the official open"
    out.insert(0, "opening_high", high)
    out.insert(1, "opening_low", low)
    out.insert(2, "range_status", status)
    return out
