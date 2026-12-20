"""Strategy library on SYNTHETIC bars: indicator values, signal rules, resets, causality."""

import numpy as np
import pandas as pd
import pytest

from conftest import DAY, DAY2, TZ, make_session, win_bars, win_config
from nexus_trade.backtest import run_backtest
from nexus_trade.strategies import SPECS, check_no_lookahead, run_strategy
from nexus_trade.strategies.bollinger import bollinger_reversion
from nexus_trade.strategies.common import crossover, wilder_rsi
from nexus_trade.strategies.donchian import donchian_breakout
from nexus_trade.strategies.ema_crossover import ema_crossover
from nexus_trade.strategies.moving_average import moving_average_crossover
from nexus_trade.strategies.opening_gap import opening_gap_reversal
from nexus_trade.strategies.opening_range import opening_range_breakout
from nexus_trade.strategies.rsi import rsi_reversion


def at(hhmm: str, day: str = DAY) -> pd.Timestamp:
    return pd.Timestamp(f"{day} {hhmm}", tz=TZ)


def random_walk(n: int, seed: int, start: float = 100_000.0, step: float = 25.0) -> np.ndarray:
    rng = np.random.default_rng(seed)
    return start + np.round(np.cumsum(rng.normal(0, step, n)) / 5) * 5


def two_sessions(seed: int = 1, contract_change: bool = False) -> pd.DataFrame:
    closes = random_walk(226, seed)
    first = win_bars(DAY, closes=closes[:113], opens=np.r_[closes[0], closes[:112]])
    second = win_bars(DAY2, closes=closes[113:], opens=np.r_[closes[112], closes[113:225]])
    data = pd.concat([first, second])
    data["high"] = data[["open", "close"]].max(axis=1) + 10
    data["low"] = data[["open", "close"]].min(axis=1) - 10
    data["contract"] = np.where(data["session"] == data["session"].iloc[-1],
                                1 if contract_change else 0, 0)
    return data


# --------------------------------------------------------------------------- crossover rule


def lines(diffs) -> tuple[pd.Series, pd.Series]:
    idx = pd.RangeIndex(len(diffs))
    slow = pd.Series(100.0, index=idx)
    return slow + pd.Series(diffs, index=idx, dtype=float), slow


@pytest.mark.parametrize(("diffs", "up", "down"), [
    ([1, 0, 1], [], []),            # a tie inside a trend is not a cross
    ([1, 0, -1], [], [2]),          # the cross happens when the sign really changes
    ([-1, 0, 0, 1], [3], []),
    ([0, 0, 1], [], []),            # no direction before the first nonzero sign
    ([np.nan, -1, 1, -1], [2], [3]),
])
def test_sign_change_crossover(diffs, up, down):
    fast, slow = lines(diffs)
    cross_up, cross_down = crossover(fast, slow, None)
    assert list(np.flatnonzero(cross_up)) == up
    assert list(np.flatnonzero(cross_down)) == down


def test_legacy_crossover_treats_ties_as_below():
    fast, slow = lines([1, 0, 1])
    cross_up, cross_down = crossover(fast, slow, None, legacy=True)
    assert list(np.flatnonzero(cross_down)) == [1]
    assert list(np.flatnonzero(cross_up)) == [2]


def test_crossover_needs_both_bars_in_the_same_segment():
    fast, slow = lines([-1, 1, 1, -1])
    segments = np.array([0, 1, 1, 1])
    cross_up, cross_down = crossover(fast, slow, segments)
    assert not cross_up.any()  # bar 0 -> 1 crosses a segment boundary
    assert list(np.flatnonzero(cross_down)) == [3]


def test_sma_default_matches_legacy_without_ties():
    closes = random_walk(300, 7) + 0.123  # off-grid: equal averages are practically impossible
    data = make_session(n=300, opens=closes, closes=closes)
    new = moving_average_crossover(data, 5, 13)
    old = moving_average_crossover(data, 5, 13, legacy_equality=True)
    pd.testing.assert_frame_equal(new, old)


def test_sma_legacy_reproduces_the_previous_rule_with_ties():
    closes = [10, 10, 10, 10, 11, 11, 11, 11]  # flat start: the SMAs are equal (a tie)
    data = make_session(n=len(closes), opens=closes, closes=closes)
    assert moving_average_crossover(data, 2, 3)["signal"].tolist() == [0] * 8
    legacy = moving_average_crossover(data, 2, 3, legacy_equality=True)["signal"].tolist()
    assert legacy == [0, 0, 0, 0, 1, 0, -1, 0]  # the second tie counts as a cross down


