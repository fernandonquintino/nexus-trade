"""Fair value of WIN from other markets, on SYNTHETIC data."""

import numpy as np
import pandas as pd
import pytest

from conftest import win_bars, win_config
from nexus_trade.backtest import run_backtest
from nexus_trade.fair_value import add_fair_gap, known_closes
from nexus_trade.strategies import run_strategy

N = 565
DAYS = [d.strftime("%Y-%m-%d") for d in pd.bdate_range("2026-03-09", periods=50)]


def market(lag_on_last: float = 0.0, seed: int = 0):
    """WIN = -0.5 x the dollar's overnight move plus noise; on the last day WIN misses the
    implied move by ``lag_on_last``."""
    rng = np.random.default_rng(seed)
    win, usd, frames, dollar = 100_000.0, 5_000.0, [], []
    for k, day in enumerate(DAYS):
        move = rng.normal(0, 0.01)
        own = -0.5 * move + rng.normal(0, 0.001) - (lag_on_last if k == len(DAYS) - 1 else 0.0)
        win, usd = round(win * (1 + own) / 5) * 5, usd * (1 + move)
        bars = win_bars(day, closes=[win] * N, opens=[win] * N, n=N, minutes=1)
        frames.append(bars.assign(contract=0))
        dollar.append(pd.DataFrame({"close": usd}, index=bars.index))
    return pd.concat(frames), known_closes(pd.concat(dollar))


def gaps(data: pd.DataFrame) -> pd.Series:
    return data.dropna(subset=["fair_gap"]).set_index("session")["fair_gap"]


def test_gap_sign_and_decision_bar():
    data, usd = market(lag_on_last=0.01)
    out = add_fair_gap(data, {"WDO": usd})
    found = out["fair_gap"].dropna()
    assert (found.index.strftime("%H:%M") == "09:58").all()  # the bar that closes at 09:59
    assert len(found) == len(DAYS) - 1 - 30  # no previous close on day 1, then 30 to fit
    assert found.iloc[-1] > 5  # WIN fell short of the implied move
    assert found.iloc[:-1].abs().max() < 5
    low, _ = market(lag_on_last=-0.01)
    assert add_fair_gap(low, {"WDO": usd})["fair_gap"].dropna().iloc[-1] < -5


def test_gap_ignores_everything_after_the_decision():
    data, usd = market()
    cut = data.index[data["session"] == data["session"].iloc[-1]][0] + pd.Timedelta("59min")
    changed, later = data.astype({c: float for c in ("open", "high", "low", "close")}), usd.copy()
    changed.loc[changed.index >= cut, ["open", "high", "low", "close"]] *= 1.1
    later[later.index > cut] *= 1.1
    pd.testing.assert_series_equal(gaps(add_fair_gap(data, {"WDO": usd})),
                                   gaps(add_fair_gap(changed, {"WDO": later})))


def test_rolls_and_missing_prices_give_no_value():
    data, usd = market()
    day = data["session"].iloc[-1]
    assert day in gaps(add_fair_gap(data, {"WDO": usd})).index
    assert day not in gaps(add_fair_gap(data, {"WDO": usd}, rolls={"WDO": [day]})).index
    rolled = data.assign(contract=(data["session"] == day).astype(int))
    assert day not in gaps(add_fair_gap(rolled, {"WDO": usd})).index
    stale = usd[~((usd.index.date == day) & (usd.index.strftime("%H:%M") > "09:30"))]
    assert day not in gaps(add_fair_gap(data, {"WDO": stale})).index
    with pytest.raises(ValueError, match="contract"):
        add_fair_gap(data.drop(columns="contract"), {"WDO": usd})
    with pytest.raises(ValueError, match="driver"):
        add_fair_gap(data, {})


@pytest.mark.parametrize(("lag", "direction"), [(0.01, "long"), (-0.01, "short")])
def test_strategy_trades_towards_the_implied_value(lag, direction):
    data, usd = market(lag_on_last=lag)
    data = add_fair_gap(data, {"WDO": usd})
    config = win_config(entries_only_when_flat=True, max_entries_per_session=1)
    trades = run_backtest(data, run_strategy("fair_value_gap", data, {"min_gap": 5.0}),
                          config).trades
    assert trades["direction"].tolist() == [direction]
    trade = trades.iloc[0]
    assert trade["entry_time"].strftime("%H:%M") == "09:59"
    width = data["close"].iloc[-1] * 0.01
    for level in ("stop_price", "target_price"):
        assert abs(trade[level] - trade["entry_price"]) == pytest.approx(width, abs=5)


def test_strategy_rejects_bad_input():
    data, usd = market()
    with pytest.raises(ValueError, match="fair_gap"):
        run_strategy("fair_value_gap", data, {})
    with pytest.raises(ValueError, match="stop_pct"):
        run_strategy("fair_value_gap", add_fair_gap(data, {"WDO": usd}), {"stop_pct": 0.0})
