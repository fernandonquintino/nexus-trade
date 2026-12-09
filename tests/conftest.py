"""Deterministic SYNTHETIC market data for tests. Never real market data.

Default session: 2026-10-05 (B3 hours 10:00-17:00), 84 five-minute bars 10:00 -> 16:55.
"""

import pandas as pd
import pytest

from nexus_trade.backtest import BacktestConfig, CostModel

TZ = "America/Sao_Paulo"
DAY = "2026-10-05"
DAY2 = "2026-10-06"


def bar_index(hhmm: str, start: str = "10:00", minutes: int = 5) -> int:
    """Position of the bar starting at hhmm in a session starting at `start`."""
    h, m = map(int, hhmm.split(":"))
    h0, m0 = map(int, start.split(":"))
    return ((h * 60 + m) - (h0 * 60 + m0)) // minutes


def make_session(day: str = DAY, opens=None, closes=None, n: int = 84, price: float = 10.0,
                 start: str = "10:00", volume: float = 1000.0) -> pd.DataFrame:
    """Synthetic clean bars. `opens`/`closes`: dict {"HH:MM": price} or full lists.

    Bars not overridden have open = close = `price`. High/low wrap open and close.
    """
    idx = pd.date_range(f"{day} {start}", periods=n, freq="5min", tz=TZ, name="timestamp")
    o = [price] * n
    c = [price] * n
    for target, values in ((o, opens), (c, closes)):
        if isinstance(values, dict):
            for hhmm, v in values.items():
                target[bar_index(hhmm, start)] = v
        elif values is not None:
            target[:] = list(values)
    df = pd.DataFrame({"open": o, "close": c}, index=idx)
    df["high"] = df[["open", "close"]].max(axis=1) + 0.01
    df["low"] = df[["open", "close"]].min(axis=1) - 0.01
    df["volume"] = volume
    df["session"] = idx.date
    return df[["open", "high", "low", "close", "volume", "session"]]


def make_signals(data: pd.DataFrame, events: dict[str, int]) -> pd.Series:
    """Signal series with {"YYYY-MM-DD HH:MM": +1/-1} events, zero elsewhere."""
    signals = pd.Series(0, index=data.index, dtype=int)
    for stamp, value in events.items():
        signals.loc[pd.Timestamp(stamp, tz=TZ)] = value
    return signals


def config(**overrides) -> BacktestConfig:
    params = {
        "initial_capital": 10_000.0,
        "costs": CostModel(fixed_per_order=0.0, proportional_bps=0.0, slippage_bps=0.0),
        "capital_allocation": 1.0,
        "lot_size": 100,
    }
    params.update(overrides)
    return BacktestConfig(**params)


@pytest.fixture
def step_up_session() -> pd.DataFrame:
    """Price 10.00 until 11:00, then 11.00 from the 11:05 bar onwards."""
    prices = [10.0 if i < bar_index("11:05") else 11.0 for i in range(84)]
    return make_session(opens=prices, closes=prices)
