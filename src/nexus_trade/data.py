"""Historical intraday market data: download, local cache, file import and validation.

Internal format (returned by :func:`prepare_data`):

* index ``timestamp``: tz-aware ``DatetimeIndex`` in America/Sao_Paulo, bar *start* time
* columns ``open``, ``high``, ``low``, ``close``, ``volume`` (float) and ``session`` (date)

Principles: never fill missing prices, never fabricate bars, never substitute daily data
for intraday data, and report every row that is removed.
"""

import warnings
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta
from pathlib import Path

import pandas as pd

from nexus_trade.market import TIMEZONE, b3_session_hours

OHLCV = ["open", "high", "low", "close", "volume"]
PRICES = ["open", "high", "low", "close"]
PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_CACHE_DIR = PROJECT_ROOT / "data" / "historical"

# Yahoo Finance intraday availability, verified 2026-12-09 against the live API (PETR4.SA):
# * a ``period="60d"`` request returns the last 60 *sessions* (about 3 months) for 2m-90m
#   bars, whereas explicit start/end ranges are rejected beyond 60 *calendar* days;
# * 60m/1h: ``period="730d"`` returns ~730 sessions (back to January 2024 in December 2026);
# * 1m: at most 7 days per request, within the last 30 calendar days.
# Downloads therefore always fetch the provider's full window and let the cache accumulate.
YAHOO_MAX_PERIOD = {
    "2m": "60d", "5m": "60d", "15m": "60d", "30m": "60d", "90m": "60d",
    "60m": "730d", "1h": "730d",
}
YAHOO_1M_LOOKBACK_DAYS, YAHOO_1M_CHUNK_DAYS = 30, 7
YAHOO_INTERVALS = ["1m", *YAHOO_MAX_PERIOD]

Schedule = Callable[[date], tuple[time, time]]


# --------------------------------------------------------------------------- helpers


def parse_timeframe(timeframe: str) -> pd.Timedelta:
    """'5m' -> 5 minutes, '1h' -> 1 hour (Yahoo-style interval strings)."""
    tf = timeframe.strip().lower()
    if tf.endswith("m") and tf[:-1].isdigit():
        return pd.Timedelta(minutes=int(tf[:-1]))
    if tf.endswith("h") and tf[:-1].isdigit():
        return pd.Timedelta(hours=int(tf[:-1]))
    raise ValueError(f"Unsupported intraday timeframe {timeframe!r}; use e.g. '5m', '15m', '1h'.")


def yahoo_symbol(ticker: str) -> str:
    """B3 tickers need the '.SA' suffix on Yahoo: 'PETR4' -> 'PETR4.SA'."""
    t = ticker.strip().upper()
    return t if "." in t or t.startswith("^") else f"{t}.SA"


def _to_date(value) -> date:
    return pd.Timestamp(value).date()


def _session_dates(index: pd.DatetimeIndex) -> pd.Series:
    return pd.Series(index.date, index=index)


def _today() -> date:
    return pd.Timestamp.now(tz=TIMEZONE).date()


def _last_weekday_on_or_before(day: date) -> date:
    while day.weekday() >= 5:
        day -= timedelta(days=1)
    return day


def infer_timeframe(data: pd.DataFrame) -> pd.Timedelta:
    """Most common spacing between consecutive bars of the same session."""
    sessions = _session_dates(data.index)
    diffs = data.index.to_series().diff()
    same_session = sessions.eq(sessions.shift())
    within = diffs[same_session.to_numpy()]
    if within.empty:
        raise ValueError("Cannot infer the timeframe: need at least two bars in one session.")
    return within.mode().iloc[0]


# --------------------------------------------------------------------------- Yahoo


