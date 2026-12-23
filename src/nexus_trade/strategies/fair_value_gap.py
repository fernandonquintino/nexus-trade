"""Fair-value gap - trade WIN when it lags the move implied by another market (the dollar)."""

import numpy as np
import pandas as pd

from nexus_trade.strategies.common import targets_from_events
from nexus_trade.strategies.registry import register


@register(
    name="fair_value_gap",
    slug_prefix="fair_gap",
    description="""
        Fair-value gap. Once per session, at the decision time set in
        `nexus_trade.fair_value.add_fair_gap` (09:59:00 by default), WIN's move since the previous
        close is compared with the move implied by another market, such as the dollar mini future
        (sensitivity fitted on the previous 60 sessions). When WIN is more than `min_gap` typical
        errors below the implied value, buy; above it, sell: WIN is expected to catch up. Executed
        at the next bar's open, at most one entry per session. Stop = `stop_pct` % of the index,
        target = `payoff` x the stop (both rounded up to WIN's 5-point tick); otherwise the
        position is closed at the end of the session. One leg only, so it is a directional trade,
        not a hedged arbitrage. Needs the `fair_gap` column.
    """,
    abbreviations={"min_gap": "gap", "stop_pct": "sl", "payoff": "rr"},
    execution={"entries_only_when_flat": True, "max_entries_per_session": 1},
)
def fair_value_gap(data: pd.DataFrame, min_gap: float = 1.0, stop_pct: float = 1.0,
                   payoff: float = 1.0) -> pd.DataFrame:
    """One decision per session from the ``fair_gap`` column."""
    if min_gap < 0 or not stop_pct > 0 or not payoff > 0:
        raise ValueError("require min_gap >= 0, stop_pct > 0 and payoff > 0")
    if "fair_gap" not in data.columns:
        raise ValueError("missing 'fair_gap': use fair_value.add_fair_gap first")
    gap = data["fair_gap"]
    trade = gap.abs() > min_gap
    out = targets_from_events(trade & (gap > 0), trade & (gap < 0))
    stop = data["close"] * stop_pct / 100.0
    out["stop_points"] = stop.where(trade)
    out["target_points"] = (stop * payoff).where(trade)
    out.insert(0, "fair_gap_sd", gap.replace([np.inf, -np.inf], np.nan))
    return out
