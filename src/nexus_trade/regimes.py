"""Daily market descriptors and regime buckets (interpretable, no machine learning).

Two kinds of feature, never mixed:

* **actionable** - known before any order of the session can fill: computed from earlier
  sessions only, or from the first bar (the opening gap: a signal at the first bar's close fills
  at the second bar's open at the earliest, so a 5m gate on the gap comes first). These may gate
  trading.
* **retrospective** - the session's own range, trend and direction: known only at the close.
  Descriptive (which days a strategy earns on), never used to gate.

Buckets are terciles whose edges are fitted on a training window (``fit_terciles``) and then
applied unchanged to later sessions.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

ROLLING_SESSIONS = 20

ACTIONABLE_FEATURES = {
    "vol20": "Average daily range, previous 20 sessions (% of price)",
    "trend20": "Intraday drift, previous 20 sessions (sum of close - open, in average ranges)",
    "range_expansion": "Previous session's range / 20-session average range",
    "gap": "Opening gap / 20-session average range (no value on contract rolls)",
    "volume20": "Average daily volume, previous 20 sessions",
}
SESSION_TYPES = {"short_session": "Session closes 17:55 (US daylight saving) vs 18:25"}
RETROSPECTIVE_FEATURES = {
    "day_range": "The session's own range (% of price)",
    "trend_day": "|close - open| / range of the session (1 = trend day, 0 = range day)",
    "direction": "Sign of close - open of the session",
}


def session_table(data: pd.DataFrame) -> pd.DataFrame:
    """One row per session: open, high, low, close, volume, contract, close time."""
    g = data.groupby("session", sort=True)
    table = pd.DataFrame({
        "open": g["open"].first(), "high": g["high"].max(), "low": g["low"].min(),
        "close": g["close"].last(), "volume": g["volume"].sum(),
    })
    if "contract" in data.columns:
        table["contract"] = g["contract"].first()
    close = pd.DatetimeIndex(g["session_close"].first())
    table["close_minute"] = close.hour * 60 + close.minute
    return table


def daily_features(data: pd.DataFrame, window: int = ROLLING_SESSIONS) -> pd.DataFrame:
    """Actionable and retrospective features per session (see the module docstring).

    Every actionable column at session ``d`` uses sessions before ``d`` only, except ``gap``
    (``d``'s first open against the previous close).
    """
    s = session_table(data)
    rng = s["high"] - s["low"]
    prior_range = rng.shift(1).rolling(window, min_periods=window).mean()
    out = pd.DataFrame(index=s.index)
    out["avg_range_points"] = prior_range
    out["vol20"] = (rng / s["close"]).shift(1).rolling(window, min_periods=window).mean()
    out["trend20"] = (s["close"] - s["open"]).shift(1).rolling(
        window, min_periods=window).sum() / prior_range
    out["range_expansion"] = rng.shift(1) / prior_range
    gap = (s["open"] - s["close"].shift(1)) / prior_range
    if "contract" in s.columns:
        gap = gap.where(s["contract"] == s["contract"].shift(1))  # roll: price jump, not a gap
    out["gap"] = gap
    out["volume20"] = s["volume"].shift(1).rolling(window, min_periods=window).mean()
    out["short_session"] = (s["close_minute"] < 18 * 60 + 25).astype(float)
    out["day_range"] = rng / s["close"]
    out["trend_day"] = ((s["close"] - s["open"]).abs() / rng).where(rng > 0)
    out["direction"] = np.sign(s["close"] - s["open"])
    out["index_level"] = s["close"]
    return out


@dataclass(frozen=True)
class Terciles:
    """Tercile edges per feature, fitted on sessions up to ``fitted_until``."""

    edges: dict[str, tuple[float, float]]
    fitted_until: object

    def assign(self, features: pd.DataFrame) -> pd.DataFrame:
        """Bucket 0 (low), 1 (mid), 2 (high); NaN where the feature is unknown."""
        out = pd.DataFrame(index=features.index)
        for name, (lo, hi) in self.edges.items():
            x = features[name]
            out[name] = np.where(x.isna(), np.nan, np.where(x <= lo, 0, np.where(x <= hi, 1, 2)))
        return out


def fit_terciles(features: pd.DataFrame, until, names=None) -> Terciles:
    """Tercile edges from sessions ``<= until`` only."""
    names = list(names or ACTIONABLE_FEATURES)
    train = features[features.index <= until]
    edges = {n: tuple(float(q) for q in train[n].quantile([1 / 3, 2 / 3])) for n in names}
    return Terciles(edges, until)


def regime_buckets(features: pd.DataFrame, terciles: Terciles) -> pd.DataFrame:
    """Tercile buckets of the fitted features plus the (binary) session type."""
    buckets = terciles.assign(features)
    buckets["short_session"] = features["short_session"]
    return buckets


def range_levels(signals: pd.Series | pd.DataFrame, data: pd.DataFrame, stop_k: float,
                 target_mult: float | None, tick: float = 5.0,
                 window: int = ROLLING_SESSIONS) -> pd.DataFrame:
    """Add per-entry ``stop_points`` / ``target_points``: ``stop_k`` x the average range of the
    previous ``window`` sessions (rounded to the tick, at least one tick); the target is
    ``target_mult`` x the stop, or none (infinity: also overrides a strategy's own fixed
    target). Sessions without enough history keep the configuration's levels."""
    frame = signals.to_frame("signal") if isinstance(signals, pd.Series) else signals.copy()
    avg = daily_features(data, window)["avg_range_points"]
    per_bar = data["session"].map(avg).to_numpy(dtype=float)
    stop = np.maximum(np.round(stop_k * per_bar / tick) * tick, tick)  # NaN stays NaN
    frame["stop_points"] = stop
    target = stop * target_mult if target_mult is not None else np.where(np.isnan(stop),
                                                                         np.nan, np.inf)
    frame["target_points"] = target
    return frame