def load_yahoo(
    ticker: str,
    start,
    end,
    interval: str = "5m",
    cache_dir: str | Path = DEFAULT_CACHE_DIR,
    refresh: bool = False,
) -> pd.DataFrame:
    """Raw Yahoo bars for sessions in [start, end], served from a local Parquet cache.

    When the cache lacks recent sessions, Yahoo's full intraday window is downloaded and
    merged into the cache (newly downloaded bars win on overlap), so history accumulates
    beyond Yahoo's short window. Bars from the current (possibly incomplete) session are
    never cached or returned.
    """
    if interval not in YAHOO_INTERVALS:
        raise ValueError(
            f"Interval {interval!r} is not a supported intraday interval ({YAHOO_INTERVALS}). "
            "Daily data is never substituted for intraday data."
        )
    symbol = yahoo_symbol(ticker)
    start, end = _to_date(start), _to_date(end)
    if start > end:
        raise ValueError(f"start {start} is after end {end}")

    today = _today()
    path = Path(cache_dir) / "yahoo" / f"{symbol}_{interval}.parquet"
    cached = pd.read_parquet(path) if path.exists() else _empty_ohlcv()
    window = ("the last 30 calendar days" if interval == "1m"
              else f"roughly the last {YAHOO_MAX_PERIOD[interval][:-1]} sessions")
    notes = [
        f"Yahoo serves {interval} bars only for {window}; older sessions can only come "
        "from the local cache.",
        "Yahoo intraday prices are not dividend-adjusted ('Adj Close' equals 'Close'); "
        "split handling by Yahoo is not guaranteed - check corporate actions in the period.",
    ]

    if refresh or _needs_download(cached, end, today):
        fresh = _download_yahoo(symbol, interval, today)
        if fresh.empty:
            notes.append(f"Yahoo returned no {interval} data for {symbol}.")
        else:
            notes.append(
                f"Downloaded {len(fresh):,} bars from Yahoo ({fresh.index[0].date()} -> "
                f"{fresh.index[-1].date()})."
            )
        cached = _merge_into_cache(cached, fresh, path)
    else:
        notes.append("Served from the local cache; no download needed.")
    if not cached.empty:
        notes.append(
            f"Local cache {path.name}: {len(cached):,} bars, {cached.index[0].date()} -> "
            f"{cached.index[-1].date()}."
        )

    sessions = _session_dates(cached.index)
    out = cached[(sessions >= start).to_numpy() & (sessions <= end).to_numpy()].copy()
    out.attrs.update(source=f"yahoo:{symbol}:{interval}", notes=notes)
    return out


def _empty_ohlcv() -> pd.DataFrame:
    index = pd.DatetimeIndex([], tz=TIMEZONE, name="timestamp")
    return pd.DataFrame({c: pd.Series(dtype=float) for c in OHLCV}, index=index)


def _needs_download(cached: pd.DataFrame, end: date, today: date) -> bool:
    """Download only when the cache may be missing recent completed sessions.

    Older data never needs re-downloading: every download fetches Yahoo's full window,
    and that window only moves forward in time.
    """
    if cached.empty:
        return True
    last_cached = cached.index[-1].date()
    wanted_last = _last_weekday_on_or_before(min(end, today - timedelta(days=1)))
    return last_cached < wanted_last


def _download_yahoo(symbol: str, interval: str, today: date) -> pd.DataFrame:
    import yfinance as yf  # imported lazily: only needed when downloading

    options = {"interval": interval, "auto_adjust": False, "actions": False,
               "prepost": False, "repair": False}
    ticker = yf.Ticker(symbol)
    frames = []
    if interval == "1m":
        current = today - timedelta(days=YAHOO_1M_LOOKBACK_DAYS - 1)
        while current < today:
            chunk_end = min(current + timedelta(days=YAHOO_1M_CHUNK_DAYS), today)
            frames.append(ticker.history(start=current.isoformat(), end=chunk_end.isoformat(),
                                         **options))  # yfinance 'end' is exclusive
            current = chunk_end
    else:
        frames.append(ticker.history(period=YAHOO_MAX_PERIOD[interval], **options))
    frames = [f for f in frames if not f.empty]
    if not frames:
        return _empty_ohlcv()
    raw = pd.concat(frames)
    raw = raw.rename(columns=str.lower)[OHLCV].astype(float)
    raw.index = pd.DatetimeIndex(raw.index).tz_convert(TIMEZONE)
    raw.index.name = "timestamp"
    raw = raw[~raw.index.duplicated(keep="last")].sort_index()
    return raw[_session_dates(raw.index).lt(today).to_numpy()]


