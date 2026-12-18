"""RSI mean reversion (Wilder's RSI)."""

import numpy as np
import pandas as pd

from nexus_trade.strategies.common import (
    check_integer,
    same_segment_as_previous,
    segment_ids,
    targets_from_events,
    wilder_rsi,
)
from nexus_trade.strategies.registry import register

RSI_MIDPOINT = 50.0


def _min_bars(params: dict, bar_minutes: int) -> int | None:
    return params["window"] + 2 if params["reset_each_session"] else None


@register(
    name="rsi_reversion",
    slug_prefix="rsi",
    description="""
        RSI mean reversion. Wilder's RSI over `window` bars (average gain and loss seeded with the
        simple mean of the first `window` close-to-close changes, then smoothed with alpha
        1/window; no losses = 100, no gains = 0, no change = 50). Long entry when the RSI comes
        back up to the `lower` threshold (previous bar below it, current at or above); short
        entry when it comes back down to `upper`. Exit a long when the RSI reaches 50 or more,
        a short when it reaches 50 or less, or at the session close. An entry whose exit level
        is already reached on the same bar is suppressed. Entries happen only while flat; an
        exit never reverses the position.
    """,
    abbreviations={"window": "w", "lower": "lo", "upper": "up", "reset_each_session": "rs",
                   "reset_on_roll": "rr"},
    execution={"entries_only_when_flat": True},
    min_bars=_min_bars,
)
def rsi_reversion(
    data: pd.DataFrame, window: int = 14, lower: float = 30.0, upper: float = 70.0,
    reset_each_session: bool = False, reset_on_roll: bool = False,
) -> pd.DataFrame:
    """Enter when the RSI returns inside its thresholds, exit at the midpoint (50)."""
    check_integer("window", window, minimum=2)
    if not 0 <= lower < RSI_MIDPOINT < upper <= 100:
        raise ValueError("require 0 <= lower < 50 < upper <= 100")
    segments = segment_ids(data, reset_each_session, reset_on_roll)
    rsi = wilder_rsi(data["close"], window, segments)
    valid = rsi.notna().to_numpy()
    pair = valid & np.r_[False, valid[:-1]] & same_segment_as_previous(data.index, segments)
    now, before = rsi.to_numpy(), np.r_[np.nan, rsi.to_numpy()[:-1]]
    with np.errstate(invalid="ignore"):
        long_entry = pair & (before < lower) & (now >= lower) & ~(now >= RSI_MIDPOINT)
        short_entry = pair & (before > upper) & (now <= upper) & ~(now <= RSI_MIDPOINT)
        exit_long = valid & (now >= RSI_MIDPOINT)
        exit_short = valid & (now <= RSI_MIDPOINT)
    out = targets_from_events(pd.Series(long_entry, index=data.index),
                              pd.Series(short_entry, index=data.index))
    out["exit_long"] = exit_long.astype(bool)
    out["exit_short"] = exit_short.astype(bool)
    out.insert(0, "rsi", rsi)
    return out