def test_reset_on_roll_needs_metadata_and_restarts_at_the_roll():
    data = two_sessions(contract_change=True)
    with pytest.raises(ValueError, match="contract"):
        moving_average_crossover(data.drop(columns="contract"), 3, 5, reset_on_roll=True)
    out = moving_average_crossover(data, 3, 5, reset_on_roll=True)
    second = out[data["session"] == data["session"].iloc[-1]]
    assert second["sma_5"].iloc[:4].isna().all() and second["sma_5"].iloc[4:].notna().all()
    same_contract = moving_average_crossover(two_sessions(), 3, 5, reset_on_roll=True)
    assert same_contract["sma_5"].iloc[113:117].notna().all()  # no restart without a roll


# --------------------------------------------------------------------------- EMA


def test_ema_values_and_session_restart():
    data = two_sessions()
    out = ema_crossover(data, 3, 8, reset_each_session=True)
    day2 = data["session"] == data["session"].iloc[-1]
    expected = data.loc[day2, "close"].ewm(span=8, adjust=False, min_periods=8).mean()
    pd.testing.assert_series_equal(out.loc[day2, "ema_8"], expected, check_names=False)
    continuous = ema_crossover(data, 3, 8)
    expected_all = data["close"].ewm(span=8, adjust=False, min_periods=8).mean()
    pd.testing.assert_series_equal(continuous["ema_8"], expected_all, check_names=False)
    with pytest.raises(ValueError):
        ema_crossover(data, 8, 3)


# --------------------------------------------------------------------------- Donchian


def test_donchian_channel_excludes_the_current_bar():
    highs = [10, 12, 11, 13, 12, 14]
    data = make_session(n=6, opens=[9] * 6, closes=[9, 9, 9, 9, 9, 15])
    data["high"] = highs
    data["low"] = [8] * 6
    out = donchian_breakout(data, window=3)
    assert out["donchian_upper"].iloc[:3].isna().all()  # warm-up
    assert out["donchian_upper"].iloc[3] == 12  # max of bars 0-2, not bar 3's 13
    assert out["donchian_upper"].iloc[5] == 13  # bars 2-4
    assert out["signal"].tolist() == [0, 0, 0, 0, 0, 1]


def test_donchian_short_and_reset():
    data = two_sessions(seed=3)
    out = donchian_breakout(data, window=10, reset_each_session=True)
    day2 = np.flatnonzero(data["session"] == data["session"].iloc[-1])
    assert out["donchian_upper"].iloc[day2[:10]].isna().all()
    assert (out["signal"] == -1).any() and (out["signal"] == 1).any()


# --------------------------------------------------------------------------- Bollinger


def test_bollinger_bands_use_population_std():
    closes = random_walk(60, 11)
    data = make_session(n=60, opens=closes, closes=closes)
    out = bollinger_reversion(data, window=20, num_std=2.0)
    window = pd.Series(closes[20:40])
    assert out["bb_middle"].iloc[39] == pytest.approx(window.mean())
    assert out["bb_upper"].iloc[39] == pytest.approx(window.mean() + 2 * window.std(ddof=0))


def test_bollinger_entries_exits_and_zero_variance():
    closes = [100.0] * 25 + [90.0, 95.0, 101.0]
    data = make_session(n=len(closes), opens=closes, closes=closes)
    out = bollinger_reversion(data, window=20, num_std=2.0)
    assert out["target"].iloc[:25].isna().all()  # flat prices: zero variance, no signal
    assert out["target"].iloc[25] == 1  # the close drops below the lower band
    assert not out["exit_long"].iloc[25]
    assert out["exit_long"].iloc[27]  # back above the middle band


def test_bollinger_exit_never_reverses_in_the_engine():
    # long at the lower band, then a jump through the middle AND the upper band
    closes = [100.0, 100.5] * 10 + [96.0, 99.0, 120.0]
    closes += [120.0] * (113 - len(closes))  # a full session (bars up to the flatten time)
    data = win_bars(closes=closes, opens=closes)
    out = bollinger_reversion(data, window=20, num_std=2.0)
    assert out["target"].iloc[20] == 1 and out["target"].iloc[22] == -1
    assert out["exit_long"].iloc[22]
    cfg = win_config(entries_only_when_flat=True, flatten_time="18:00")
    result = run_backtest(data, out, cfg)
    assert list(result.trades["direction"]) == ["long"]
    assert result.trades.iloc[0]["exit_reason"] == "exit_signal"


