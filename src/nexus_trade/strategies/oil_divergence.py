"""Oil divergence - trade WIN when Brent and the index moved apart before 09:59."""

import numpy as np
import pandas as pd

from nexus_trade.data import infer_timeframe
from nexus_trade.strategies.common import targets_from_events
from nexus_trade.strategies.registry import register

MAX_LATE_START = pd.Timedelta(minutes=10)  # WIN's opening auction often ends at 09:01-09:05


@register(
    name="oil_divergence",
    slug_prefix="oil_div",
    description="""
        Oil divergence. Once per session, at the close of the bar ending at `decision_time`
        (hhmm, 959 = 09:59:00; with 1-minute bars, the 09:58 bar), compare A = Brent's change over
        the last 24 hours with B = WIN's change so far today. The delta A - B decides: above
        +`min_gap_pct` (percentage points) buys, below -`min_gap_pct` sells: the index is expected
        to catch up with oil. Example: Brent -0.8% and WIN +0.9% give a delta of -1.7, a sell.
        `against_oil` reverses the side. B is measured from the session's first open,
        or from the previous session's last close with `from_previous_close`. Executed at the next
        bar's open, at most one entry per session. Stop = `stop_pct` % of the index (0.15 = the
        assumed weight of oil companies in the index: 252 points at 168,000), target = `payoff` x
        the stop (378 points); the engine rounds both up to WIN's 5-point tick (255 and 380).
        Otherwise the position is closed at the end of the session. No trade when Brent has no
        recent price, the session's data starts more than 10 minutes late, or (from the previous
        close) a contract roll lies in between. Needs the `oil_change` column
        (`nexus_trade.oil.add_oil_change`).
    """,
    abbreviations={"min_gap_pct": "gap", "stop_pct": "sl", "payoff": "rr", "against_oil": "ag",
                   "from_previous_close": "pc", "decision_time": "at"},
    execution={"entries_only_when_flat": True, "max_entries_per_session": 1},
)
def oil_divergence(
    data: pd.DataFrame, min_gap_pct: float = 1.5, stop_pct: float = 0.15, payoff: float = 1.5,
    against_oil: bool = False, from_previous_close: bool = False, decision_time: int = 959,
) -> pd.DataFrame:
    """One decision per session from Brent's 24h change and WIN's change so far today."""
    if min_gap_pct < 0 or not stop_pct > 0 or not payoff > 0:
        raise ValueError("require min_gap_pct >= 0, stop_pct > 0 and payoff > 0")
    if not (0 <= decision_time // 100 < 24 and 0 <= decision_time % 100 < 60):
        raise ValueError("decision_time must be a clock time as hhmm, e.g. 959")
    missing = [c for c in ("oil_change", "session", "session_open") if c not in data.columns]
    if missing:
        raise ValueError(f"missing {missing}: use prepare_data, then oil.add_oil_change")

    session, close = data["session"], data["close"]
    ends = data.index + (infer_timeframe(data) if len(data) > 1 else pd.Timedelta(0))
    deciding = np.asarray(ends.hour * 100 + ends.minute) == decision_time
    by_session = data.groupby("session", sort=False)
    if from_previous_close:
        if "contract" not in data.columns:
            raise ValueError("from_previous_close needs the 'contract' column (roll metadata)")
        last = data.drop_duplicates("session", keep="last").set_index("session")
        previous = last["close"].shift(1).where(last["contract"] == last["contract"].shift(1))
        reference = session.map(previous)
    else:
        first_bar = data.index.to_series().groupby(session.to_numpy()).transform("min")
        on_time = (first_bar - data["session_open"] <= MAX_LATE_START).to_numpy()
        reference = by_session["open"].transform("first").where(on_time)
    index_change = close / reference.astype(float) - 1.0
    gap = (data["oil_change"] - index_change) * 100.0

    side = np.sign(gap) * (-1 if against_oil else 1)
    trade = deciding & (gap.abs() > min_gap_pct).to_numpy()
    out = targets_from_events(pd.Series(trade & (side > 0).to_numpy(), index=data.index),
                              pd.Series(trade & (side < 0).to_numpy(), index=data.index))
    stop = close * stop_pct / 100.0
    out["stop_points"] = stop.where(trade)
    out["target_points"] = (stop * payoff).where(trade)
    out.insert(0, "oil_change_pct", data["oil_change"] * 100.0)
    out.insert(1, "index_change_pct", index_change * 100.0)
    out.insert(2, "oil_gap_pct", gap)
    return out