def _merge_into_cache(cached: pd.DataFrame, fresh: pd.DataFrame, path: Path) -> pd.DataFrame:
    if fresh.empty:
        return cached
    if not cached.empty:
        overlap = cached.index.intersection(fresh.index)
        if len(overlap) > 0:
            revision = (cached.loc[overlap, "close"] / fresh.loc[overlap, "close"] - 1).abs()
            if revision.median() > 0.001:
                warnings.warn(
                    f"The source revised previously cached prices (median change "
                    f"{revision.median():.2%}) - possibly a dividend/split adjustment. "
                    f"The cache now mixes price bases; delete {path} to rebuild it.",
                    stacklevel=3,
                )
        cached = cached[~cached.index.isin(fresh.index)]
    merged = pd.concat([cached, fresh]).sort_index()
    path.parent.mkdir(parents=True, exist_ok=True)
    merged.to_parquet(path)
    return merged


# --------------------------------------------------------------------------- local files


def load_file(
    path: str | Path,
    column_map: dict[str, str] | None = None,
    tz: str = TIMEZONE,
) -> pd.DataFrame:
    """Raw bars from a local CSV or Parquet file.

    The file needs a timestamp column (or a datetime index in Parquet) plus open, high,
    low, close and volume. Use ``column_map`` to rename columns, e.g.
    ``{"Date": "timestamp", "Vol": "volume"}``. Naive timestamps are interpreted in
    ``tz``; timezone-aware ones are converted to America/Sao_Paulo. Timestamps must be
    bar *start* times.
    """
    path = Path(path)
    suffix = path.suffix.lower()
    if suffix == ".csv":
        df = pd.read_csv(path)
    elif suffix in (".parquet", ".pq"):
        df = pd.read_parquet(path)
    else:
        raise ValueError(f"Unsupported file type {suffix!r}; use .csv or .parquet")

    if isinstance(df.index, pd.DatetimeIndex):
        df = df.reset_index(names="timestamp")
    if column_map:
        df = df.rename(columns=column_map)
    df.columns = [str(c).strip().lower() for c in df.columns]
    missing = {"timestamp", *OHLCV} - set(df.columns)
    if missing:
        raise ValueError(f"{path.name} is missing columns {sorted(missing)}; use column_map.")

    ts = pd.DatetimeIndex(pd.to_datetime(df["timestamp"]))
    ts = ts.tz_localize(tz) if ts.tz is None else ts
    out = df[OHLCV].astype(float)
    out.index = ts.tz_convert(TIMEZONE).rename("timestamp")
    out.attrs.update(source=f"file:{path.name}", notes=[f"Loaded {len(out)} rows from {path}."])
    return out


# --------------------------------------------------------------------------- validation


