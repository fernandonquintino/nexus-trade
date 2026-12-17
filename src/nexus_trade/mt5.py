"""MetaTrader 5 as a market-data source (e.g. Clear Corretora) - READ-ONLY prototype.

Status: prototype, NOT yet validated against a live Clear terminal (see README).

How it works: the official ``MetaTrader5`` package (Windows only) talks over local IPC to a
MetaTrader 5 terminal that is installed, running and logged in to the broker on the same
machine. There is no web API: no terminal, no data.

Safety: this module only reads data. It never calls ``order_send`` or any other trading
function. Log in through the terminal itself (Clear: "ClearInvestimentos-CLEAR" for real accounts,
"ClearInvestimentos-DEMO" for demo accounts); this module
never receives or stores credentials.

Timestamps: the MetaQuotes docs describe bar times as UTC, but MT5 servers commonly encode
their own clock (seconds since 1970 of the server's wall-clock time). B3 brokers are expected to
run on Brasilia time, hence the default ``server_tz="America/Sao_Paulo"``. Every load checks
that sessions start near 10:00 and refuses shifted data instead of caching it.
"""

from datetime import UTC, datetime, time, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

from nexus_trade.data import (
    DEFAULT_CACHE_DIR,
    OHLCV,
    _empty_ohlcv,
    _merge_into_cache,
    _to_date,
    _today,
)
from nexus_trade.market import TIMEZONE

MT5_TIMEFRAMES = {
    "1m": "TIMEFRAME_M1", "2m": "TIMEFRAME_M2", "5m": "TIMEFRAME_M5", "15m": "TIMEFRAME_M15",
    "30m": "TIMEFRAME_M30", "60m": "TIMEFRAME_H1", "1h": "TIMEFRAME_H1",
}
_ACCOUNT_TRADE_MODES = {0: "demo", 1: "contest", 2: "real"}
_MARGIN_MODES = {0: "retail netting", 1: "exchange", 2: "retail hedging"}
_HISTORY_PROBE_MAX_BARS = 2_000_000
_SESSION_OPEN_MINUTE = 10 * 60  # B3 cash equities open at 10:00

_SETUP_HELP = (
    "MetaTrader 5 is not available. Requirements: Windows; `pip install MetaTrader5`; the MT5 "
    "terminal installed, running and logged in to your broker (Clear: server "
    "'ClearInvestimentos-CLEAR' for real accounts, 'ClearInvestimentos-DEMO' for demo accounts, "
    "with 'Save password' ticked); the symbol added to Market Watch. Check the terminal's status "
    "bar: 'Invalid account' means the login is failing (wrong password, or a demo login on the "
    "real server)."
)


class MT5Unavailable(RuntimeError):
    """The MetaTrader5 package or a connected terminal is not available."""


def _import_mt5():
    try:
        import MetaTrader5 as mt5
    except ImportError as exc:
        raise MT5Unavailable(f"{_SETUP_HELP} (MetaTrader5 package not installed)") from exc
    return mt5


def _connect(terminal_path: str | None = None):
    mt5 = _import_mt5()
    ok = mt5.initialize(terminal_path) if terminal_path else mt5.initialize()
    if not ok:
        error = mt5.last_error()
        mt5.shutdown()
        raise MT5Unavailable(f"{_SETUP_HELP} (initialize failed: {error})")
    return mt5


