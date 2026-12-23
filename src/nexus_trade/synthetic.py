"""SYNTHETIC Brent and WIN minute bars with a known effect, to test the oil strategy.

Never real market data. The point is a controlled experiment: with ``effect_pct=0`` the index
ignores the oil gap after 09:59, so no rule can have an edge; with a positive effect it catches
up with oil (delta A - B above zero: rises), with a negative effect it moves further away (falls).
"""

import numpy as np
import pandas as pd

from nexus_trade.data import add_session_bounds
from nexus_trade.market import TIMEZONE, b3_win_session_hours
from nexus_trade.oil import add_oil_change

STEPS = 6  # ten-second steps per minute, so highs and lows are realistic


def synthetic_oil_win(sessions: int = 500, effect_pct: float = 0.0, seed: int = 0,
                      gap_pct: float = 1.5, oil_vol_pct: float = 2.2, win_vol_pct: float = 1.2,
                      beta: float = 0.15, start: str = "2024-01-02", price: float = 130_000.0,
                      ) -> tuple[pd.DataFrame, pd.Series]:
    """(WIN 1m bars with ``oil_change``, Brent closes) for ``sessions`` weekdays.

    ``oil_vol_pct`` / ``win_vol_pct``: volatility of a whole day, in %. ``beta``: how much of
    Brent's 24h change the index already shows at the open. On days with |A - B| > ``gap_pct``
    at 09:59, the index drifts by ``effect_pct`` in the direction of A - B over the next 30
    minutes.
    """
    rng = np.random.default_rng(seed)
    days = pd.bdate_range(start, periods=sessions)
    # Brent trades around the clock, from the day before the first session
    clock = pd.date_range(days[0] - pd.Timedelta(days=4), days[-1] + pd.Timedelta(days=1),
                          freq="min", tz=TIMEZONE)
    steps = rng.normal(0, oil_vol_pct / 100 / np.sqrt(1440), len(clock))
    steps[clock.day_of_week >= 5] = 0.0
    brent = pd.Series(80.0 * np.exp(np.cumsum(steps)), index=clock, name="brent")
    brent = brent[brent.index.day_of_week < 5]

    minutes = 565  # 09:00-18:25
    sigma = win_vol_pct / 100 / np.sqrt(minutes * STEPS)
    moves = rng.normal(0, sigma, (sessions, minutes * STEPS))
    decision = pd.DatetimeIndex([pd.Timestamp(d) + pd.Timedelta(hours=9, minutes=59)
                                 for d in days]).tz_localize(TIMEZONE)
    at = brent.index.searchsorted(decision, side="right") - 1
    before = brent.index.searchsorted(decision - pd.Timedelta("24h"), side="right") - 1
    oil = brent.to_numpy()[at] / brent.to_numpy()[before] - 1
    index_change = np.exp(moves[:, :59 * STEPS].sum(axis=1)) - 1
    delta = oil - index_change
    active = np.abs(delta) * 100 > gap_pct
    moves[active, 59 * STEPS:89 * STEPS] += (
        np.sign(delta[active]) * effect_pct / 100 / (30 * STEPS))[:, None]
    overnight = beta * oil + rng.normal(0, win_vol_pct / 200, sessions)

    bars, last = [], price
    for k, day in enumerate(days):
        path = last * np.exp(overnight[k] + np.r_[0.0, np.cumsum(moves[k])])
        path = np.round(path / 5) * 5
        last = path[-1]
        inside = path[1:].reshape(minutes, STEPS)
        opens = path[:-1].reshape(minutes, STEPS)[:, 0]
        bars.append(pd.DataFrame({
            "open": opens, "high": np.maximum(inside.max(axis=1), opens),
            "low": np.minimum(inside.min(axis=1), opens), "close": inside[:, -1],
            "volume": 1000.0}, index=pd.date_range(day + pd.Timedelta(hours=9), periods=minutes,
                                                   freq="min", tz=TIMEZONE, name="timestamp")))
    data = pd.concat(bars)
    data["session"] = data.index.date
    data = add_session_bounds(data, b3_win_session_hours).assign(contract=0)
    return add_oil_change(data, brent), brent