@dataclass
class DataReport:
    """What :func:`prepare_data` found and removed. Nothing is ever filled in."""

    source: str
    rows_received: int
    rows_clean: int
    timeframe: pd.Timedelta | None
    removed: dict[str, int]
    examples: dict[str, list[str]]
    sessions: pd.DataFrame
    notes: list[str] = field(default_factory=list)

    _LABELS = {
        "exact_duplicates": "exact duplicate timestamps",
        "missing_values": "missing OHLCV values",
        "invalid_values": "non-positive prices / negative volume",
        "ohlc_inconsistent": "inconsistent OHLC (high/low outside open/close)",
        "zero_volume": "zero volume (no trades: prices not executable)",
        "outside_session": "outside official session hours",
    }

    def summary(self) -> str:
        s = self.sessions
        lines = [
            f"Source: {self.source}",
            f"Rows received: {self.rows_received:,} | clean rows: {self.rows_clean:,} | "
            f"timeframe: {self.timeframe}",
        ]
        if not s.empty:
            lines.append(f"Sessions: {len(s)} ({s.index[0]} -> {s.index[-1]})")
        lines.append("Rows removed:")
        for key, label in self._LABELS.items():
            count = self.removed.get(key, 0)
            example = f"  e.g. {', '.join(self.examples[key][:3])}" if count else ""
            lines.append(f"  - {label}: {count}{example}")
        if not s.empty:
            gaps = s[s["missing_bars"] > 0]
            lines.append(
                f"Missing bars vs official schedule: {int(s['missing_bars'].clip(lower=0).sum())} "
                f"in {len(gaps)} of {len(s)} sessions (never filled)."
            )
            late = s[s["starts_late"]]
            if len(late):
                lines.append(f"Sessions whose data starts after the official open: {len(late)}.")
            early = s[s["ends_early"]]
            if len(early):
                lines.append(
                    f"Sessions whose data ends before the official close: {len(early)} of {len(s)}"
                )
                for close_t, grp in early.groupby("official_close"):
                    typical_end = grp["last_bar_end"].mode().iloc[0]
                    lines.append(
                        f"  - official close {close_t:%H:%M}: {len(grp)} sessions "
                        f"({grp.index[0]} -> {grp.index[-1]}), data typically ends "
                        f"{typical_end:%H:%M}"
                    )
        lines += [f"Note: {n}" for n in self.notes]
        return "\n".join(lines)


def prepare_data(raw: pd.DataFrame, schedule: Schedule = b3_session_hours):
    """Validate and clean raw bars. Returns ``(data, DataReport)``.

    Steps: timezone normalization, chronological sort, duplicate handling (exact
    duplicates dropped, conflicting duplicates raise), removal of rows with missing or
    invalid values, inconsistent OHLC, zero volume or timestamps outside the official
    session, then session identification and a per-session completeness table.
    """
    if not isinstance(raw.index, pd.DatetimeIndex):
        raise TypeError("raw data must have a DatetimeIndex of bar start times")
    if raw.index.tz is None:
        raise ValueError("timestamps must be timezone-aware (load_file localizes naive ones)")
    missing_cols = set(OHLCV) - set(raw.columns)
    if missing_cols:
        raise ValueError(f"raw data is missing columns {sorted(missing_cols)}")

    notes = list(raw.attrs.get("notes", []))
    df = raw[OHLCV].astype(float)
    df.index = raw.index.tz_convert(TIMEZONE).rename("timestamp")
    rows_received = len(df)
    removed: dict[str, int] = {}
    examples: dict[str, list[str]] = {}

    def drop(mask, key: str) -> None:
        nonlocal df
        mask = pd.Series(mask, index=df.index).fillna(False).astype(bool).to_numpy()
        removed[key] = int(mask.sum())
        if removed[key]:
            examples[key] = [str(t) for t in df.index[mask][:5]]
        df = df[~mask]

    if not df.index.is_monotonic_increasing:
        df = df.sort_index(kind="stable")
        notes.append("Input was not in chronological order; rows were sorted.")

    dup_all = df.index.duplicated(keep=False)
    if dup_all.any():
        groups = df[dup_all].groupby(level=0)
        conflicting = groups.apply(lambda g: bool((g.nunique(dropna=False) > 1).any()))
        if conflicting.any():
            bad = [str(t) for t in conflicting[conflicting].index[:5]]
            raise ValueError(
                f"{int(conflicting.sum())} timestamps have conflicting duplicate bars "
                f"(e.g. {bad}); resolve them in the source data."
            )
    drop(df.index.duplicated(keep="first"), "exact_duplicates")
    drop(df.isna().any(axis=1), "missing_values")
    drop((df[PRICES] <= 0).any(axis=1) | (df["volume"] < 0), "invalid_values")
    body_high = df[["open", "close"]].max(axis=1)
    body_low = df[["open", "close"]].min(axis=1)
    inconsistent = (df["high"] < body_high) | (df["low"] > body_low) | (df["high"] < df["low"])
    drop(inconsistent, "ohlc_inconsistent")
    drop(df["volume"] == 0, "zero_volume")

    session_dates = df.index.date
    hours = {d: schedule(d) for d in set(session_dates)}
    minute = df.index.hour * 60 + df.index.minute
    open_min = pd.Index([_minutes(hours[d][0]) for d in session_dates])
    close_min = pd.Index([_minutes(hours[d][1]) for d in session_dates])
    drop((minute < open_min) | (minute >= close_min), "outside_session")

    df["session"] = df.index.date
    add_session_bounds(df, schedule)
    timeframe = infer_timeframe(df) if len(df) > 1 else None
    sessions = _session_table(df, schedule, timeframe)
    report = DataReport(
        source=raw.attrs.get("source", "unknown"),
        rows_received=rows_received,
        rows_clean=len(df),
        timeframe=timeframe,
        removed=removed,
        examples=examples,
        sessions=sessions,
        notes=notes,
    )
    return df, report


