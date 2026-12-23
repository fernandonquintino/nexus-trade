"""Candle momentum on SYNTHETIC data: entry rule, entry window, trend filter and exits."""

import numpy as np
import pandas as pd
import pytest

from conftest import DAY, DAY2, TZ, win_bars, win_config
from nexus_trade.backtest import run_backtest
from nexus_trade.strategies import SPECS, check_no_lookahead, run_strategy, strategy_slug

NAME = "candle_momentum"
SMALL = {"fast_window": 2, "mid_window": 3, "slow_window": 5}  # defined from the 5th bar
N = 113  # 5-minute bars from 09:00


def at(hhmm: str, day: str = DAY) -> pd.Timestamp:
    return pd.Timestamp(f"{day} {hhmm}", tz=TZ)


def k(hhmm: str) -> int:
    h, m = map(int, hhmm.split(":"))
    return (h * 60 + m - 540) // 5


def rising(step: float = 10.0, day: str = DAY, price: float = 100_000.0, body: float = 5.0):
    """Closes rising ``step`` a bar; every candle positive (open ``body`` below the close)."""
    closes = price + step * np.arange(N)
    return closes, closes - body, day


def bars(closes, opens, day=DAY, lows=None) -> pd.DataFrame:
    data = win_bars(day, closes=list(closes), opens=list(opens), n=N, lows=lows)
    return data.assign(contract=0)


def buys(data: pd.DataFrame, **params) -> pd.Series:
    target = run_strategy(NAME, data, {**SMALL, **params})["target"]
    return target[target == 1]


def test_signals_only_on_bars_whose_next_bar_opens_inside_the_window():
    out = buys(bars(*rising()))
    assert out.index[0] == at("09:55")  # fills at the 10:00 open
    assert out.index[-1] == at("10:55")  # fills at the 11:00 open: the window end is included
    assert len(out) == 13
    shifted = buys(bars(*rising()), window_start=1030, window_end=1045)
    assert list(shifted.index) == [at("10:25"), at("10:30"), at("10:35"), at("10:40")]


def test_one_negative_candle_blocks_the_next_n_bars():
    closes, opens, day = rising()
    opens[k("09:50")] = closes[k("09:50")] + 5  # 09:50 closes below its open
    out = buys(bars(closes, opens, day))
    assert out.index[0] == at("10:05")  # 09:55, 10:00 and 10:05 are the first 3 clean bars
    assert buys(bars(closes, opens, day), n_candles=1).index[0] == at("09:55")


def test_a_close_below_the_fast_average_blocks():
    closes, opens, day = rising()
    closes[k("09:55")] = closes[k("09:50")] - 30  # a positive candle closing below the average
    opens[k("09:55")] = closes[k("09:55")] - 5
    out = buys(bars(closes, opens, day))
    assert at("09:55") not in out.index and at("10:05") not in out.index
    assert at("10:10") in out.index


def test_whole_candle_also_needs_the_low_above_the_fast_average():
    closes, opens, day = rising(body=2.0)  # low 2 points under the close, the average 5
    lows = list(opens)
    lows[k("10:00")] = closes[k("10:00")] - 500  # long lower wick through the average
    data = bars(closes, opens, day, lows=lows)
    assert at("10:00") in buys(data).index
    out = buys(data, whole_candle=True)
    assert at("10:00") not in out.index and at("10:10") not in out.index
    assert at("10:15") in out.index


def test_the_candles_must_belong_to_the_same_session():
    first = bars(*rising(day=DAY))
    closes, opens, _ = rising(price=first["close"].iloc[-1] + 10)
    second = bars(closes, opens, DAY2)
    data = pd.concat([first, second])
    out = buys(data, window_start=900, window_end=1000)
    day2 = out[out.index.date == at("09:00", DAY2).date()]
    assert day2.index[0] == at("09:10", DAY2)  # 3rd bar of the day, not the 1st


def test_no_buy_in_a_downtrend_and_the_mirror_sells_with_both_sides():
    falling = 120_000.0 - 50.0 * np.arange(N)
    first = bars(falling, falling + 5, DAY)  # negative candles all day
    closes, opens, _ = rising(price=falling[-1])
    data = pd.concat([first, bars(closes, opens, DAY2)])
    trend = {"fast_window": 2, "mid_window": 20, "slow_window": 60}
    assert buys(data, **trend).empty  # mid still below slow on day 2 at 10:00
    target = run_strategy(NAME, data, {**trend, "both_sides": True})["target"]
    sells = target[target == -1]
    assert sells.empty  # day 1 trend not defined yet (60 bars), day 2 is rising
    mirror = run_strategy(NAME, first, {**SMALL, "both_sides": True})["target"]
    assert (mirror == -1).sum() == 13 and mirror[mirror == -1].index[0] == at("09:55")
    assert not (mirror == 1).any()


def test_engine_takes_one_trade_and_exits_at_the_400_point_target():
    closes, opens, day = rising(step=50.0)
    data = bars(closes, opens, day)
    out = run_strategy(NAME, data, SMALL)
    result = run_backtest(data, out, win_config(**SPECS[NAME].execution))
    trades = result.trades
    assert len(trades) == 1  # the setup repeats inside the window, but one entry per session
    trade = trades.iloc[0]
    assert trade["entry_time"] == at("10:00")
    assert trade["gross_pnl"] == pytest.approx(400 * 0.2)
    assert trade["exit_reason"] == "take_profit"


