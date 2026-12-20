"""Oil divergence on SYNTHETIC data: Brent alignment, entry rule, exits, and planted effects."""

import zipfile

import numpy as np
import pandas as pd
import pytest

from conftest import DAY, DAY2, TZ, win_bars, win_config
from nexus_trade.backtest import run_backtest
from nexus_trade.experiment import Experiment
from nexus_trade.oil import add_oil_change, load_histdata
from nexus_trade.strategies import SPECS, check_no_lookahead, run_strategy, strategy_slug
from nexus_trade.synthetic import synthetic_oil_win

NAME = "oil_divergence"
MINUTES = 565


def ts(text: str) -> pd.Timestamp:
    return pd.Timestamp(text, tz=TZ)


def day_bars(oil: float, win_at_10: float = 100_000.0, day: str = DAY, price: float = 100_000.0,
             after=None) -> pd.DataFrame:
    """One 1-minute session: open at ``price``, ``win_at_10`` known from 09:59:00 on."""
    closes = [price] * 58 + [win_at_10] * (MINUTES - 58)
    if after:
        for hhmm, v in after.items():
            h, m = map(int, hhmm.split(":"))
            k = h * 60 + m - 540
            closes[k:] = [v] * (MINUTES - k)
    opens = [price, *closes[:-1]]
    data = win_bars(day, closes=closes, opens=opens, n=MINUTES, minutes=1)
    return data.assign(contract=0, oil_change=oil)


def entry(data: pd.DataFrame, **params) -> pd.Series:
    out = run_strategy(NAME, data, params)
    return out["target"].dropna()


# --------------------------------------------------------------------------- Brent alignment


def test_oil_change_uses_only_prices_known_at_the_bar_close():
    data = day_bars(0.0).drop(columns="oil_change")
    known = pd.DatetimeIndex([ts("2026-10-04 09:00"), ts(f"{DAY} 09:55"), ts(f"{DAY} 10:00"),
                              ts(f"{DAY} 10:01")])
    out = add_oil_change(data, pd.Series([80.0, 81.0, 84.0, 999.0], index=known))["oil_change"]
    assert out[ts(f"{DAY} 09:58")] == pytest.approx(81 / 80 - 1)  # closes 09:59
    assert out[ts(f"{DAY} 09:59")] == pytest.approx(84 / 80 - 1)  # closes 10:00, not 10:01


def test_stale_or_missing_brent_gives_no_value_and_no_trade():
    data = day_bars(0.0).drop(columns="oil_change")
    old = pd.Series([80.0, 90.0], index=pd.DatetimeIndex(
        [ts("2026-10-04 09:00"), ts(f"{DAY} 09:40")]))
    joined = add_oil_change(data, old)
    assert np.isnan(joined["oil_change"][ts(f"{DAY} 09:59")])  # 20 minutes old
    assert entry(joined).empty
    too_old = old.copy()
    too_old.index = pd.DatetimeIndex([ts("2026-09-20 09:00"), ts(f"{DAY} 10:00")])
    assert np.isnan(add_oil_change(data, too_old)["oil_change"][ts(f"{DAY} 09:59")])


def test_histdata_clock_is_london_minus_5h_and_prices_are_stamped_at_the_bar_end(tmp_path):
    with zipfile.ZipFile(tmp_path / "BCOUSD_2026.zip", "w") as z:
        z.writestr("DAT.csv", "20260701 085900;1;1;1;71.5;0\n20260105 075900;1;1;1;60.5;0\n"
                              "20260316 075900;1;1;1;65.5;0\n")
        z.writestr("DAT.txt", "status report")
    brent = load_histdata(tmp_path)
    # 10:00 in Sao Paulo is 13:00 UTC: 08:00 on the file clock in winter and in mid-March (the
    # US has changed its clocks, London has not), 09:00 in summer
    assert list(brent.index) == [ts("2026-01-05 10:00"), ts("2026-03-16 10:00"),
                                 ts("2026-07-01 10:00")]
    assert list(brent) == [60.5, 65.5, 71.5]


# --------------------------------------------------------------------------- entry rule


@pytest.mark.parametrize(("oil", "win", "side"), [
    (-0.008, 100_900.0, -1),  # -0.8 - 0.9 = -1.7: sell
    (0.008, 99_100.0, 1),     # +1.7: buy
    (0.02, 100_300.0, 1),     # +1.7: buy, the index has not caught up
    (0.005, 102_200.0, -1),   # both up, index ahead: -1.7, sell (the delta decides, not oil)
    (-0.005, 97_800.0, 1),    # both down, index fell more: +1.7, buy
    (0.0, 98_000.0, 1),
    (0.02, 101_000.0, 0),     # delta 1.0: inside the threshold
    (-0.0149, 100_000.0, 0),
])
def test_entry_rule(oil, win, side):
    data = day_bars(oil, win)
    events = entry(data)
    if side == 0:
        assert events.empty
        return
    assert list(events.index) == [ts(f"{DAY} 09:58")] and events.iloc[0] == side
    assert entry(data, against_oil=True).iloc[0] == -side