def add_session_bounds(df: pd.DataFrame, schedule: Schedule = b3_session_hours) -> pd.DataFrame:
    """Add ``session_open`` / ``session_close``: the official start and end of each bar's session
    (tz-aware timestamps from ``schedule``). Strategies anchored to the open or the close
    (opening range, opening gap) use them instead of the first or last bar present, which can
    be missing. Modifies ``df`` in place and returns it."""
    days = sorted(set(df["session"]))
    bounds = {d: schedule(d) for d in days}
    opens = {d: pd.Timestamp(datetime.combine(d, bounds[d][0])).tz_localize(TIMEZONE)
             for d in days}
    closes = {d: pd.Timestamp(datetime.combine(d, bounds[d][1])).tz_localize(TIMEZONE)
              for d in days}
    df["session_open"] = df["session"].map(opens)
    df["session_close"] = df["session"].map(closes)
    return df


def _minutes(t: time) -> int:
    return t.hour * 60 + t.minute


def _session_table(df: pd.DataFrame, schedule: Schedule, timeframe) -> pd.DataFrame:
    columns = ["n_bars", "expected_bars", "missing_bars", "first_bar", "last_bar",
               "last_bar_end", "official_open", "official_close", "starts_late", "ends_early"]
    if df.empty or timeframe is None:
        return pd.DataFrame(columns=columns)
    ts = df.index.to_series()
    grouped = ts.groupby(df["session"].to_numpy())
    rows = {}
    for day, stamps in grouped:
        open_t, close_t = schedule(day)
        open_ts = pd.Timestamp(datetime.combine(day, open_t)).tz_localize(TIMEZONE)
        close_ts = pd.Timestamp(datetime.combine(day, close_t)).tz_localize(TIMEZONE)
        expected = int((close_ts - open_ts) / timeframe)
        last_end = stamps.iloc[-1] + timeframe
        rows[day] = {
            "n_bars": len(stamps),
            "expected_bars": expected,
            "missing_bars": expected - len(stamps),
            "first_bar": stamps.iloc[0].time(),
            "last_bar": stamps.iloc[-1].time(),
            "last_bar_end": last_end.time(),
            "official_open": open_t,
            "official_close": close_t,
            "starts_late": stamps.iloc[0] > open_ts,
            "ends_early": last_end < close_ts,
        }
    table = pd.DataFrame.from_dict(rows, orient="index", columns=columns)
    table.index.name = "session"
    return table


