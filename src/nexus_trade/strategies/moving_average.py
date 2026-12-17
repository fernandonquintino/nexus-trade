"""Moving-average crossover (SMA) - trend following."""

import pandas as pd

from nexus_trade.strategies.common import check_windows, crossover, rolling, segment_ids
from nexus_trade.strategies.registry import register

RESET_DESCRIPTION = """
    By default the averages run over consecutive bars across sessions, so bars before the
    backtest start warm them up. With `reset_each_session` they restart every session (the first
    `long_window` bars of each day give no signal, so overnight gaps cannot create crosses); with
    `reset_on_roll` they restart only when a continuous futures series changes contract (needs
    roll metadata). Windows count observed bars, not clock time: 9/21 on 5-minute bars is
    nominally 45/105 minutes, longer across a session boundary or missing bars.
"""

CROSSOVER_RULE = """
    A cross needs both averages defined at the previous and the current bar, in the same
    segment. Equality rule (default): the sign of short minus long is tracked and a tie keeps
    the last nonzero sign, so only a real change of direction signals (+,0,+ gives nothing).
    `legacy_equality` restores the rule used until December 2026, where a tie counted as
    "below" (+,0,+ gave a cross down and a cross up).
"""


def _min_bars(params: dict, bar_minutes: int) -> int | None:
    return params["long_window"] + 1 if params["reset_each_session"] else None


@register(
    name="moving_average_crossover",
    slug_prefix="moving_average",
    description="""
        Simple moving-average crossover on bar closes (trend following). A short SMA
        (`short_window` bars) and a long SMA (`long_window` bars) are computed on the close.
        When the short SMA crosses above the long SMA the signal is +1 (go long); when it
        crosses below, -1 (go short on instruments that allow it, such as WIN, reversing an
        open long; exit the long on cash equities). Exit: the opposite cross, or the session
        close.
    """ + CROSSOVER_RULE + RESET_DESCRIPTION,
    abbreviations={"short_window": "sw", "long_window": "lw", "reset_each_session": "rs",
                   "reset_on_roll": "rr", "legacy_equality": "leg"},
    min_bars=_min_bars,
)
def moving_average_crossover(
    data: pd.DataFrame, short_window: int = 9, long_window: int = 21,
    reset_each_session: bool = False, reset_on_roll: bool = False,
    legacy_equality: bool = False,
) -> pd.DataFrame:
    """Signal +1 when the short SMA crosses above the long SMA, -1 when it crosses below.

    On a long-only instrument that means enter / exit long; on WIN it means go long / go
    short (a reversal when a position is open). See ``common.crossover`` for the equality rule
    and ``common.segment_ids`` for the reset options.
    """
    check_windows(short_window, long_window)
    segments = segment_ids(data, reset_each_session, reset_on_roll)
    close = data["close"]
    sma_short = rolling(close, short_window, "mean", segments)
    sma_long = rolling(close, long_window, "mean", segments)
    cross_up, cross_down = crossover(sma_short, sma_long, segments, legacy=legacy_equality)
    signal = cross_up.astype(int) - cross_down.astype(int)
    return pd.DataFrame(
        {
            f"sma_{short_window}": sma_short,
            f"sma_{long_window}": sma_long,
            "signal": signal.astype(int),
        },
        index=data.index,
    )