# --------------------------------------------------------------------------- RSI


def reference_rsi(closes, window):
    """Independent textbook implementation (Wilder 1978)."""
    out = [np.nan] * len(closes)
    deltas = np.diff(closes)
    gains = [max(d, 0) for d in deltas]
    losses = [max(-d, 0) for d in deltas]
    avg_g, avg_l = sum(gains[:window]) / window, sum(losses[:window]) / window
    for k in range(window, len(closes)):
        if k > window:
            avg_g = (avg_g * (window - 1) + gains[k - 1]) / window
            avg_l = (avg_l * (window - 1) + losses[k - 1]) / window
        out[k] = 100 - 100 / (1 + avg_g / avg_l) if avg_l else (100.0 if avg_g else 50.0)
    return np.array(out)


def test_wilder_rsi_matches_reference():
    closes = np.array([44.34, 44.09, 44.15, 43.61, 44.33, 44.83, 45.10, 45.42, 45.84, 46.08,
                       45.89, 46.03, 45.61, 46.28, 46.28, 46.00, 46.03, 46.41, 46.22, 45.64])
    rsi = wilder_rsi(pd.Series(closes), 14, None).to_numpy()
    np.testing.assert_allclose(rsi, reference_rsi(closes, 14), equal_nan=True)
    assert rsi[14] == pytest.approx(70.46, abs=0.01)  # the classic worked example
    assert np.isnan(rsi[:14]).all()


@pytest.mark.parametrize(("closes", "value"), [([10.0] * 20, 50.0),
                                               (list(range(1, 21)), 100.0),
                                               (list(range(20, 0, -1)), 0.0)])
def test_rsi_edge_cases(closes, value):
    assert wilder_rsi(pd.Series(closes, dtype=float), 5, None).iloc[-1] == value


def test_rsi_signals_and_suppression():
    closes = [100.0] * 3 + [99.0, 98.0, 97.0, 96.0, 95.0, 96.5, 98.0, 99.0]
    data = make_session(n=len(closes), opens=closes, closes=closes)
    out = rsi_reversion(data, window=3, lower=30.0, upper=70.0)
    rsi = out["rsi"]
    entries = np.flatnonzero(out["target"] == 1)
    for k in entries:
        assert rsi.iloc[k - 1] < 30 <= rsi.iloc[k] < 50
    assert (out["exit_long"] == (rsi >= 50)).all()
    with pytest.raises(ValueError):
        rsi_reversion(data, lower=60.0, upper=70.0)


# --------------------------------------------------------------------------- ORB


def orb_data(**bars) -> pd.DataFrame:
    return win_bars(**bars)


def test_orb_freezes_the_range_and_waits_for_it():
    data = orb_data(highs={"09:05": 100_200.0}, lows={"09:10": 99_900.0},
                    closes={"10:00": 100_150.0, "10:05": 100_160.0, "10:10": 100_050.0,
                            "10:15": 100_120.0})
    out = opening_range_breakout(data, range_minutes=15)
    assert out.loc[: at("09:10"), "opening_high"].isna().all()  # masked while forming
    assert out.loc[at("09:15"), "opening_high"] == 100_200.0  # the 09:05 high
    assert out.loc[at("09:15"), "opening_low"] == 99_900.0
    assert out.loc[: at("09:10"), "target"].isna().all()
    events = out.index[out["target"].notna()]
    assert list(events) == []  # 100,150 / 100,160 never close above the 100,200 high
    data2 = orb_data(closes={"10:00": 100_250.0, "10:05": 100_260.0, "10:10": 100_000.0,
                             "10:15": 100_300.0, "11:00": 99_800.0})
    out2 = opening_range_breakout(data2, range_minutes=15)
    assert list(out2.index[out2["target"] == 1]) == [at("10:00"), at("10:15")]  # fresh only
    assert list(out2.index[out2["target"] == -1]) == [at("11:00")]