def rates_to_frame(rates, server_tz: str = TIMEZONE, volume: str = "real") -> pd.DataFrame:
    """Convert a ``copy_rates_*`` result into the internal raw OHLCV format.

    ``server_tz`` is the clock the bar times are expressed in. ``volume="real"`` uses the
    exchange-traded quantity (shares); ``"tick"`` uses the number of price updates, which is
    NOT a share count.
    """
    if volume not in ("real", "tick"):
        raise ValueError("volume must be 'real' or 'tick'")
    df = pd.DataFrame(rates)
    if df.empty:
        return _empty_ohlcv()
    if volume == "real" and (df["real_volume"] == 0).all():
        raise ValueError(
            "real_volume is zero for every bar: the terminal does not provide exchange volume "
            "for this symbol. Use volume='tick' only knowingly (tick counts, not shares)."
        )
    stamps = pd.to_datetime(df["time"], unit="s").dt.tz_localize(server_tz).dt.tz_convert(TIMEZONE)
    out = pd.DataFrame({
        "open": df["open"], "high": df["high"], "low": df["low"], "close": df["close"],
        "volume": df["real_volume" if volume == "real" else "tick_volume"],
    }).astype(float)
    out.index = pd.DatetimeIndex(stamps, name="timestamp")
    return out[OHLCV].sort_index()


def session_shift_hours(bars: pd.DataFrame) -> int:
    """Whole hours by which sessions appear shifted from the 10:00 B3 open (0 = aligned).

    Uses the most common first-bar time across days, so a few late openings do not matter.
    """
    if bars.empty:
        return 0
    first = bars.groupby(bars.index.date).apply(lambda d: d.index[0].hour * 60 + d.index[0].minute)
    return int(round((first.mode().iloc[0] - _SESSION_OPEN_MINUTE) / 60))


def load_mt5(
    ticker: str,
    start,
    end,
    timeframe: str = "5m",
    cache_dir: str | Path = DEFAULT_CACHE_DIR,
    server_tz: str = TIMEZONE,
    volume: str = "real",
    terminal_path: str | None = None,
) -> pd.DataFrame:
    """Raw bars for sessions in [start, end] from a local MT5 terminal, cached as Parquet.

    Bars fetched from the terminal are merged into ``data/historical/mt5/`` (new bars win on
    overlap). If the terminal is unavailable, the cache is used when it holds data. The
    current (incomplete) session is never cached or returned.
    """
    if timeframe not in MT5_TIMEFRAMES:
        raise ValueError(f"Unsupported timeframe {timeframe!r}; use one of {list(MT5_TIMEFRAMES)}")
    symbol = ticker.strip().upper()
    start, end = _to_date(start), _to_date(end)
    if start > end:
        raise ValueError(f"start {start} is after end {end}")
    suffix = "" if volume == "real" else "_tickvol"
    path = Path(cache_dir) / "mt5" / f"{symbol}_{timeframe}{suffix}.parquet"
    cached = pd.read_parquet(path) if path.exists() else _empty_ohlcv()
    notes = ["MetaTrader 5 data: history depth depends on the broker server and on the "
             "terminal's 'Max bars in chart' setting.",
             "Broker MT5 history can be dividend-adjusted (Clear's is): bars before the latest "
             "ex-date are scaled below the prices actually traded, and the scale changes at each "
             "new ex-date. Intraday % returns are unaffected; lot sizing and fixed BRL costs are."]
    try:
        fresh, fetch_notes = _fetch(symbol, start, end, timeframe, server_tz, volume, terminal_path)
        notes += fetch_notes
        cached = _merge_into_cache(cached, fresh, path)
    except MT5Unavailable as exc:
        if cached.empty:
            raise
        notes.append(f"Terminal unavailable, using the local cache only: {exc}")
    if not cached.empty:
        notes.append(f"Local cache {path.name}: {len(cached):,} bars, "
                     f"{cached.index[0].date()} -> {cached.index[-1].date()}.")
    sessions = np.array(cached.index.date)
    out = cached[(sessions >= start) & (sessions <= end)].copy()
    out.attrs.update(source=f"mt5:{symbol}:{timeframe}", notes=notes)
    return out


