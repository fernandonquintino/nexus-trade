"""Data loading and validation tests (synthetic data, no network)."""

from datetime import date, time

import numpy as np
import pandas as pd
import pytest

from conftest import TZ, make_session
from nexus_trade import data as nd
from nexus_trade.market import b3_session_hours


def raw_bars(stamps, rows) -> pd.DataFrame:
    """rows: (open, high, low, close, volume) tuples; stamps: local time strings."""
    idx = pd.DatetimeIndex([pd.Timestamp(s, tz=TZ) for s in stamps], name="timestamp")
    return pd.DataFrame(rows, index=idx, columns=nd.OHLCV, dtype=float)


GOOD = (10.0, 10.2, 9.9, 10.1, 500)


def test_prepare_data_removes_and_reports_bad_rows():
    stamps = [
        "2026-10-05 10:10",  # unsorted on purpose (comes before 10:05 in the input)
        "2026-10-05 10:05",
        "2026-10-05 10:05",  # exact duplicate
        "2026-10-05 10:15",  # missing close
        "2026-10-05 10:20",  # non-positive price
        "2026-10-05 10:25",  # high below close: inconsistent OHLC
        "2026-10-05 10:30",  # zero volume
        "2026-10-05 09:50",  # before the 10:00 open
        "2026-10-05 17:00",  # at/after the 17:00 close (US DST in effect)
        "2026-10-05 10:35",
    ]
    rows = [GOOD, GOOD, GOOD, (10, 10.2, 9.9, np.nan, 500), (0, 10.2, 9.9, 10, 500),
            (10, 10.05, 9.9, 10.1, 500), (10, 10.2, 9.9, 10.1, 0), GOOD, GOOD, GOOD]
    data, report = nd.prepare_data(raw_bars(stamps, rows))
    assert report.removed == {
        "exact_duplicates": 1, "missing_values": 1, "invalid_values": 1,
        "ohlc_inconsistent": 1, "zero_volume": 1, "outside_session": 2,
    }
    assert [t.strftime("%H:%M") for t in data.index] == ["10:05", "10:10", "10:35"]
    assert data.index.is_monotonic_increasing
    assert str(data.index.tz) == TZ
    assert (data["session"] == date(2026, 10, 5)).all()
    assert any("chronological" in n for n in report.notes)
    session = report.sessions.loc[date(2026, 10, 5)]
    assert session["expected_bars"] == 84 and session["missing_bars"] == 81
    assert session["starts_late"] and session["ends_early"]


def test_conflicting_duplicates_raise():
    stamps = ["2026-10-05 10:05", "2026-10-05 10:05"]
    with pytest.raises(ValueError, match="conflicting"):
        nd.prepare_data(raw_bars(stamps, [GOOD, (10.0, 10.3, 9.9, 10.2, 700)]))


def test_naive_timestamps_rejected_but_converted_from_other_timezones():
    naive = raw_bars(["2026-10-05 10:05"], [GOOD])
    naive.index = naive.index.tz_localize(None)
    with pytest.raises(ValueError, match="timezone-aware"):
        nd.prepare_data(naive)
    utc = raw_bars(["2026-10-05 10:05", "2026-10-05 10:10"], [GOOD, GOOD])
    utc.index = utc.index.tz_convert("UTC")  # 13:05 UTC == 10:05 in Sao Paulo
    data, _ = nd.prepare_data(utc)
    assert data.index[0].strftime("%H:%M") == "10:05"


def test_load_file_csv_localizes_naive_timestamps(tmp_path):
    path = tmp_path / "bars.csv"
    pd.DataFrame({
        "Date": ["2026-10-05 10:00", "2026-10-05 10:05"],
        "Open": [10, 10.1], "High": [10.2, 10.2], "Low": [9.9, 10], "Close": [10.1, 10.1],
        "Vol": [100, 200],
    }).to_csv(path, index=False)
    raw = nd.load_file(path, column_map={"Date": "timestamp", "Vol": "volume"})
    assert str(raw.index.tz) == TZ and raw.index[0].hour == 10
    data, report = nd.prepare_data(raw)
    assert len(data) == 2 and report.timeframe == pd.Timedelta(minutes=5)


def test_b3_session_hours_follow_us_daylight_saving_time():
    assert b3_session_hours(date(2026, 10, 30)) == (time(10), time(17))  # US DST
    assert b3_session_hours(date(2026, 11, 3)) == (time(10), time(18))  # B3 change verified
    assert b3_session_hours(date(2026, 3, 6)) == (time(10), time(18))
    assert b3_session_hours(date(2026, 3, 9)) == (time(10), time(17))


def test_resample_aggregates_within_sessions_without_filling():
    opens = list(range(10, 19))  # 9 bars, 10:00 -> 10:40
    bars = make_session(n=9, opens=opens, closes=[o + 1 for o in opens])
    bars = bars.drop(bars.index[3:6])  # 10:15-10:25 missing entirely
    out = nd.resample_ohlcv(bars, "15m")
    assert [t.strftime("%H:%M") for t in out.index] == ["10:00", "10:30"]  # empty bin dropped
    first, second = out.iloc[0], out.iloc[1]
    assert (first["open"], first["close"], first["volume"]) == (10, 13, 3000)
    assert first["high"] == pytest.approx(13.01) and first["low"] == pytest.approx(9.99)
    assert (second["open"], second["close"]) == (16, 19)
    assert (out["session"] == date(2026, 10, 5)).all()


def test_check_coverage_reports_gaps_and_raises_without_data():
    data = pd.concat([make_session("2026-10-06"), make_session("2026-10-08")])
    lines = nd.check_coverage(data, "2026-10-05", "2026-10-09")
    text = "\n".join(lines)
    assert "effective start is 2026-10-06" in text
    assert "effective end is 2026-10-08" in text
    assert "2026-10-07" in text  # weekday without data
    with pytest.raises(ValueError, match="No data"):
        nd.check_coverage(data, "2026-11-01", "2026-11-30")


def test_load_yahoo_serves_cache_without_network(tmp_path, monkeypatch):
    def no_network(*args, **kwargs):
        raise AssertionError("must not download when the cache covers the request")

    monkeypatch.setattr(nd, "_download_yahoo", no_network)
    cached = pd.concat([make_session("2026-10-05"), make_session("2026-10-09")])
    path = tmp_path / "yahoo" / "PETR4.SA_5m.parquet"
    path.parent.mkdir(parents=True)
    cached[nd.OHLCV].to_parquet(path)
    raw = nd.load_yahoo("PETR4", "2026-10-06", "2026-10-09", "5m", cache_dir=tmp_path)
    assert set(raw.index.date) == {date(2026, 10, 9)}
    assert raw.attrs["source"] == "yahoo:PETR4.SA:5m"


def test_load_yahoo_rejects_daily_interval():
    with pytest.raises(ValueError, match="Daily data is never substituted"):
        nd.load_yahoo("PETR4", "2026-10-01", "2026-10-09", interval="1d")
