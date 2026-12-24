"""Paper-trading tracker on SYNTHETIC data: frozen plan, append-only records, stop and status."""

import json
from datetime import date

import numpy as np
import pandas as pd
import pytest

from conftest import win_bars
from nexus_trade import paper
from nexus_trade.data import resample_ohlcv

DAYS = [d.strftime("%Y-%m-%d") for d in pd.bdate_range("2026-03-09", periods=50)]
FREEZE = pd.Timestamp(DAYS[39]).date()
NEW = [pd.Timestamp(d).date() for d in DAYS[40:]]


def make_inputs(last: int = len(DAYS), drop: tuple[str, int] | None = None,
                shift: float = 0.0) -> paper.Inputs:
    """Random-walk WIN bars up to session number ``last``; ``drop=(day, n)`` loses that day's
    last n minutes and ``shift`` adds points to everything after the first tracked midday."""
    rng = np.random.default_rng(3)
    frames, price = [], 150_000.0
    for day in DAYS:
        closes = price + np.round(rng.normal(0, 40, 565).cumsum() / 5) * 5
        opens = np.r_[price, closes[:-1]]
        bars = win_bars(day, opens=opens, closes=closes, n=565, minutes=1)
        gap = np.full(565, np.nan)
        gap[58] = rng.normal(0, 1.5)
        frames.append(bars.assign(contract=0, fair_gap=gap))
        price = float(closes[-1])
    one = pd.concat(frames[:last])
    if shift:
        later = one.index >= pd.Timestamp(f"{DAYS[40]} 12:00", tz=one.index.tz)
        one.loc[later, ["open", "high", "low", "close"]] += shift
    if drop:
        day = one.index[one["session"] == pd.Timestamp(drop[0]).date()]
        one = one.drop(day[-drop[1]:])
    five = resample_ohlcv(one, "5m")
    if "contract" not in five.columns:
        five["contract"] = 0
    return paper.Inputs({"5m": five, "1m": one},
                        paper.data_problems({"WIN 5m": five, "WIN 1m": one}))


@pytest.fixture(scope="module")
def full():
    return make_inputs()


@pytest.fixture(scope="module")
def frozen(tmp_path_factory, full):
    folder = tmp_path_factory.mktemp("plan")
    paper.freeze_plan(full, FREEZE, (pd.Timestamp(DAYS[0]).date(), FREEZE), folder)
    return folder / "plan.json"


@pytest.fixture
def study(tmp_path, frozen):
    (tmp_path / "plan.json").write_text(frozen.read_text("utf-8"), encoding="utf-8")
    return paper.load_plan(tmp_path), tmp_path


def test_records_only_sessions_after_the_freeze_and_only_once(study, full):
    plan, folder = study
    first = paper.record(plan, make_inputs(last=43), folder, prices_dir=folder / "local")
    assert first.recorded == NEW[:3] and not first.waiting
    before = (folder / "sessions.csv").read_text("utf-8")
    second = paper.record(plan, full, folder, prices_dir=None)
    assert second.recorded == NEW[3:] and not second.changed
    assert paper.record(plan, full, folder, prices_dir=None) == paper.Update([], {}, [])
    assert (folder / "sessions.csv").read_text("utf-8").startswith(before)
    sessions, trades = paper.load_records(plan, folder)
    assert len(sessions) == 3 * len(NEW)
    assert len(trades) == sessions["trades"].sum() > 0
    # the two steps give what one uninterrupted run gives
    whole, _ = paper.simulate_plan(plan, full, NEW[0], NEW[-1])
    key = ["session", "strategy"]
    pd.testing.assert_series_equal(sessions.set_index(key)["net"].sort_index(),
                                   whole.set_index(key)["net"].sort_index(), check_dtype=False)


def test_committed_records_hold_no_prices(study, full):
    plan, folder = study
    paper.record(plan, full, folder, prices_dir=folder / "local")
    for name in ("sessions.csv", "trades.csv"):
        frame = pd.read_csv(folder / name)
        assert not [c for c in frame.columns if "price" in c]
        assert np.nanmax(frame.select_dtypes("number").abs()) < 50_000  # index: 150,000
    assert "entry_price" in pd.read_csv(folder / "local" / "trades_with_prices.csv").columns


def test_revised_data_is_reported_and_the_record_kept(study, full):
    plan, folder = study
    paper.record(plan, full, folder, prices_dir=None)
    before = (folder / "sessions.csv").read_text("utf-8")
    result = paper.record(plan, make_inputs(shift=900.0), folder, prices_dir=None)
    assert result.changed and not result.recorded
    assert (folder / "sessions.csv").read_text("utf-8") == before


