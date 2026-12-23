"""Brent crude prices aligned to B3 bars, for strategies that compare oil with the index.

Clear's MT5 terminal has no oil instrument (checked 2026-12-19), so Brent comes from outside:

* ``load_histdata``: HistData.com 1-minute BCO/USD (a Brent CFD, 2010 onwards, free monthly or
  yearly zip files downloaded from the site). The site documents its clock as fixed EST, but the
  files follow London time minus 5 hours, daylight saving included. Checked on 2026-12-19: 1h and
  5m returns match Yahoo's BZ=F only this way (also in the weeks when London and New York
  disagree), and in 2021-2024 the Wednesday 10:30 New York oil-inventory spike agrees.
* ``load_yahoo_brent``: Yahoo ``BZ=F`` (ICE-linked Brent future): 60 days of 5m bars, about two
  years of 1h bars. Useful as a cross-check.

Both are continuous series without roll metadata, and they change contract on different days
(mostly around month-end): Aug 2024 to Nov 2026, the 24h change at 10:00 differed by more than
1.5 points on 6% of days, so some large "moves" are contract changes, not oil.

Both return closes indexed by the time each price became KNOWN (the bar's end), in Sao Paulo
time, so an as-of join can never use a price from the future. Never commit the data.
"""

import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

from nexus_trade.data import DEFAULT_CACHE_DIR, infer_timeframe
from nexus_trade.market import TIMEZONE

HISTDATA_LAG = pd.Timedelta(hours=5)  # file clock = London time minus 5 hours
BRENT_CACHE = DEFAULT_CACHE_DIR / "brent" / "BCOUSD_1m.parquet"
OIL_COLUMN = "oil_change"


def _known_at(close: pd.Series, bar: pd.Timedelta) -> pd.Series:
    close = close[~close.index.duplicated(keep="last")].sort_index().astype(float)
    close.index = (close.index + bar).tz_convert(TIMEZONE)
    close.index.name = "known_at"
    return close.rename("brent")


def load_histdata(folder: str | Path) -> pd.Series:
    """Every HistData ASCII 1-minute zip of ``folder`` as one series of closes."""
    parts = []
    for path in sorted(Path(folder).glob("*.zip")):
        with zipfile.ZipFile(path) as archive:
            for name in archive.namelist():
                if name.lower().endswith(".csv"):
                    with archive.open(name) as fh:
                        parts.append(pd.read_csv(fh, sep=";", header=None, usecols=[0, 4],
                                                 names=["t", "o", "h", "l", "c", "v"]))
    if not parts:
        raise FileNotFoundError(f"no HistData 1-minute zip files in {folder}")
    rows = pd.concat(parts)
    london = pd.DatetimeIndex(pd.to_datetime(rows["t"], format="%Y%m%d %H%M%S") + HISTDATA_LAG)
    # the clock-change hours fall on Sunday nights, when Brent is closed: drop them if present
    stamps = london.tz_localize("Europe/London", ambiguous="NaT", nonexistent="NaT")
    close = pd.Series(rows["c"].to_numpy(), index=stamps)
    return _known_at(close[close.index.notna()], pd.Timedelta(minutes=1))


def save_brent(brent: pd.Series, path: str | Path = BRENT_CACHE) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    brent.to_frame().to_parquet(path)
    return path


def load_brent(path: str | Path = BRENT_CACHE) -> pd.Series:
    """The cached Brent closes written by ``save_brent``."""
    return pd.read_parquet(path)["brent"]


def load_yahoo_brent(interval: str = "5m", period: str = "60d") -> pd.Series:
    import yfinance as yf

    bars = yf.Ticker("BZ=F").history(period=period, interval=interval)
    if bars.empty:
        raise RuntimeError("Yahoo returned no BZ=F bars")
    return _known_at(bars["Close"], pd.Timedelta(interval.replace("m", "min")))


def _as_of(brent: pd.Series, when: pd.DatetimeIndex, max_age: pd.Timedelta) -> np.ndarray:
    """Last price known at each ``when``; NaN when there is none or it is older than max_age."""
    when = when.tz_convert("UTC").as_unit("ns")
    known = brent.index.tz_convert("UTC").as_unit("ns")
    at = known.searchsorted(when, side="right") - 1
    ok = at >= 0
    ok[ok] = (when[ok] - known[at[ok]]) <= max_age
    out = np.full(len(when), np.nan)
    out[ok] = brent.to_numpy(dtype=float)[at[ok]]
    return out


def add_oil_change(data: pd.DataFrame, brent: pd.Series, lookback: str = "24h",
                   max_age: str = "10min", reference_max_age: str = "4D") -> pd.DataFrame:
    """Add ``oil_change``: Brent's return over ``lookback``, as known at each bar's close.

    The reference is the last price at or before ``lookback`` earlier, so on a Monday it is the
    last price of the week before. NaN (no trade) when the current price is older than
    ``max_age`` or the reference older than ``reference_max_age``.
    """
    if not brent.index.is_monotonic_increasing:
        raise ValueError("brent must be sorted by time")
    closes_at = data.index + infer_timeframe(data)
    now = _as_of(brent, closes_at, pd.Timedelta(max_age))
    before = _as_of(brent, closes_at - pd.Timedelta(lookback), pd.Timedelta(reference_max_age))
    return data.assign(**{OIL_COLUMN: now / before - 1.0})
