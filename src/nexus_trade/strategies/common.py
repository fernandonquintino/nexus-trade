"""Shared, causal building blocks for strategies (no registrations here).

Segments: indicators can restart at boundaries. A *segment* is a run of consecutive bars that
indicators may look across: the whole series (no reset), one session (``reset_each_session``) or
one futures contract (``reset_on_roll``, which needs a ``contract`` column: see
``nexus_trade.experiment.add_contract_column``). Rolls are never inferred from price jumps.
"""

import numbers

import numpy as np
import pandas as pd

from nexus_trade.data import infer_timeframe

# Two averages closer than this (relative to the price) are treated as equal: rolling sums carry
# floating-point noise around 1e-12, far below any real difference (5 points / 200 bars on WIN).
TIE_TOLERANCE = 1e-9


def check_integer(name: str, value, minimum: int = 1) -> None:
    if isinstance(value, bool) or not isinstance(value, numbers.Integral):
        raise TypeError(f"{name} must be an integer")
    if value < minimum:
        raise ValueError(f"{name} must be >= {minimum}")


def check_windows(short_window, long_window) -> None:
    if not all(isinstance(w, numbers.Integral) and not isinstance(w, bool)
               for w in (short_window, long_window)):
        raise TypeError("short_window and long_window must be integers")
    if not 1 <= short_window < long_window:
        raise ValueError("require 1 <= short_window < long_window")


def segment_ids(data: pd.DataFrame, reset_each_session: bool = False,
                reset_on_roll: bool = False) -> np.ndarray | None:
    """Segment code per bar, or None when indicators run over the whole series."""
    if reset_on_roll and "contract" not in data.columns:
        raise ValueError(
            "reset_on_roll needs a 'contract' column (roll metadata, added by run_experiment "
            "for continuous futures series); rolls are never inferred from price jumps")
    if reset_each_session:
        sessions = data["session"] if "session" in data.columns else pd.Series(
            data.index.date, index=data.index)
        return pd.factorize(sessions.to_numpy())[0]
    if reset_on_roll:
        return pd.factorize(data["contract"].to_numpy())[0]
    return None


def position_in_segment(index: pd.Index, segments: np.ndarray | None) -> np.ndarray:
    """0, 1, 2, ... within each segment (or over the whole series)."""
    if segments is None:
        return np.arange(len(index))
    return pd.Series(segments, index=index).groupby(segments).cumcount().to_numpy()


def same_segment_as_previous(index: pd.Index, segments: np.ndarray | None) -> np.ndarray:
    """True where bar t-1 exists and belongs to the same segment as bar t."""
    same = np.ones(len(index), dtype=bool)
    if len(index):
        same[0] = False
    if segments is not None and len(index) > 1:
        same[1:] &= segments[1:] == segments[:-1]
    return same


def rolling(series: pd.Series, window: int, how: str, segments: np.ndarray | None,
            shift: int = 0, **kwargs) -> pd.Series:
    """Rolling ``mean``/``max``/``min``/``std`` over ``window`` bars inside each segment.

    Computed on the whole series, then blanked where the window (shifted by ``shift`` bars)
    would reach into an earlier segment: exact for these window statistics, and fast.
    """
    values = getattr(series.rolling(window, min_periods=window), how)(**kwargs)
    if shift:
        values = values.shift(shift)
    if segments is not None:
        values = values.where(position_in_segment(series.index, segments) >= window - 1 + shift)
    return values


def weighted_mean(series: pd.Series, window: int, segments: np.ndarray | None) -> pd.Series:
    """Linearly weighted moving average (WMA): weight ``window`` on the latest bar down to 1 on
    the oldest, divided by window * (window + 1) / 2; blanked where the window would reach
    into an earlier segment. Needs no missing values inside the window."""
    weights = np.arange(window, 0, -1, dtype=float)
    values = np.convolve(series.to_numpy(dtype=float), weights, "full")[:len(series)]
    out = pd.Series(values / weights.sum(), index=series.index)
    out.iloc[:window - 1] = np.nan
    if segments is not None:
        out = out.where(position_in_segment(series.index, segments) >= window - 1)
    return out


def ewm_mean(series: pd.Series, span: int, segments: np.ndarray | None) -> pd.Series:
    """EMA (``adjust=False``, first value after ``span`` bars) restarting in each segment."""
    def ema(x: pd.Series) -> pd.Series:
        return x.ewm(span=span, adjust=False, min_periods=span).mean()

    if segments is None:
        return ema(series)
    return series.groupby(segments).transform(ema)


