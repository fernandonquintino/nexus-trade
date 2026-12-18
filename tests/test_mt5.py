"""MetaTrader 5 loader tests with a FAKE terminal module and SYNTHETIC bars (no MT5 needed)."""

from datetime import date
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

from conftest import make_session
from nexus_trade import data as nd
from nexus_trade import mt5 as m

RATES_DTYPE = [("time", "<i8"), ("open", "<f8"), ("high", "<f8"), ("low", "<f8"),
               ("close", "<f8"), ("tick_volume", "<u8"), ("spread", "<i4"), ("real_volume", "<u8")]


def to_rates(bars: pd.DataFrame, clock: str = "server_brt", real_volume: bool = True):
    """Encode synthetic bars like a terminal would.

    clock="server_brt": seconds since 1970 of the Brasilia wall-clock time (server clock).
    clock="utc": true Unix UTC seconds.
    """
    if clock == "server_brt":
        seconds = (bars.index.tz_localize(None) - pd.Timestamp("1970-01-01")) // pd.Timedelta("1s")
    else:
        epoch = pd.Timestamp("1970-01-01", tz="UTC")
        seconds = (bars.index.tz_convert("UTC") - epoch) // pd.Timedelta("1s")
    out = np.zeros(len(bars), dtype=RATES_DTYPE)
    out["time"] = seconds
    for col in ("open", "high", "low", "close"):
        out[col] = bars[col].to_numpy()
    out["tick_volume"] = 7
    out["real_volume"] = bars["volume"].to_numpy() if real_volume else 0
    return out


class FakeMT5:
    TIMEFRAME_M1, TIMEFRAME_M2, TIMEFRAME_M5 = 1, 2, 5
    TIMEFRAME_M15, TIMEFRAME_M30, TIMEFRAME_H1 = 15, 30, 16385

    def __init__(self, rates=None, connected=True):
        self.rates = rates
        self.connected = connected
        self.requests = []

    def initialize(self, *args, **kwargs):
        return self.connected

    def shutdown(self):
        pass

    def last_error(self):
        return (-10003, "IPC initialize failed, MetaTrader 5 x64 not found")

    def symbol_select(self, symbol, enable):
        return symbol == "PETR4"

    def symbol_info(self, symbol):
        return SimpleNamespace(description="PETROBRAS PN", path="BOVESPA\\A VISTA\\PETR4",
                               volume_min=100.0, volume_step=100.0, digits=2,
                               currency_profit="BRL")

    def symbol_info_tick(self, symbol):
        return None

    def terminal_info(self):
        return SimpleNamespace(name="Clear MetaTrader 5", company="CLEAR CTVM", build=5000,
                               connected=True, maxbars=100_000)

    def account_info(self):
        return SimpleNamespace(server="ClearInvestimentos-CLEAR", trade_mode=0, margin_mode=1,
                               currency="BRL", login=123456, balance=99_999.0)

    def copy_rates_range(self, symbol, timeframe, date_from, date_to):
        self.requests.append((symbol, timeframe, date_from, date_to))
        return self.rates

    def copy_rates_from_pos(self, symbol, timeframe, start_pos, count):
        return self.rates

    def order_send(self, *args, **kwargs):  # the loader must never trade
        raise AssertionError("order_send must never be called")


@pytest.fixture
def two_sessions():
    return pd.concat([make_session("2026-10-05"), make_session("2026-10-06")])


@pytest.fixture
def fake(monkeypatch, two_sessions):
    terminal = FakeMT5(rates=to_rates(two_sessions))
    monkeypatch.setattr(m, "_import_mt5", lambda: terminal)
    monkeypatch.setattr(m, "_today", lambda: date(2026, 12, 9))
    return terminal


def test_rates_to_frame_reads_server_clock_and_true_utc(two_sessions):
    brt = m.rates_to_frame(to_rates(two_sessions, "server_brt"))
    utc = m.rates_to_frame(to_rates(two_sessions, "utc"), server_tz="UTC")
    for frame in (brt, utc):
        assert frame.index[0] == pd.Timestamp("2026-10-05 10:00", tz=nd.TIMEZONE)
        assert frame["volume"].iloc[0] == 1000.0  # real_volume (shares)
    pd.testing.assert_frame_equal(brt, utc)


def test_zero_real_volume_is_rejected_unless_tick_volume_is_chosen(two_sessions):
    rates = to_rates(two_sessions, real_volume=False)
    with pytest.raises(ValueError, match="real_volume is zero"):
        m.rates_to_frame(rates)
    assert (m.rates_to_frame(rates, volume="tick")["volume"] == 7).all()


