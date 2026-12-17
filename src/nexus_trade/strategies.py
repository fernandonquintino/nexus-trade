"""Trading strategies.

A strategy is a plain function ``strategy(data, **params) -> DataFrame`` that:

* receives clean OHLCV bars (see ``nexus_trade.data``),
* returns a DataFrame on the same index with any indicator columns (used for charts)
  and an integer ``signal`` column: ``1`` = go long, ``-1`` = go short where the instrument
  allows it (e.g. WIN futures) or exit long otherwise (cash equities), ``0`` = nothing.
  A strategy may instead return a ``target`` column (+1 long, -1 short, 0 flat, NaN = keep)
  to express "exit to flat" explicitly; the engine then ignores ``signal``.
* uses, for the value at bar *t*, only information available at the close of bar *t*.

Strategies know nothing about orders, sizing, costs or capital: the backtesting engine
decides whether and when a signal becomes an order (always at a *later* bar).

To add a strategy, write a function with that contract and register it in
``STRATEGIES`` (or pass the function itself to the notebook).
"""

from collections.abc import Callable

import numpy as np
import pandas as pd

Strategy = Callable[..., pd.DataFrame]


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


STRATEGIES: dict[str, Strategy] = {
    "moving_average_crossover": moving_average_crossover,
}


def get_strategy(strategy: str | Strategy) -> Strategy:
    """Look up a registered strategy by name, or return a callable unchanged."""
    if callable(strategy):
        return strategy
    try:
        return STRATEGIES[strategy]
    except KeyError:
        available = sorted(STRATEGIES)
        raise ValueError(f"Unknown strategy {strategy!r}; available: {available}") from None


def run_strategy(strategy: str | Strategy, data: pd.DataFrame, params: dict) -> pd.DataFrame:
    """Run a strategy and check that its output follows the contract."""
    out = get_strategy(strategy)(data, **params)
    if not isinstance(out, pd.DataFrame) or "signal" not in out.columns:
        raise ValueError("a strategy must return a DataFrame with a 'signal' column")
    if not out.index.equals(data.index):
        raise ValueError("strategy output must use the same index as the input data")
    if not out["signal"].isin([-1, 0, 1]).all():
        raise ValueError("signal values must be -1, 0 or 1")
    if "target" in out.columns and not out["target"].dropna().isin([-1, 0, 1]).all():
        raise ValueError("target values must be -1, 0, 1 or NaN")
    return out


def check_no_lookahead(
    strategy: str | Strategy, data: pd.DataFrame, params: dict, n_checks: int = 25
) -> int:
    """Detect look-ahead bias by re-running the strategy on truncated histories.

    For evenly spaced cut points k, the strategy is run on ``data[:k]`` and its output
    must equal the full-history output on those same rows. Any difference means a value
    at some bar depended on later bars. Returns the number of cut points checked;
    raises ``AssertionError`` on the first violation.
    """
    full = run_strategy(strategy, data, params)
    cuts = np.unique(np.linspace(2, len(data), num=min(n_checks, len(data) - 1), dtype=int))
    for k in cuts:
        partial = run_strategy(strategy, data.iloc[:k], params)
        expected = full.iloc[:k]
        try:
            pd.testing.assert_frame_equal(partial, expected, check_dtype=False)
        except AssertionError as exc:
            raise AssertionError(
                f"Look-ahead detected: output up to {data.index[k - 1]} changes when later "
                f"bars are added.\n{exc}"
            ) from None
    return len(cuts)