def test_engine_stop_is_400_points_below_the_fill():
    closes, opens, day = rising(step=50.0)
    closes[k("10:00"):] = closes[k("09:55")] - 50.0 * np.arange(1, N - k("10:00") + 1)
    opens[k("10:00")] = closes[k("09:55")]
    opens[k("10:00") + 1:] = closes[k("10:00"):-1]
    data = bars(closes, opens, day)
    trades = run_backtest(data, run_strategy(NAME, data, SMALL),
                          win_config(**SPECS[NAME].execution)).trades
    assert len(trades) == 1
    assert trades.iloc[0]["gross_pnl"] == pytest.approx(-400 * 0.2)
    assert trades.iloc[0]["exit_reason"] == "stop_loss"


def test_reset_on_roll_restarts_the_averages():
    first = bars(*rising(day=DAY))
    closes, opens, _ = rising(price=first["close"].iloc[-1] + 10)
    data = pd.concat([first, bars(closes, opens, DAY2).assign(contract=1)])
    day2 = data.index >= at("09:00", DAY2)
    reset = run_strategy(NAME, data, {"slow_window": 150, "reset_on_roll": True})["ma_slow"]
    carried = run_strategy(NAME, data, {"slow_window": 150})["ma_slow"]
    assert reset[day2].isna().all()  # 113 bars of the new contract: not enough for 150
    assert carried[day2].notna().sum() == 113 - 36  # the 150th bar overall is the 37th of day 2


def test_causal_on_random_data():
    rng = np.random.default_rng(3)
    closes = 100_000 + np.cumsum(rng.normal(0, 40, 2 * N)).round(-1)
    opens = np.r_[closes[0], closes[:-1]]
    data = pd.concat([bars(closes[:N], opens[:N], DAY), bars(closes[N:], opens[N:], DAY2)])
    params = {**SMALL, "window_start": 900, "window_end": 1800, "both_sides": True}
    assert check_no_lookahead(NAME, data, params, n_checks=40) > 0
    assert run_strategy(NAME, data, params)["target"].notna().any()


@pytest.mark.parametrize("bad", [{"n_candles": 0}, {"mid_window": 200, "slow_window": 50},
                                 {"window_start": 1100, "window_end": 1000},
                                 {"window_start": 1075}, {"fast_window": 2.5},
                                 {"average": "hull"}, {"fast_check": "first"}])
def test_invalid_parameters(bad):
    with pytest.raises((ValueError, TypeError)):
        run_strategy(NAME, bars(*rising()), bad)


def test_slug_and_baseline_exits():
    assert strategy_slug(NAME, {}) == (
        "candles_n_3_fw_9_mw_50_sw_200_ws_1000_we_1100_avg_sma_fc_all_bs")
    execution = SPECS[NAME].execution
    assert execution["stop_loss_points"] == execution["take_profit_points"] == 400.0
    assert execution["max_entries_per_session"] == 1


def test_sells_by_default_on_the_mirror_image_and_buy_only_turns_it_off():
    falling = 120_000.0 - 10.0 * np.arange(N)
    data = bars(falling, falling + 5)  # negative candles, closes below the averages
    target = run_strategy(NAME, data, SMALL)["target"]
    assert (target == -1).sum() == 13 and not (target == 1).any()
    assert run_strategy(NAME, data, {**SMALL, "both_sides": False})["target"].isna().all()


def test_fast_check_last_only_looks_at_the_latest_candle():
    closes, opens, day = rising()
    closes[k("09:55")] = closes[k("09:50")] - 30  # positive candle closing below the average
    opens[k("09:55")] = closes[k("09:55")] - 5
    data = bars(closes, opens, day)
    assert at("10:05") not in buys(data).index  # all three: 09:55 is still in the last three
    out = buys(data, fast_check="last")
    assert at("09:55") not in out.index and at("10:00") in out.index


@pytest.mark.parametrize("average", ["ema", "wma"])
def test_other_averages_match_their_definitions(average):
    rng = np.random.default_rng(1)
    closes = 100_000 + np.cumsum(rng.normal(0, 30, N)).round(-1)
    data = bars(closes, np.r_[closes[0], closes[:-1]])
    out = run_strategy(NAME, data, {**SMALL, "fast_window": 4, "average": average})["ma_fast"]
    c = data["close"]
    if average == "ema":
        expected = c.ewm(span=4, adjust=False, min_periods=4).mean()
    else:
        expected = c.rolling(4).apply(lambda x: (x * np.arange(1, 5)).sum() / 10, raw=True)
    pd.testing.assert_series_equal(out, expected, check_names=False)
    assert out.iloc[:3].isna().all()


def test_weighted_average_restarts_in_each_segment():
    from nexus_trade.strategies.common import weighted_mean

    series = pd.Series(np.arange(10, dtype=float))
    out = weighted_mean(series, 3, np.array([0] * 5 + [1] * 5))
    assert out.isna().tolist() == [True, True, False, False, False, True, True, False, False,
                                   False]
    assert out.iloc[2] == pytest.approx((0 * 1 + 1 * 2 + 2 * 3) / 6)