def test_prices_after_0959_are_not_used():
    data = day_bars(0.02)
    late = data.copy()
    late.loc[ts(f"{DAY} 09:59"):, ["close", "oil_change"]] = [103_000.0, -0.05]
    assert entry(data).equals(entry(late).loc[: ts(f"{DAY} 09:58")])
    assert list(entry(late).index) == [ts(f"{DAY} 09:58")]


def test_index_change_from_the_open_or_from_the_previous_close():
    first = day_bars(0.0, day=DAY, price=98_000.0, win_at_10=98_000.0)
    second = day_bars(0.02, day=DAY2)  # opens 2.04% above the previous close, flat since
    data = pd.concat([first, second])
    assert len(entry(data)) == 1  # from the open: gap 2.0
    assert entry(data, from_previous_close=True).empty  # oil +2%, index +2.04%
    rolled = data.assign(contract=np.where(data["session"] == second["session"].iloc[0], 1, 0))
    assert entry(rolled.assign(oil_change=0.05), from_previous_close=True).empty


def test_late_session_and_bad_parameters():
    data = day_bars(0.02)
    assert len(entry(data.iloc[5:])) == 1  # opening auction ended at 09:05
    assert entry(data.iloc[11:]).empty
    for bad in ({"stop_pct": 0}, {"payoff": 0}, {"min_gap_pct": -1}, {"decision_time": 1075}):
        with pytest.raises(ValueError):
            run_strategy(NAME, data, bad)
    with pytest.raises(ValueError, match="oil_change"):
        run_strategy(NAME, data.drop(columns="oil_change"), {})


# --------------------------------------------------------------------------- exits


@pytest.mark.parametrize(("later", "reason", "points"), [
    (100_300.0, "take_profit", 225.0),  # bought at 100,000: stop 150, target 225 points
    (99_800.0, "stop_loss", -150.0),
    (100_100.0, "session_close", 100.0),
])
def test_stop_target_and_session_close(later, reason, points):
    data = day_bars(0.02, after={"10:30": later})
    signals = run_strategy(NAME, data, {})
    trades = run_backtest(data, signals, win_config(**SPECS[NAME].execution)).trades
    assert len(trades) == 1
    t = trades.iloc[0]
    assert (t["direction"], t["entry_time"]) == ("long", ts(f"{DAY} 09:59"))
    assert t["exit_reason"] == reason
    assert t["net_pnl"] == pytest.approx(points * 0.2 - 0.5)


def test_stop_and_target_points_at_168000():
    data = day_bars(0.026, win_at_10=168_000.0, price=168_000.0 / 1.009)
    row = run_strategy(NAME, data, {}).loc[ts(f"{DAY} 09:58")]
    assert row["target"] == 1
    assert (row["stop_points"], row["target_points"]) == (pytest.approx(252), pytest.approx(378))
    signals = run_strategy(NAME, data, {})
    trade = run_backtest(data, signals, win_config(**SPECS[NAME].execution)).trades.iloc[0]
    # 168,000 - 252 and + 378 are not multiples of 5 points: rounded away from the entry
    assert (trade["stop_price"], trade["target_price"]) == (167_745.0, 168_380.0)


def test_slug_is_a_valid_file_name():
    assert strategy_slug(NAME, {}) == "oil_div_gap_1p5_sl_0p15_rr_1p5_at_959"


# --------------------------------------------------------------------------- planted effects


def trades_of(effect: float, against: bool = False, seed: int = 1) -> pd.DataFrame:
    data, _ = synthetic_oil_win(sessions=250, effect_pct=effect, seed=seed)
    exp = Experiment.win("2024-01-01", "2026-12-31", strategy=NAME,
                         params={"against_oil": against}, timeframe="1m")
    return run_backtest(data, run_strategy(NAME, data, exp.params), exp.backtest_config()).trades


def test_planted_effects_are_found_with_the_right_sign():
    catching_up = trades_of(0.4)
    assert len(catching_up) > 60
    assert catching_up["net_pnl"].mean() > 0 and (catching_up["net_pnl"] > 0).mean() > 0.55
    assert trades_of(-0.4)["net_pnl"].mean() < 0
    assert trades_of(-0.4, against=True)["net_pnl"].mean() > 0


def test_causal_on_synthetic_data():
    data, _ = synthetic_oil_win(sessions=12, effect_pct=0.4, seed=3)
    assert check_no_lookahead(NAME, data, {}, n_checks=20) > 0