def test_load_mt5_fetches_caches_and_filters(fake, tmp_path):
    raw = m.load_mt5("PETR4", "2026-10-06", "2026-10-06", "5m", cache_dir=tmp_path)
    assert set(raw.index.date) == {date(2026, 10, 6)}
    assert raw.attrs["source"] == "mt5:PETR4:5m"
    assert (tmp_path / "mt5" / "PETR4_5m.parquet").exists()
    assert any("lot (volume_min/step) 100/100" in n for n in raw.attrs["notes"])
    data, report = nd.prepare_data(raw)  # plugs into the normal validation pipeline
    assert len(data) == 84 and report.removed["outside_session"] == 0
    _, timeframe, date_from, _ = fake.requests[0]
    assert timeframe == FakeMT5.TIMEFRAME_M5 and str(date_from.tzinfo) == "UTC"


def test_load_mt5_uses_cache_when_terminal_unavailable(fake, tmp_path):
    m.load_mt5("PETR4", "2026-10-05", "2026-10-06", "5m", cache_dir=tmp_path)
    fake.connected = False
    raw = m.load_mt5("PETR4", "2026-10-05", "2026-10-06", "5m", cache_dir=tmp_path)
    assert len(raw) == 168
    assert any("Terminal unavailable" in n for n in raw.attrs["notes"])


def test_load_mt5_without_terminal_or_cache_explains_setup(fake, tmp_path):
    fake.connected = False
    with pytest.raises(m.MT5Unavailable, match="ClearInvestimentos-CLEAR"):
        m.load_mt5("PETR4", "2026-10-05", "2026-10-06", "5m", cache_dir=tmp_path)


def test_shifted_timestamps_are_refused_not_cached(fake, tmp_path, two_sessions):
    fake.rates = to_rates(two_sessions, clock="utc")  # true UTC read as Brasilia clock: +3 h
    with pytest.raises(ValueError, match=r"shifted by \+3 h.*server_tz='UTC'"):
        m.load_mt5("PETR4", "2026-10-05", "2026-10-06", "5m", cache_dir=tmp_path)
    assert not (tmp_path / "mt5" / "PETR4_5m.parquet").exists()


def test_current_session_is_never_returned(fake, tmp_path, monkeypatch):
    monkeypatch.setattr(m, "_today", lambda: date(2026, 10, 6))
    raw = m.load_mt5("PETR4", "2026-10-05", "2026-10-06", "5m", cache_dir=tmp_path)
    assert set(raw.index.date) == {date(2026, 10, 5)}


def test_unknown_symbol(fake, tmp_path):
    with pytest.raises(ValueError, match="not available in the terminal"):
        m.load_mt5("XXXX3", "2026-10-05", "2026-10-06", "5m", cache_dir=tmp_path)


def test_diagnostics_report_account_type_but_not_login_or_balance(fake):
    text = "\n".join(m.mt5_diagnostics("PETR4"))
    assert "server ClearInvestimentos-CLEAR" in text
    assert "demo account" in text and "exchange margin" in text
    assert "lot 100/100" in text and "History 5m: 168 bars" in text
    assert "123456" not in text and "99999" not in text and "99,999" not in text


def test_compare_sources_reports_alignment_and_differences():
    a = make_session("2026-10-05", price=10.0)
    b = make_session("2026-10-05", price=10.1).iloc[:-12]  # 1% higher, 12 bars fewer
    b = b.assign(volume=b["volume"] * 2)
    table = nd.compare_sources(a, b, labels=("yahoo", "mt5"))
    row = table.loc[date(2026, 10, 5)]
    assert (row["bars_yahoo"], row["bars_mt5"], row["shared_bars"]) == (84, 72, 72)
    assert row["close_diff_median_pct"] == pytest.approx(1.0)
    assert row["volume_ratio_mt5_yahoo"] == pytest.approx(2.0)


def test_offline_mode_never_initializes_the_terminal(monkeypatch):
    from nexus_trade import mt5 as nm

    def boom():
        raise AssertionError("the terminal must not be contacted in offline mode")

    monkeypatch.setenv(nm.OFFLINE_ENV, "1")
    monkeypatch.setattr(nm, "_import_mt5", boom)
    with pytest.raises(nm.MT5Unavailable, match="offline mode"):
        nm._connect()