def test_orb_skips_incomplete_ranges_and_straddling_bars():
    data = orb_data(closes={"10:00": 100_500.0}).drop(index=at("09:05"))
    out = opening_range_breakout(data, range_minutes=15)
    assert out["target"].isna().all()
    assert (out.loc[at("09:15"):, "range_status"] == "skipped: incomplete opening range").all()
    with pytest.raises(ValueError, match="straddle"):
        opening_range_breakout(orb_data(), range_minutes=7)
    with pytest.raises(ValueError, match="session_open"):
        opening_range_breakout(orb_data().drop(columns="session_open"))


def test_orb_one_entry_with_baseline_exits_in_the_engine():
    data = orb_data(closes={"10:00": 100_250.0, "10:15": 100_300.0},
                    highs={"10:30": 100_500.0})
    out = opening_range_breakout(data)
    cfg = win_config(**{k: v for k, v in SPECS["opening_range_breakout"].execution.items()})
    result = run_backtest(data, out, cfg)
    assert len(result.trades) == 1
    trade = result.trades.iloc[0]
    assert trade["entry_time"] == at("10:05")
    assert trade["exit_reason"] == "take_profit"
    assert trade["target_price"] == 100_150.0 + 0  # entry at the 10:05 open (100,000) + 150


# --------------------------------------------------------------------------- opening gap


def gap_data(first_open: float, prev_close: float = 100_000.0, **kwargs) -> pd.DataFrame:
    day1 = win_bars(DAY, closes={"18:20": prev_close})
    day2 = win_bars(DAY2, price=first_open)
    data = pd.concat([day1, day2])
    data["contract"] = 0
    return data


@pytest.mark.parametrize(("first_open", "target"), [(100_400.0, -1), (99_600.0, 1),
                                                    (100_200.0, None)])
def test_gap_direction_and_threshold(first_open, target):
    out = opening_gap_reversal(gap_data(first_open), min_gap=300.0)
    first = at("09:00", DAY2)
    assert out.loc[first, "gap_points"] == first_open - 100_000.0
    if target is None:
        assert out["target"].isna().all()
    else:
        assert out.loc[first, "target"] == target
        assert out["target"].notna().sum() == 1


def test_gap_executes_after_the_first_bar_not_at_the_open():
    data = gap_data(100_400.0)
    out = opening_gap_reversal(data)
    cfg = win_config(**SPECS["opening_gap_reversal"].execution)
    trade = run_backtest(data, out, cfg).trades.iloc[0]
    assert trade["entry_signal_time"] == at("09:00", DAY2)
    assert trade["entry_time"] == at("09:05", DAY2)


@pytest.mark.parametrize("problem", ["no_contract", "roll", "previous_incomplete", "late_start"])
def test_gap_skips_uncomparable_sessions(problem):
    data = gap_data(100_400.0)
    if problem == "no_contract":
        data = data.drop(columns="contract")
    elif problem == "roll":
        data.loc[data["session"] == data["session"].iloc[-1], "contract"] = 1
    elif problem == "previous_incomplete":
        data = data.drop(index=at("18:20"))
    else:
        data = data.drop(index=at("09:00", DAY2))
    out = opening_gap_reversal(data)
    assert out["target"].isna().all()
    assert out["gap_status"].iloc[-1].startswith("skipped")


# --------------------------------------------------------------------------- every strategy


@pytest.mark.parametrize("name", sorted(SPECS))
def test_every_strategy_is_causal_and_follows_the_contract(name):
    data = two_sessions(seed=5).assign(oil_change=0.03, fair_gap=2.0)  # read by one strategy each
    out = run_strategy(name, data, {})
    assert out.index.equals(data.index)
    assert check_no_lookahead(name, data, {}, n_checks=30) > 0
    # Appending future bars never changes past output.
    head = run_strategy(name, data.iloc[:150], {})
    pd.testing.assert_frame_equal(head, out.iloc[:150], check_dtype=False)


@pytest.mark.parametrize("name", sorted(SPECS))
def test_every_strategy_runs_in_the_engine(name):
    data = two_sessions(seed=9).assign(oil_change=0.03, fair_gap=2.0)  # read by one strategy each
    out = run_strategy(name, data, {})
    execution = SPECS[name].execution
    result = run_backtest(data, out, win_config(**execution))
    assert result.portfolio["quantity"].groupby(result.portfolio["session"]).last().eq(0).all()
    final = result.portfolio["equity"].iloc[-1]
    assert final == pytest.approx(10_000 + result.trades["net_pnl"].sum())
