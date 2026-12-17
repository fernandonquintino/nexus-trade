"""Bollinger bands mean reversion."""

import numpy as np
import pandas as pd

from nexus_trade.strategies.common import (
    TIE_TOLERANCE,
    check_integer,
    rolling,
    same_segment_as_previous,
    segment_ids,
    targets_from_events,
)
from nexus_trade.strategies.registry import register


def _min_bars(params: dict, bar_minutes: int) -> int | None:
    return params["window"] + 1 if params["reset_each_session"] else None


@register(
    name="bollinger_reversion",
    slug_prefix="bollinger",
    description="""
        Bollinger bands mean reversion. Middle band: SMA of the close over `window` bars; upper
        and lower bands: middle plus / minus `num_std` population standard deviations (ddof=0)
        of the same closes. Entry when the close crosses outside a band: below the lower band
        (previous close at or above it) goes long, above the upper band goes short. Exit when the
        close is back at the middle band (at or above it for a long, at or below for a short),
        or at the session close. Entries happen only while flat; an exit on the same bar as an
        opposite entry only closes the position (no reversal). No entry while the bands are
        undefined (at the previous or current bar) or the current standard deviation is zero.
    """,
    abbreviations={"window": "w", "num_std": "k", "reset_each_session": "rs",
                   "reset_on_roll": "rr"},
    execution={"entries_only_when_flat": True},
    min_bars=_min_bars,
)
def bollinger_reversion(
    data: pd.DataFrame, window: int = 20, num_std: float = 2.0,
    reset_each_session: bool = False, reset_on_roll: bool = False,
) -> pd.DataFrame:
    """Enter against a band break, exit at the middle band."""
    check_integer("window", window, minimum=2)
    if not num_std > 0:
        raise ValueError("num_std must be positive")
    segments = segment_ids(data, reset_each_session, reset_on_roll)
    close = data["close"]
    middle = rolling(close, window, "mean", segments)
    std = rolling(close, window, "std", segments, ddof=0)
    upper, lower = middle + num_std * std, middle - num_std * std
    defined = (middle.notna() & std.notna()).to_numpy()
    spread = (std > TIE_TOLERANCE * middle.abs()).to_numpy()  # zero variance: no signal
    pair = (defined & spread & np.r_[False, defined[:-1]]
            & same_segment_as_previous(data.index, segments))
    close_prev = close.shift(1)
    long_entry = pair & (close < lower).to_numpy() & (close_prev >= lower.shift(1)).to_numpy()
    short_entry = pair & (close > upper).to_numpy() & (close_prev <= upper.shift(1)).to_numpy()
    out = targets_from_events(pd.Series(long_entry, index=data.index),
                              pd.Series(short_entry, index=data.index))
    defined = middle.notna()
    out["exit_long"] = (defined & (close >= middle)).astype(bool)
    out["exit_short"] = (defined & (close <= middle)).astype(bool)
    out.insert(0, "bb_middle", middle)
    out.insert(1, "bb_upper", upper)
    out.insert(2, "bb_lower", lower)
    return out
