"""Donchian channel breakout - rolling-range momentum."""

import numpy as np
import pandas as pd

from nexus_trade.strategies.common import check_integer, rolling, segment_ids
from nexus_trade.strategies.registry import register


def _min_bars(params: dict, bar_minutes: int) -> int | None:
    return params["window"] + 1 if params["reset_each_session"] else None


@register(
    name="donchian_breakout",
    slug_prefix="donchian",
    description="""
        Donchian channel breakout (momentum). The channel is the highest high and lowest low of
        the previous `window` bars, excluding the current bar. A close above the upper band plus
        `breakout_buffer` gives +1 (go long, reversing a short); a close below the lower band
        minus the buffer gives -1 (go short on WIN; exit the long on cash equities). Exit: the
        opposite breakout, or the session close. The signal repeats while the close stays
        outside the channel; repeating the current direction does nothing (no pyramiding), but
        after a risk exit (stop, target, holding time) the next bar still outside the channel
        re-enters. With `reset_each_session` / `reset_on_roll` the channel restarts at session /
        contract boundaries.
    """,
    abbreviations={"window": "w", "breakout_buffer": "buf", "reset_each_session": "rs",
                   "reset_on_roll": "rr"},
    min_bars=_min_bars,
)
def donchian_breakout(
    data: pd.DataFrame, window: int = 20, breakout_buffer: float = 0.0,
    reset_each_session: bool = False, reset_on_roll: bool = False,
) -> pd.DataFrame:
    """+1 when the close breaks above the previous ``window`` bars' high, -1 below their low."""
    check_integer("window", window, minimum=1)
    if breakout_buffer < 0:
        raise ValueError("breakout_buffer must be non-negative")
    segments = segment_ids(data, reset_each_session, reset_on_roll)
    upper = rolling(data["high"], window, "max", segments, shift=1)
    lower = rolling(data["low"], window, "min", segments, shift=1)
    close = data["close"]
    long_signal = (close > upper + breakout_buffer).to_numpy()
    short_signal = (close < lower - breakout_buffer).to_numpy()
    signal = np.select([long_signal, short_signal], [1, -1], 0)
    return pd.DataFrame({"donchian_upper": upper, "donchian_lower": lower,
                         "signal": signal.astype(int)}, index=data.index)
