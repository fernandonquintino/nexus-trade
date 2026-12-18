"""Exponential moving-average crossover - trend following."""

import pandas as pd

from nexus_trade.strategies.common import check_windows, crossover, ewm_mean, segment_ids
from nexus_trade.strategies.moving_average import CROSSOVER_RULE, RESET_DESCRIPTION
from nexus_trade.strategies.registry import register


def _min_bars(params: dict, bar_minutes: int) -> int | None:
    return params["long_window"] + 1 if params["reset_each_session"] else None


@register(
    name="ema_crossover",
    slug_prefix="ema",
    description="""
        Exponential moving-average crossover on bar closes (trend following): like the SMA
        crossover, but recent closes weigh more, so it reacts faster. EMAs use
        `ewm(span, adjust=False)` and are reported from the `span`-th bar of their segment.
        Short EMA crossing above the long EMA: +1 (go long, reversing a short); crossing below:
        -1 (go short on WIN; exit the long on cash equities). Exit: the opposite cross, or the
        session close. An EMA never forgets old prices completely (weights decay), so results
        depend slightly on how much history precedes the backtest start.
    """ + CROSSOVER_RULE + RESET_DESCRIPTION,
    abbreviations={"short_window": "sw", "long_window": "lw", "reset_each_session": "rs",
                   "reset_on_roll": "rr"},
    min_bars=_min_bars,
)
def ema_crossover(
    data: pd.DataFrame, short_window: int = 9, long_window: int = 21,
    reset_each_session: bool = False, reset_on_roll: bool = False,
) -> pd.DataFrame:
    """Signal +1 / -1 when the short EMA crosses above / below the long EMA."""
    check_windows(short_window, long_window)
    segments = segment_ids(data, reset_each_session, reset_on_roll)
    close = data["close"]
    ema_short = ewm_mean(close, short_window, segments)
    ema_long = ewm_mean(close, long_window, segments)
    cross_up, cross_down = crossover(ema_short, ema_long, segments)
    signal = cross_up.astype(int) - cross_down.astype(int)
    return pd.DataFrame(
        {f"ema_{short_window}": ema_short, f"ema_{long_window}": ema_long,
         "signal": signal.astype(int)},
        index=data.index,
    )