def test_incomplete_session_waits_then_is_recorded_with_a_note(study):
    plan, folder = study
    short = (DAYS[41], 200)
    result = paper.record(plan, make_inputs(last=44, drop=short), folder, prices_dir=None)
    assert result.recorded == [NEW[0], NEW[2], NEW[3]]
    assert list(result.waiting) == [NEW[1]]
    result = paper.record(plan, make_inputs(last=45, drop=short), folder, prices_dir=None)
    assert result.recorded == [NEW[1], NEW[4]]
    sessions, _ = paper.load_records(plan, folder)
    assert (sessions.loc[sessions["session"] == NEW[1], "note"] != "").all()
    assert list(sessions["session"]) == sorted(sessions["session"])


def test_plan_is_written_once_and_an_edited_one_is_refused(study, full):
    plan, folder = study
    with pytest.raises(FileExistsError):
        paper.freeze_plan(full, FREEZE, (FREEZE, FREEZE), folder)
    paper.record(plan, full, folder, prices_dir=None)
    plan["strategies"][0]["drawdown_limit"] += 1
    (folder / "plan.json").write_text(json.dumps(plan), encoding="utf-8")
    with pytest.raises(ValueError, match="plan.json changed"):
        paper.record(paper.load_plan(folder), full, folder, prices_dir=None)


def test_limit_is_the_fall_reached_one_year_in_ten(frozen, full):
    plan = json.loads(frozen.read_text("utf-8"))
    s = plan["strategies"][0]
    exp = paper.experiment_from_record(s["experiment"])
    daily, _ = paper.simulate(exp, full.data[exp.timeframe], pd.Timestamp(DAYS[0]).date(), FREEZE)
    falls = paper.year_drawdowns(daily["net"].to_numpy())
    assert (falls >= s["drawdown_limit"]).mean() <= 0.10 < (
        falls >= s["drawdown_limit"] - 20).mean() + 0.01
    assert paper.year_drawdowns(np.full(50, 5.0) + np.eye(1, 50)[0]).max() == 0  # only gains


def test_history_after_the_freeze_is_refused(tmp_path, full):
    with pytest.raises(ValueError, match="history"):
        paper.freeze_plan(full, FREEZE, (FREEZE, NEW[0]), tmp_path)


def test_stop_counts_the_fall_from_the_best_point():
    days = [date(2027, 1, d) for d in (4, 5, 6, 7)]
    net = pd.Series([100.0, -60.0, -50.0, 500.0], index=days)
    assert paper.stop_session(net, 110.0) == days[2]  # 100 -> -10
    assert paper.stop_session(net, 110.01) is None
    assert paper.stop_session(-net.abs(), 100.0) == days[0]  # a loss from the start counts


def test_sessions_after_a_stop_do_not_count(study, full):
    plan, folder = study
    paper.record(plan, full, folder, prices_dir=None)
    sessions, trades = paper.load_records(plan, folder)
    name = plan["strategies"][0]["name"]
    sessions["net"] = 0.0
    sessions.loc[(sessions["strategy"] == name) & (sessions["session"] == NEW[2]), "net"] = -1e6
    sessions.loc[(sessions["strategy"] == name) & (sessions["session"] == NEW[4]), "net"] = 9e6
    items = {p.name: p for p in paper.progress(plan, sessions, trades)}
    assert items[name].stopped == NEW[2] and items[name].status == f"Stopped on {NEW[2]}"
    assert items[name].net.sum() == items[paper.ALL].net.sum() == -1e6
    assert len(items[paper.ALL].net) == len(NEW)


def test_page_before_and_after_the_first_session(study, full):
    plan, folder = study
    before = paper.plan_hash(plan)
    text = paper.write_page(plan, folder).read_text("utf-8")
    chart = folder / "figures" / "gains_losses.png"
    assert "No sessions recorded yet" in text
    assert "gains_losses" not in text and not chart.exists()
    paper.record(plan, full, folder, prices_dir=None)
    text = paper.write_page(plan, folder).read_text("utf-8")
    assert f"{len(NEW)} sessions recorded" in text and "Latest trades" in text
    assert (folder / "figures" / "progress.png").exists()
    assert "Gains and losses per month" in text and chart.exists()
    assert "per quarter" in paper.write_page(plan, folder, "quarter").read_text("utf-8")
    assert paper.plan_hash(paper.load_plan(folder)) == before


def test_a_closed_terminal_is_never_started(study, full, monkeypatch, capsys):
    plan, folder = study
    monkeypatch.setenv("NEXUS_MT5_OFFLINE", "")  # restored afterwards
    monkeypatch.setattr(paper, "terminal_running", lambda: False)
    monkeypatch.setattr(paper, "load_plan", lambda: plan)

    def load():
        from nexus_trade.mt5 import offline
        assert offline()
        return full

    monkeypatch.setattr(paper, "load_inputs", load)
    monkeypatch.setattr(paper, "record", lambda *_: paper.Update([], {}, []))
    monkeypatch.setattr(paper, "write_page", lambda *_: folder)
    monkeypatch.setattr(paper, "load_records", lambda *_: (
        pd.DataFrame(columns=paper.SESSION_COLUMNS), pd.DataFrame(columns=paper.TRADE_COLUMNS)))
    assert paper.main([]) == 0
    assert "MetaTrader 5 is not open" in capsys.readouterr().out