def check_coverage(data: pd.DataFrame, start, end) -> list[str]:
    """Compare the requested period with the sessions actually present in ``data``.

    Returns human-readable lines. Raises ``ValueError`` if no session falls in the period.
    """
    start, end = _to_date(start), _to_date(end)
    sessions = pd.Index(sorted(set(data["session"])))
    in_range = sessions[(sessions >= start) & (sessions <= end)]
    if len(in_range) == 0:
        raise ValueError(
            f"No data between {start} and {end}. Available sessions: "
            f"{sessions[0] if len(sessions) else '-'} -> {sessions[-1] if len(sessions) else '-'}."
        )
    lines = [
        f"Requested period: {start} -> {end}",
        f"Sessions with data in the period: {len(in_range)} ({in_range[0]} -> {in_range[-1]})",
    ]
    warmup = sessions[sessions < start]
    lines.append(f"Warm-up sessions before the start (indicators only, no trading): {len(warmup)}")
    first_expected = _first_weekday_on_or_after(start)
    if in_range[0] > first_expected:
        lines.append(
            f"WARNING: no data for the start of the period ({first_expected} -> "
            f"{in_range[0] - timedelta(days=1)}); the effective start is {in_range[0]}."
        )
    last_expected = _last_weekday_on_or_before(end)
    if in_range[-1] < last_expected:
        lines.append(
            f"WARNING: no data for the end of the period ({in_range[-1] + timedelta(days=1)} -> "
            f"{last_expected}); the effective end is {in_range[-1]}."
        )
    weekdays = pd.bdate_range(in_range[0], in_range[-1]).date
    missing = [d for d in weekdays if d not in set(in_range)]
    if missing:
        lines.append(
            f"Weekdays without data inside the period: {len(missing)} "
            f"({', '.join(str(d) for d in missing)}) - B3 holidays or provider gaps; "
            "check them against the B3 calendar."
        )
    return lines


def _first_weekday_on_or_after(day: date) -> date:
    while day.weekday() >= 5:
        day += timedelta(days=1)
    return day


def compare_sources(a: pd.DataFrame, b: pd.DataFrame, labels=("a", "b")) -> pd.DataFrame:
    """Per-session comparison of two clean datasets (e.g. Yahoo vs MetaTrader 5).

    For each session present in both: bar counts, last bar of each source, bars with the same
    timestamp in both, median/max absolute close difference (%) on those shared bars, and the
    volume ratio b/a on shared bars. Large or systematic differences point to timestamp
    misalignment, adjusted prices or different volume definitions.
    """
    la, lb = labels
    common = sorted(set(a["session"]) & set(b["session"]))
    rows = {}
    for day in common:
        da, db = a[a["session"] == day], b[b["session"] == day]
        shared = da.index.intersection(db.index)
        diff = (db.loc[shared, "close"] / da.loc[shared, "close"] - 1).abs() * 100
        volume_a = da.loc[shared, "volume"].sum()
        rows[day] = {
            f"bars_{la}": len(da),
            f"bars_{lb}": len(db),
            "shared_bars": len(shared),
            f"last_bar_{la}": da.index[-1].time(),
            f"last_bar_{lb}": db.index[-1].time(),
            "close_diff_median_pct": diff.median() if len(shared) else float("nan"),
            "close_diff_max_pct": diff.max() if len(shared) else float("nan"),
            f"volume_ratio_{lb}_{la}": (db.loc[shared, "volume"].sum() / volume_a
                                        if volume_a else float("nan")),
        }
    table = pd.DataFrame.from_dict(rows, orient="index")
    table.index.name = "session"
    return table


def resample_ohlcv(data: pd.DataFrame, timeframe: str | pd.Timedelta) -> pd.DataFrame:
    """Aggregate clean bars to a coarser timeframe within each session.

    Bins are left-labelled bar start times aligned to midnight. Bins with no source bar
    are dropped, never filled; a bin built from fewer bars than usual is kept as is.
    """
    target = parse_timeframe(timeframe) if isinstance(timeframe, str) else pd.Timedelta(timeframe)
    current = infer_timeframe(data)
    if target < current or target % current != pd.Timedelta(0):
        raise ValueError(f"Cannot resample {current} bars to {target}: must be a multiple.")
    if target == current:
        return data.copy()
    agg = {"open": "first", "high": "max", "low": "min", "close": "last", "volume": "sum"}
    parts = []
    for _, day in data.groupby("session", sort=True):
        bars = day[OHLCV].resample(target, label="left", closed="left").agg(agg)
        parts.append(bars.dropna(subset=["open"]))
    out = pd.concat(parts)
    out["session"] = out.index.date
    for column in ("session_open", "session_close"):
        if column in data.columns:
            out[column] = out["session"].map(data.groupby("session")[column].first())
    out.index.name = "timestamp"
    return out