def _fetch(symbol, start, end, timeframe, server_tz, volume, terminal_path):
    mt5 = _connect(terminal_path)
    try:
        if not mt5.symbol_select(symbol, True):
            raise ValueError(f"Symbol {symbol!r} is not available in the terminal: "
                             f"{mt5.last_error()}")
        info = mt5.symbol_info(symbol)
        # Pad by a day on each side; the clock convention is verified after conversion.
        date_from = datetime.combine(start - timedelta(days=1), time(0), tzinfo=UTC)
        date_to = datetime.combine(end + timedelta(days=1), time(23, 59), tzinfo=UTC)
        rates = mt5.copy_rates_range(symbol, getattr(mt5, MT5_TIMEFRAMES[timeframe]),
                                     date_from, date_to)
        if rates is None:
            raise RuntimeError(f"copy_rates_range failed: {mt5.last_error()}")
    finally:
        mt5.shutdown()

    bars = rates_to_frame(rates, server_tz, volume)
    bars = bars[np.array(bars.index.date) < _today()]
    shift = session_shift_hours(bars)
    if shift:
        suggestion = {3: "UTC", -3: TIMEZONE}.get(shift, "the server's timezone")
        raise ValueError(
            f"MT5 bars appear shifted by {shift:+d} h relative to the 10:00 B3 open with "
            f"server_tz={server_tz!r}. Not caching. Try server_tz={suggestion!r}."
        )
    notes = [f"Fetched {len(bars):,} bars from the MT5 terminal "
             f"(server_tz={server_tz!r}, volume={volume!r})."]
    if info is not None:
        notes.append(
            f"Symbol {symbol}: {info.description}; lot (volume_min/step) "
            f"{info.volume_min:g}/{info.volume_step:g}; digits {info.digits}; "
            f"currency {info.currency_profit}."
        )
    return bars, notes


def mt5_diagnostics(symbol: str = "PETR4", terminal_path: str | None = None,
                    server_tz: str = TIMEZONE) -> list[str]:
    """Connection, account type, symbol specification and history depth, as readable lines.

    The account login number and balance are intentionally not reported.
    """
    mt5 = _connect(terminal_path)
    try:
        lines = []
        term = mt5.terminal_info()
        lines.append(f"Terminal: {term.name} ({term.company}), build {term.build}, "
                     f"connected={term.connected}, max bars in chart={term.maxbars:,}")
        acc = mt5.account_info()
        if acc is not None:
            lines.append(
                f"Account: server {acc.server}, {_ACCOUNT_TRADE_MODES.get(acc.trade_mode, '?')} "
                f"account, {_MARGIN_MODES.get(acc.margin_mode, '?')} margin mode, "
                f"currency {acc.currency} (login and balance not shown)"
            )
        if not mt5.symbol_select(symbol, True):
            lines.append(f"Symbol {symbol}: NOT available ({mt5.last_error()})")
            return lines
        info = mt5.symbol_info(symbol)
        lines.append(f"Symbol {symbol}: {info.description} | path {info.path} | lot "
                     f"{info.volume_min:g}/{info.volume_step:g} | digits {info.digits} | "
                     f"currency {info.currency_profit}")
        tick = mt5.symbol_info_tick(symbol)
        if tick is not None and tick.time:
            offset = (tick.time - datetime.now(UTC).timestamp()) / 3600
            lines.append(
                f"Last tick clock offset vs real UTC: {offset:+.1f} h (about -3 h means the "
                "server encodes Brasilia time; about 0 h means UTC; only meaningful while "
                "the market is open)"
            )
        count = min(int(term.maxbars), _HISTORY_PROBE_MAX_BARS)
        for label in ("1m", "5m"):
            rates = mt5.copy_rates_from_pos(symbol, getattr(mt5, MT5_TIMEFRAMES[label]), 0, count)
            if rates is None or len(rates) == 0:
                lines.append(f"History {label}: no bars ({mt5.last_error()})")
                continue
            bars = rates_to_frame(rates, server_tz, volume="tick")
            lines.append(f"History {label}: {len(bars):,} bars, {bars.index[0]} -> "
                         f"{bars.index[-1]} (the terminal may still be downloading history)")
        return lines
    finally:
        mt5.shutdown()