def crossover(fast: pd.Series, slow: pd.Series, segments: np.ndarray | None,
              legacy: bool = False) -> tuple[pd.Series, pd.Series]:
    """(cross_up, cross_down) booleans for two indicator lines.

    Both bars of a cross must have both lines defined and lie in the same segment.

    * Default (sign change): the sign of ``fast - slow`` is taken at every bar; a tie (within
      ``TIE_TOLERANCE``) keeps the last nonzero sign of the segment. A cross is a change of that
      nonzero sign: +,0,+ gives no signal and +,0,- gives one cross down (at the "-" bar).
    * ``legacy=True``: the rule used before 2026-12 (``fast > slow`` is "above"; a tie counts as
      "below", so +,0,+ gives a cross down then a cross up). Kept to reproduce old results.
    """
    index = fast.index
    valid = (fast.notna() & slow.notna()).to_numpy()
    pair = valid & np.r_[False, valid[:-1]] & same_segment_as_previous(index, segments)
    if legacy:
        above = (fast > slow).to_numpy()
        above_prev = np.r_[False, above[:-1]]
        return (pd.Series(pair & above & ~above_prev, index=index),
                pd.Series(pair & ~above & above_prev, index=index))
    diff = (fast - slow).to_numpy()
    tie = np.abs(diff) <= TIE_TOLERANCE * np.maximum(1.0, np.abs(slow.to_numpy()))
    sign = pd.Series(np.where(valid & ~tie, np.sign(diff), np.nan), index=index)
    groups = segments if segments is not None else np.zeros(len(index), dtype=int)
    carried = sign.groupby(groups).ffill().where(valid).to_numpy()
    previous = np.r_[np.nan, carried[:-1]]
    return (pd.Series(pair & (carried == 1) & (previous == -1), index=index),
            pd.Series(pair & (carried == -1) & (previous == 1), index=index))


def _rsi_value(avg_gain: float, avg_loss: float) -> float:
    if avg_loss == 0.0:
        return 50.0 if avg_gain == 0.0 else 100.0
    if avg_gain == 0.0:
        return 0.0
    return 100.0 - 100.0 / (1.0 + avg_gain / avg_loss)


def _wilder(values: np.ndarray, window: int) -> np.ndarray:
    out = np.full(len(values), np.nan)
    if len(values) <= window:
        return out
    delta = np.diff(values)
    gains, losses = np.clip(delta, 0, None), np.clip(-delta, 0, None)
    avg_gain, avg_loss = gains[:window].mean(), losses[:window].mean()
    out[window] = _rsi_value(avg_gain, avg_loss)
    for k in range(window, len(delta)):
        avg_gain = (avg_gain * (window - 1) + gains[k]) / window
        avg_loss = (avg_loss * (window - 1) + losses[k]) / window
        out[k + 1] = _rsi_value(avg_gain, avg_loss)
    return out


def wilder_rsi(close: pd.Series, window: int, segments: np.ndarray | None) -> pd.Series:
    """Wilder's RSI, restarting in each segment.

    The first value is at the ``window``-th price change of the segment: average gain and loss
    are seeded with the simple mean of the first ``window`` changes, then smoothed recursively
    with alpha = 1/window (``avg = (avg * (window - 1) + change) / window``). This differs from a
    plain ``ewm`` started at the first change. No losses -> 100, no gains -> 0, flat -> 50.
    """
    values = close.to_numpy(dtype=float)
    if segments is None:
        return pd.Series(_wilder(values, window), index=close.index)
    out = np.full(len(values), np.nan)
    boundaries = np.flatnonzero(np.r_[True, segments[1:] != segments[:-1], True])
    for a, b in zip(boundaries[:-1], boundaries[1:], strict=True):
        out[a:b] = _wilder(values[a:b], window)
    return pd.Series(out, index=close.index)


def bar_minutes(data: pd.DataFrame) -> int:
    """Bar length in minutes (from the data's timestamps)."""
    return int(infer_timeframe(data) / pd.Timedelta(minutes=1))


def targets_from_events(long_entry: pd.Series, short_entry: pd.Series) -> pd.DataFrame:
    """``target`` (+1 / -1 at events, NaN elsewhere) and the matching integer ``signal``."""
    target = np.select([long_entry.to_numpy(), short_entry.to_numpy()], [1.0, -1.0], np.nan)
    return pd.DataFrame({"target": target,
                         "signal": np.nan_to_num(target).astype(int)}, index=long_entry.index)
