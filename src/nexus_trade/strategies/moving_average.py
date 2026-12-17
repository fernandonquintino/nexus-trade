"""Moving-average crossover."""

import numpy as np
import pandas as pd

from nexus_trade.strategies.registry import register


@register(
    name="moving_average_crossover",
    slug_prefix="moving_average",
    description="""
        Simple moving-average crossover on bar closes. A short SMA (`short_window` bars) and a
        long SMA (`long_window` bars) are computed on the close. When the short SMA crosses
        above the long SMA the signal is +1 (go long); when it crosses below, -1 (go short on
        instruments that allow it, such as WIN; exit the long on cash equities). A cross needs
        both averages defined at the previous and the current bar. With `reset_each_session`
        the averages restart every session, so the first `long_window` bars of each day give
        no signal and overnight gaps or futures contract rolls cannot create false crosses.
    """,
    abbreviations={"short_window": "sw", "long_window": "lw", "reset_each_session": "rs"},
)
def moving_average_crossover(
    data: pd.DataFrame, short_window: int = 9, long_window: int = 21,
    reset_each_session: bool = False,
) -> pd.DataFrame:
    """Signal +1 when the short SMA crosses above the long SMA, -1 when it crosses below.

    On a long-only instrument that means enter / exit long; on WIN it means go long / go
    short (a reversal when a position is open).

    By default SMAs run over consecutive bars across session boundaries, so bars before the
    backtest start can warm them up. ``reset_each_session=True`` restarts them every session
    (the first ``long_window`` bars of each day give no signal): use it when prices jump
    between sessions, e.g. at futures contract rolls in a continuous series.
    A cross requires both averages to be defined at bars t-1 and t, in the same window.
    """
    if not (isinstance(short_window, int) and isinstance(long_window, int)):
        raise TypeError("short_window and long_window must be integers")
    if not 1 <= short_window < long_window:
        raise ValueError("require 1 <= short_window < long_window")

    close = data["close"]
    if reset_each_session:
        groups = close.groupby(data["session"].to_numpy() if "session" in data
                               else close.index.date)
        sma_short = groups.transform(lambda x: x.rolling(short_window).mean())
        sma_long = groups.transform(lambda x: x.rolling(long_window).mean())
    else:
        sma_short = close.rolling(short_window, min_periods=short_window).mean()
        sma_long = close.rolling(long_window, min_periods=long_window).mean()

    above = sma_short > sma_long
    valid = sma_short.notna() & sma_long.notna()
    valid_pair = valid & valid.shift(1, fill_value=False)
    above_prev = above.shift(1, fill_value=False)
    cross_up = valid_pair & above & ~above_prev
    cross_down = valid_pair & ~above & above_prev

    signal = pd.Series(np.select([cross_up, cross_down], [1, -1], 0), index=data.index)
    return pd.DataFrame(
        {
            f"sma_{short_window}": sma_short,
            f"sma_{long_window}": sma_long,
            "signal": signal.astype(int),
        },
        index=data.index,
    )
