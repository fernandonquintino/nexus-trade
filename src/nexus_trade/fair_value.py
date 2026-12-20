"""Fair value of WIN from other markets (the dollar, the S&P 500...), for divergence strategies.

Once per session, at ``decision_time``, WIN's move since the previous close is compared with the
move its drivers imply. The sensitivities come from a regression on the previous ``window``
sessions only, so nothing from the decision day onwards is used to fit them.

The gap is in standard deviations of that regression's residuals: +1 means WIN is one typical
error BELOW what the drivers imply. Drivers are closes indexed by the time they became known (the
bar's end); see ``known_closes``. Never commit the data.
"""

from collections.abc import Iterable, Mapping

import numpy as np
import pandas as pd

from nexus_trade.data import infer_timeframe
from nexus_trade.oil import _as_of

FAIR_GAP_COLUMN = "fair_gap"


def known_closes(bars: pd.DataFrame) -> pd.Series:
    """Closes of ``bars`` (``mt5.load_mt5`` format) indexed by each bar's end."""
    close = bars["close"].astype(float).copy()
    close.index = close.index + infer_timeframe(bars)
    return close


def add_fair_gap(
    data: pd.DataFrame, drivers: Mapping[str, pd.Series], decision_time: int = 959,
    window: int = 60, min_sessions: int = 30, rolls: Mapping[str, Iterable] | None = None,
    max_age: str = "10min", reference_max_age: str = "60min",
) -> pd.DataFrame:
    """Add ``fair_gap`` on the bar that ends at ``decision_time`` (hhmm) of each session.

    ``rolls`` gives, per driver, the sessions on which a continuous futures series changes
    contract: like WIN's own rolls (``contract`` column), they have no comparable previous close
    and give no value. NaN also when a price is missing or stale, and during the first
    ``min_sessions`` valid sessions.
    """
    if not drivers:
        raise ValueError("add_fair_gap needs at least one driver")
    if "contract" not in data.columns:
        raise ValueError("add_fair_gap needs the 'contract' column (roll metadata)")
    bar = infer_timeframe(data)
    ends = data.index + bar
    deciding = np.flatnonzero(np.asarray(ends.hour * 100 + ends.minute) == decision_time)
    last = data.drop_duplicates("session", keep="last")
    same = (last["contract"] == last["contract"].shift(1)).to_numpy()
    table = pd.DataFrame({"reference": last["close"].shift(1).where(same).to_numpy(),
                          "closed_at": pd.Series(last.index + bar).shift(1).array},
                         index=last["session"].to_numpy())
    here = table.loc[data["session"].iloc[deciding]]
    known = here["closed_at"].notna().to_numpy()
    sessions = list(here.index)
    move = data["close"].to_numpy(dtype=float)[deciding] / here["reference"].to_numpy() - 1.0

    columns = []
    for name, prices in drivers.items():
        now = _as_of(prices, ends[deciding], pd.Timedelta(max_age))
        before = np.full(len(deciding), np.nan)
        before[known] = _as_of(prices, pd.DatetimeIndex(here["closed_at"][known]),
                               pd.Timedelta(reference_max_age))
        rolled = set((rolls or {}).get(name, ()))
        before[[s in rolled for s in sessions]] = np.nan
        columns.append(now / before - 1.0)
    x = np.column_stack(columns)

    ok = np.isfinite(move) & np.isfinite(x).all(axis=1)
    gap = np.full(len(move), np.nan)
    for i in np.flatnonzero(ok):
        past = np.flatnonzero(ok[:i])[-window:]
        if len(past) < max(min_sessions, x.shape[1] + 2):
            continue
        beta = np.linalg.lstsq(x[past], move[past], rcond=None)[0]
        error = (move[past] - x[past] @ beta).std(ddof=x.shape[1])
        if error > 0:
            gap[i] = (x[i] @ beta - move[i]) / error
    out = np.full(len(data), np.nan)
    out[deciding] = gap
    return data.assign(**{FAIR_GAP_COLUMN: out})
