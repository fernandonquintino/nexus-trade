"""Opening gap reversal - trade against a large overnight gap."""

import numpy as np
import pandas as pd

from nexus_trade.data import infer_timeframe
from nexus_trade.strategies.common import targets_from_events
from nexus_trade.strategies.opening_range import BASELINE_RISK_POINTS, require_session_bounds
from nexus_trade.strategies.registry import register

# Sessions further apart than this may have a missing session in between (provider gap): skip.
MAX_SESSION_DISTANCE_DAYS = 4


@register(
    name="opening_gap_reversal",
    slug_prefix="opening_gap",
    description="""
        Opening gap reversal. Gap = open of the session's first bar minus the last traded close of
        the previous session (not the settlement price). A gap of at least `min_gap` points is
        faded: an up gap goes short, a down gap goes long. The decision needs the opening price,
        so it is taken at the close of the first bar and executed at the next bar's open (never
        at the opening price itself). One entry per session; baseline exits: 150-point stop,
        150-point target, session close. A session is skipped (column `gap_status`) when there
        is no previous session in the data, the previous session's data ends before its official
        close, the current session's data starts after the official open, the previous session is
        more than 4 days earlier (possible missing data), or a futures contract roll lies between
        the two closes (needs the `contract` column; without roll metadata every gap is skipped,
        since a roll gap is not a trading opportunity).
    """,
    abbreviations={"min_gap": "mg"},
    execution={"entries_only_when_flat": True, "max_entries_per_session": 1,
               "stop_loss_points": BASELINE_RISK_POINTS,
               "take_profit_points": BASELINE_RISK_POINTS},
    min_bars=lambda params, bar_minutes: 1,
)
def opening_gap_reversal(data: pd.DataFrame, min_gap: float = 300.0) -> pd.DataFrame:
    """Fade opening gaps of at least ``min_gap`` points (decided at the first bar's close)."""
    require_session_bounds(data, "session_open", "session_close")
    if not min_gap > 0:
        raise ValueError("min_gap must be positive")
    n = len(data)
    ts = data.index
    session = data["session"].to_numpy()
    first = np.flatnonzero(np.r_[True, session[1:] != session[:-1]]) if n else np.array([], int)
    last = np.r_[first[1:] - 1, n - 1] if n else np.array([], int)
    bar = infer_timeframe(data) if n > 1 else pd.Timedelta(0)
    opens, closes = data["open"].to_numpy(), data["close"].to_numpy()
    session_open, session_close = data["session_open"], data["session_close"]
    contract = data["contract"].to_numpy() if "contract" in data.columns else None

    prev_close = np.full(n, np.nan)
    gap = np.full(n, np.nan)
    status = np.full(n, "", dtype=object)
    long_entry, short_entry = np.zeros(n, dtype=bool), np.zeros(n, dtype=bool)
    for k, (a, b) in enumerate(zip(first, last, strict=True)):
        reason = ""
        if k == 0:
            reason = "skipped: no previous session in the data"
        else:
            p = last[k - 1]
            days = (session[a] - session[p]).days
            if ts[p] + bar != session_close.iloc[p]:
                reason = "skipped: previous session data ends before its official close"
            elif ts[a] != session_open.iloc[a]:
                reason = "skipped: data starts after the official open"
            elif days > MAX_SESSION_DISTANCE_DAYS:
                reason = f"skipped: previous session {days} days earlier (possible missing data)"
            elif contract is None:
                reason = "skipped: no roll metadata (contract column)"
            elif contract[a] != contract[p]:
                reason = "skipped: contract roll between the two sessions"
            prev_close[a:b + 1] = closes[p]
            gap[a:b + 1] = opens[a] - closes[p]
        if not reason:
            if gap[a] >= min_gap:
                short_entry[a], reason = True, "short: up gap"
            elif gap[a] <= -min_gap:
                long_entry[a], reason = True, "long: down gap"
            else:
                reason = "no trade: gap below the minimum"
        status[a:b + 1] = reason
    out = targets_from_events(pd.Series(long_entry, index=ts), pd.Series(short_entry, index=ts))
    out.insert(0, "prev_close", prev_close)
    out.insert(1, "gap_points", gap)
    out.insert(2, "gap_status", status)
    return out
