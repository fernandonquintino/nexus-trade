"""Robustness analysis on stored per-session and per-trade results (``research.run_store``).

Units: a strategy's daily result is its net P&L in R$ per session for one contract (zero on
sessions without trades). Returns are that P&L over the R$ 10,000 reference capital; Sharpe is
annualized with sqrt(252) (that scaling assumes independent days; the intervals do not).

Everything that is fitted (selections, thresholds, buckets, weights) is fitted on a training
window passed explicitly and returned as a plain object, so walk-forward folds can never read
their own test sessions.
"""

from __future__ import annotations

import itertools
import math
from dataclasses import dataclass, field

import numpy as np
import pandas as pd
from scipy import stats

from nexus_trade.metrics import SESSIONS_PER_MONTH
from nexus_trade.taxes import TaxAccount, tax_cash_flows, taxes_from_daily

INITIAL = 10_000.0
POINT_VALUE = 0.20  # R$ per index point per WIN contract
MARGIN = 155.0  # R$ per WIN contract (day-trade margin assumed in the study)
YEAR = 252
MIN_ACTIVE_SESSIONS = 60
MIN_TRADES = 100
BLOCK_LENGTHS = (1, 5, 10, 21)

# --------------------------------------------------------------------------- matrices


def daily_matrix(daily: pd.DataFrame, sessions, column: str = "net") -> pd.DataFrame:
    """Long store table -> sessions x run_id matrix (zeros where a run had no row)."""
    if daily.empty:
        return pd.DataFrame(index=pd.Index(sessions, name="session"))
    m = daily.pivot_table(index="session", columns="run_id", values=column, aggfunc="sum")
    return m.reindex(pd.Index(sessions, name="session")).fillna(0.0)


def window(series: pd.Series | pd.DataFrame, start, end):
    idx = series.index
    return series[(idx >= start) & (idx <= end)]


# --------------------------------------------------------------------------- metrics


def max_drawdown_brl(net: pd.Series) -> float:
    cum = net.cumsum()
    peak = np.maximum.accumulate(np.r_[0.0, cum.to_numpy()])[1:]
    return float((peak - cum.to_numpy()).max()) if len(cum) else 0.0


def sharpe(net: pd.Series | np.ndarray) -> float:
    x = np.asarray(net, dtype=float)
    sd = x.std(ddof=1) if len(x) > 1 else 0.0
    return float(x.mean() / sd * math.sqrt(YEAR)) if sd > 1e-12 else float("nan")


def series_stats(net: pd.Series, trades: pd.Series | None = None,
                 initial: float = INITIAL) -> dict:
    """Per-month and risk figures of one daily net series (one contract, R$)."""
    n = len(net)
    months = n / SESSIONS_PER_MONTH
    total = float(net.sum())
    monthly = net.groupby(pd.PeriodIndex(pd.to_datetime(net.index), freq="M")).sum()
    out = {
        "sessions": n, "months": months, "net": total,
        "pnl_per_month": total / months if months else float("nan"),
        "return_per_month": total / months / initial if months else float("nan"),
        "sharpe": sharpe(net),
        "max_dd": max_drawdown_brl(net), "max_dd_pct": max_drawdown_brl(net) / initial,
        "profitable_days": float((net > 0).sum() / max((net != 0).sum(), 1)),
        "profitable_months": float((monthly > 0).mean()) if len(monthly) else float("nan"),
        "active_sessions": int((net != 0).sum()),
    }
    if trades is not None:
        out["trades"] = int(trades.sum())
        out["trades_per_month"] = out["trades"] / months if months else float("nan")
    return out


def trade_stats(trades: pd.DataFrame) -> dict:
    if trades.empty:
        return {"profit_factor": float("nan"), "expectancy": float("nan"),
                "win_rate": float("nan")}
    wins = trades.loc[trades["net_pnl"] > 0, "net_pnl"].sum()
    losses = -trades.loc[trades["net_pnl"] < 0, "net_pnl"].sum()
    return {"profit_factor": float(wins / losses) if losses > 0 else float("nan"),
            "expectancy": float(trades["net_pnl"].mean()),
            "win_rate": float((trades["net_pnl"] > 0).mean())}


def breakeven_slippage(daily: pd.DataFrame, contracts: int = 1) -> float:
    """Slippage (points per execution per contract) that brings the net result to zero:
    (gross at reference prices - fees) / (executions x contracts x R$ 0.20). Exact for market
    orders; approximate when stops/targets are set from slipped fills."""
    executions = daily["executions"].sum()
    if executions == 0:
        return float("nan")
    reference_gross = daily["gross"].sum() + daily["slippage"].sum()
    return float((reference_gross - daily["fees"].sum())
                 / (executions * contracts * POINT_VALUE))


def without_top(values: pd.Series, share: float) -> float:
    """Total after removing the best ``share`` of observations (at least one)."""
    v = values.sort_values(ascending=False)
    k = max(1, int(math.ceil(share * len(v))))
    return float(v.iloc[k:].sum())


# --------------------------------------------------------------------------- bootstrap


def stationary_indices(n: int, mean_block: float, reps: int,
                       rng: np.random.Generator) -> np.ndarray:
    """Politis-Romano stationary bootstrap: (reps, n) indices, geometric blocks, wrap-around."""
    p = 1.0 / max(mean_block, 1.0)
    idx = np.empty((reps, n), dtype=np.int64)
    idx[:, 0] = rng.integers(0, n, reps)
    starts = rng.random((reps, n)) < p
    fresh = rng.integers(0, n, (reps, n))
    for t in range(1, n):
        idx[:, t] = np.where(starts[:, t], fresh[:, t], (idx[:, t - 1] + 1) % n)
    return idx


def politis_white_block(x) -> float:
    """Automatic mean block length for the stationary bootstrap (Politis & White 2004 with the
    Patton, Politis & White 2009 correction)."""
    x = np.asarray(x, dtype=float)
    n = len(x)
    if n < 10 or x.std() == 0:
        return 1.0
    x = x - x.mean()
    kn = max(5, int(math.ceil(math.log10(n))))
    mmax = int(math.ceil(math.sqrt(n))) + kn
    bmax = math.ceil(min(3 * math.sqrt(n), n / 3))
    acov = np.array([np.dot(x[: n - k], x[k:]) / n for k in range(mmax + 1)])
    rho = acov[1:] / acov[0]
    crit = 2.0 * math.sqrt(math.log10(n) / n)
    mhat = mmax
    for m in range(1, mmax - kn + 1):
        if np.all(np.abs(rho[m - 1: m - 1 + kn]) < crit):
            mhat = m
            break
    big_m = min(2 * mhat, mmax)
    ks = np.arange(-big_m, big_m + 1)
    t = np.abs(ks / big_m) if big_m else np.zeros_like(ks, dtype=float)
    lam = np.where(t <= 0.5, 1.0, np.where(t <= 1.0, 2 * (1 - t), 0.0))
    ac = acov[np.abs(ks)]
    g = np.sum(lam * np.abs(ks) * ac)
    s0 = np.sum(lam * ac)
    d_sb = 2 * s0 ** 2
    if d_sb <= 0:
        return 1.0
    b = (2 * g ** 2 / d_sb) ** (1 / 3) * n ** (1 / 3)
    return float(min(max(b, 1.0), bmax))


def newey_west_se(x) -> float:
    """HAC (Bartlett) standard error of the mean, lag floor(4 (n/100)^(2/9))."""
    x = np.asarray(x, dtype=float)
    n = len(x)
    lag = int(math.floor(4 * (n / 100) ** (2 / 9)))
    e = x - x.mean()
    var = np.dot(e, e) / n
    for k in range(1, lag + 1):
        var += 2 * (1 - k / (lag + 1)) * np.dot(e[:-k], e[k:]) / n
    return float(math.sqrt(max(var, 0.0) / n))


def _stat(sample: np.ndarray, kind: str) -> np.ndarray:
    if kind == "mean":
        return sample.mean(axis=1)
    sd = sample.std(axis=1, ddof=1)
    with np.errstate(divide="ignore", invalid="ignore"):
        return np.where(sd > 1e-12, sample.mean(axis=1) / sd * math.sqrt(YEAR), np.nan)


def bootstrap_ci(x, block: float | None = None, reps: int = 2000, alpha: float = 0.05,
                 seed: int = 0, y=None) -> dict:
    """Stationary-bootstrap percentile intervals for the daily mean (as R$ per month) and the
    annualized Sharpe of ``x``; with ``y``, of the paired difference x - y (same resampled
    sessions for both series). ``block`` None: Politis-White on x (or on x - y)."""
    x = np.asarray(x, dtype=float)
    yv = None if y is None else np.asarray(y, dtype=float)
    base = x if yv is None else x - yv
    b = politis_white_block(base) if block is None else float(block)
    rng = np.random.default_rng(seed)
    idx = stationary_indices(len(x), b, reps, rng)
    sx = x[idx]
    mean = _stat(sx, "mean") * SESSIONS_PER_MONTH
    shp = _stat(sx, "sharpe")
    if yv is not None:
        sy = yv[idx]
        mean = mean - _stat(sy, "mean") * SESSIONS_PER_MONTH
        shp = shp - _stat(sy, "sharpe")
        point_mean = (x.mean() - yv.mean()) * SESSIONS_PER_MONTH
        point_sharpe = sharpe(x) - sharpe(yv)
    else:
        point_mean, point_sharpe = x.mean() * SESSIONS_PER_MONTH, sharpe(x)
    q = [alpha / 2, 1 - alpha / 2]
    lo_m, hi_m = np.nanquantile(mean, q)
    lo_s, hi_s = np.nanquantile(shp, q)
    return {"block": b, "pnl_per_month": point_mean, "pnl_lo": lo_m, "pnl_hi": hi_m,
            "sharpe": point_sharpe, "sharpe_lo": lo_s, "sharpe_hi": hi_s,
            "p_positive": float(np.mean(mean > 0))}


def block_sensitivity(x, y=None, blocks=BLOCK_LENGTHS, reps: int = 2000, seed: int = 0
                      ) -> pd.DataFrame:
    """``bootstrap_ci`` at the automatic block length and at each fixed one."""
    rows = [{"block_rule": "auto", **bootstrap_ci(x, None, reps, seed=seed, y=y)}]
    rows += [{"block_rule": str(b), **bootstrap_ci(x, b, reps, seed=seed, y=y)} for b in blocks]
    return pd.DataFrame(rows)


# --------------------------------------------------------------------------- taxes


def economic_tax(month_net: np.ndarray, rate: float = 0.2, carry: float = 0.0) -> np.ndarray:
    """Tax accrued per month with indefinite loss carryforward (the IRRF is a prepayment of it:
    withheld, credited and refunded, it nets to zero in the economic view)."""
    out = np.zeros(len(month_net))
    for i, net in enumerate(month_net):
        if net > 0:
            used = min(net, carry)
            carry -= used
            out[i] = rate * (net - used)
        else:
            carry -= net
    return out


def after_tax_series(net: pd.Series, carry_from: TaxAccount | None = None) -> dict:
    """Taxes of a daily series run as one taxpayer: monthly table, cash outflows (IRRF on the
    day, DARF on its due date), economic after-tax total (accrued tax) and the cash view."""
    table = taxes_from_daily(net, account=carry_from)
    flows = tax_cash_flows(net, table)
    return {"table": table, "cash_flows": flows,
            "economic_net": float(net.sum() - table["tax_due"].sum()),
            "cash_net": float(net.sum() - flows.sum()),
            "refund_receivable": float(table["irrf_refund"].sum()),
            "owed_after": float(table["tax_paid"].sum() - flows.sum())}


def paired_after_tax_bootstrap(x: pd.Series, y: pd.Series, reps: int = 2000, seed: int = 0,
                               alpha: float = 0.05) -> dict:
    """Paired bootstrap of the after-tax (economic) difference per month: calendar months are
    resampled with replacement (the same months for both series) and taxes, with loss
    carryforward, are recomputed on every resampled path."""
    months = pd.PeriodIndex(pd.to_datetime(x.index), freq="M")
    mx = x.groupby(months).sum().to_numpy()
    my = y.groupby(months).sum().to_numpy()
    k = len(mx)
    sessions = len(x)
    rng = np.random.default_rng(seed)
    diffs = np.empty(reps)
    for r in range(reps):
        pick = rng.integers(0, k, k)
        ax, ay = mx[pick], my[pick]
        diffs[r] = (ax.sum() - economic_tax(ax).sum()) - (ay.sum() - economic_tax(ay).sum())
    scale = SESSIONS_PER_MONTH / sessions
    point = ((mx.sum() - economic_tax(mx).sum()) - (my.sum() - economic_tax(my).sum())) * scale
    lo, hi = np.quantile(diffs * scale, [alpha / 2, 1 - alpha / 2])
    return {"after_tax_diff_per_month": point, "lo": lo, "hi": hi,
            "p_positive": float(np.mean(diffs > 0))}


# --------------------------------------------------------------------------- capital


def capital_profile(daily: pd.DataFrame, trades: pd.DataFrame, initial: float = INITIAL,
                    margin: float = MARGIN, contracts: int = 1,
                    tax_cash: pd.Series | None = None) -> dict:
    """Capital quantities of one strategy (cash basis; with ``tax_cash``, after the tax cash
    flows, refunds never counted). ``daily``: store table (session, net, min_rel...);
    ``trades``: store trades. Intraday minima are at the adverse bar extreme (a bound)."""
    d = daily.sort_values("session").set_index("session")
    flows = (tax_cash.reindex(d.index, fill_value=0.0) if tax_cash is not None
             else pd.Series(0.0, index=d.index))
    end_cum = (d["net"] - flows).cumsum()
    start_cum = end_cum.shift(1, fill_value=0.0)
    low_cum = start_cum + d["min_rel"].clip(upper=0.0)
    out = {"required_capital": 0.0, "exhausted_close": None, "exhausted_adverse": None,
           "shortfall_entry": None, "min_equity": float(initial + low_cum.min())}
    hit = end_cum[initial + end_cum <= 0]
    out["exhausted_close"] = hit.index[0] if len(hit) else None
    hit = low_cum[initial + low_cum <= 0]
    out["exhausted_adverse"] = hit.index[0] if len(hit) else None
    need = [float((-low_cum).max())]
    if len(trades):
        t = trades.sort_values("entry_time")
        exits = trades.sort_values("exit_time")
        exit_times = exits["exit_time"].to_numpy()
        realized = np.r_[0.0, exits["net_pnl"].cumsum().to_numpy()]
        # realized P&L of trades exited at or before each entry (same-open exits included)
        pos = np.searchsorted(exit_times, t["entry_time"].to_numpy(), side="right")
        before = realized[pos]
        day_flows = flows.cumsum().shift(1, fill_value=0.0)
        before = before - t["session"].map(day_flows).to_numpy(dtype=float)
        required = margin * t["quantity"].to_numpy() - before
        need.append(float(required.max()))
        short = initial + before < margin * t["quantity"].to_numpy()
        if short.any():
            out["shortfall_entry"] = t["entry_time"].iloc[int(np.argmax(short))]
    out["required_capital"] = max(0.0, *need)
    out["max_dd"] = max_drawdown_brl(d["net"] - flows)
    return out


def portfolio_bars(bars: pd.DataFrame, weights: dict[str, float] | None = None) -> pd.DataFrame:
    """Bar-level portfolio of separate books from stored bars (long format, run_id column):
    summed P&L, summed adverse-extreme P&L, gross and net position, and margin for separate
    accounts (sum |q|) vs one netted account (|sum q|)."""
    w = weights or {rid: 1.0 for rid in bars["run_id"].unique()}
    frames = []
    for rid, g in bars.groupby("run_id"):
        g = g.drop(columns="run_id")
        frames.append(g.mul(w.get(rid, 0.0)).add_suffix(f"|{rid}"))
    wide = pd.concat(frames, axis=1).sort_index().ffill().fillna(0.0)
    q = wide.filter(like="quantity|")
    return pd.DataFrame({
        "cum": wide.filter(like="cum|").sum(axis=1),
        "cum_low": wide.filter(like="cum_low|").sum(axis=1),
        "gross_position": q.abs().sum(axis=1), "net_position": q.sum(axis=1),
        "members_long": (q > 0).sum(axis=1), "members_short": (q < 0).sum(axis=1),
    })


# --------------------------------------------------------------------------- multiple testing


def deflated_sharpe(daily: np.ndarray, sr_trials: np.ndarray, n_trials: float) -> float:
    """Probability that the true per-day Sharpe exceeds the expected maximum of ``n_trials``
    unskilled trials (Bailey & Lopez de Prado 2014). Per-day (not annualized) Sharpe; the
    variance of the trials' per-day Sharpe ratios sets the expected maximum."""
    x = np.asarray(daily, dtype=float)
    t = len(x)
    sd = x.std(ddof=1)
    if sd <= 0 or t < 30:
        return float("nan")
    sr = x.mean() / sd
    skew = stats.skew(x)
    kurt = stats.kurtosis(x, fisher=False)
    var = np.nanvar(sr_trials, ddof=1)
    n = max(float(n_trials), 2.0)
    gamma = 0.5772156649
    emax = math.sqrt(var) * ((1 - gamma) * stats.norm.ppf(1 - 1 / n)
                             + gamma * stats.norm.ppf(1 - 1 / (n * math.e)))
    denom = math.sqrt(max(1 - skew * sr + (kurt - 1) / 4 * sr ** 2, 1e-12))
    return float(stats.norm.cdf((sr - emax) * math.sqrt(t - 1) / denom))


def effective_trials(matrix: pd.DataFrame) -> float:
    """Participation ratio of the correlation eigenvalues: (sum l)^2 / sum l^2. Equals the
    number of columns for independent trials and 1 for identical ones."""
    m = matrix.loc[:, matrix.std() > 0]
    if m.shape[1] < 2:
        return float(m.shape[1])
    eig = np.clip(np.linalg.eigvalsh(np.corrcoef(m.to_numpy().T)), 0, None)
    return float(eig.sum() ** 2 / (eig ** 2).sum())


def pbo(matrix: pd.DataFrame, blocks: int = 16) -> dict:
    """Probability of backtest overfitting by combinatorially symmetric cross-validation
    (Bailey et al. 2017): the share of in-sample/out-of-sample block splits in which the
    configuration with the best in-sample Sharpe ranks at or below the median out of sample."""
    m = matrix.loc[:, matrix.std() > 0].to_numpy(dtype=float)
    t, n = m.shape
    if n < 2:
        return {"pbo": float("nan"), "splits": 0, "configs": n, "logits": np.array([])}
    size = t // blocks
    m = m[t - size * blocks:]
    parts = m.reshape(blocks, size, n)
    s1, s2 = parts.sum(axis=1), (parts ** 2).sum(axis=1)
    combos = np.array(list(itertools.combinations(range(blocks), blocks // 2)))
    ind = np.zeros((len(combos), blocks))
    ind[np.arange(len(combos))[:, None], combos] = 1.0
    cnt = size * blocks / 2

    def sharpe_of(mask):
        a, b = mask @ s1, mask @ s2
        var = (b - a ** 2 / cnt) / (cnt - 1)
        return a / cnt / np.sqrt(np.maximum(var, 1e-18))

    is_sr, oos_sr = sharpe_of(ind), sharpe_of(1 - ind)
    best = is_sr.argmax(axis=1)
    chosen = oos_sr[np.arange(len(combos)), best]
    rank = (oos_sr < chosen[:, None]).sum(axis=1) + 1
    w = rank / (n + 1)
    logits = np.log(w / (1 - w))
    return {"pbo": float(np.mean(logits <= 0)), "splits": len(combos), "configs": n,
            "logits": logits}


def bh_fdr(pvalues, q: float = 0.10) -> np.ndarray:
    """Benjamini-Hochberg: True where the hypothesis is rejected at FDR ``q``."""
    p = np.asarray(pvalues, dtype=float)
    ok = ~np.isnan(p)
    out = np.zeros(len(p), dtype=bool)
    pv = p[ok]
    if not len(pv):
        return out
    order = np.argsort(pv)
    thresh = q * np.arange(1, len(pv) + 1) / len(pv)
    passed = pv[order] <= thresh
    k = np.max(np.nonzero(passed)[0]) + 1 if passed.any() else 0
    rej = np.zeros(len(pv), dtype=bool)
    rej[order[:k]] = True
    out[np.nonzero(ok)[0]] = rej
    return out


def months_needed(x, alpha: float = 0.05, power: float = 0.8) -> float:
    """Months of sessions needed to tell a daily mean like ``x``'s from zero (two-sided), with
    the variance inflated by the lag-1 autocorrelation (AR(1) approximation)."""
    x = np.asarray(x, dtype=float)
    mu, sd = x.mean(), x.std(ddof=1)
    if mu == 0 or sd == 0:
        return float("inf")
    rho = np.corrcoef(x[:-1], x[1:])[0, 1] if len(x) > 2 else 0.0
    rho = 0.0 if not np.isfinite(rho) else max(min(rho, 0.9), -0.9)
    z = stats.norm.ppf(1 - alpha / 2) + stats.norm.ppf(power)
    n = (z * sd / mu) ** 2 * (1 + rho) / (1 - rho)
    return float(n / SESSIONS_PER_MONTH)


def lag1(x) -> float:
    x = np.asarray(x, dtype=float)
    if len(x) < 3 or x.std() == 0:
        return float("nan")
    return float(np.corrcoef(x[:-1], x[1:])[0, 1])


# --------------------------------------------------------------------------- post-hoc rules


def trades_after_session_limits(trades: pd.DataFrame, loss_limit: float | None = None,
                                max_losses: int | None = None) -> pd.DataFrame:
    """Trades kept under the engine's session rules (``BacktestConfig.daily_loss_limit`` /
    ``max_consecutive_losses``): an entry is refused once that session's realized net (trades
    exited at or before the entry's fill) is <= -limit, or after ``max_losses`` losing trades in
    a row; every later entry of the session is refused too. Exact for single-position
    strategies (every trade carries its own costs; positions never overlap)."""
    if trades.empty or (loss_limit is None and max_losses is None):
        return trades
    keep = np.ones(len(trades), dtype=bool)
    t = trades.reset_index(drop=True)
    for _, g in t.groupby("session", sort=False):
        g = g.sort_values("entry_time")
        exits = g.sort_values("exit_time")
        ex_t = exits["exit_time"].to_numpy()
        ex_net = exits["net_pnl"].to_numpy()
        stopped = False
        for idx, entry in zip(g.index, g["entry_time"].to_numpy(), strict=True):
            if stopped:
                keep[idx] = False
                continue
            done = ex_net[ex_t <= entry]
            refuse = False
            if loss_limit is not None and done.sum() <= -loss_limit:
                refuse = True
            if max_losses is not None and len(done) >= max_losses:
                streak = 0
                for v in done[::-1]:
                    if v < 0:
                        streak += 1
                    else:
                        break
                refuse |= streak >= max_losses
            if refuse:
                stopped = True
                keep[idx] = False
    return t[keep]


def daily_from_trades(trades: pd.DataFrame, sessions) -> pd.Series:
    return trades.groupby("session")["net_pnl"].sum().reindex(
        pd.Index(sessions, name="session"), fill_value=0.0)


def suspension_mask(net: pd.Series, window_sessions: int = 20, threshold: float = 0.0,
                    drawdown: float | None = None) -> pd.Series:
    """True where the strategy trades. Decided before each session from the strategy's own
    paper results of earlier sessions: suspend when the trailing ``window_sessions`` sum is
    below ``-threshold`` (or the paper drawdown from its peak exceeds ``drawdown``); resume when
    the trailing sum turns positive."""
    x = net.to_numpy(dtype=float)
    trailing = pd.Series(x).rolling(window_sessions, min_periods=window_sessions).sum().shift(1)
    cum = np.cumsum(x)
    peak = np.maximum.accumulate(np.r_[0.0, cum])[1:]
    dd_prev = np.r_[0.0, (peak - cum)[:-1]]
    active, out = True, np.ones(len(x), dtype=bool)
    for i in range(len(x)):
        tr = trailing.iloc[i]
        if active:
            bad = (not np.isnan(tr) and tr < -threshold) or (
                drawdown is not None and dd_prev[i] > drawdown)
            if bad:
                active = False
        elif not np.isnan(tr) and tr > 0:
            active = True
        out[i] = active
    return pd.Series(out, index=net.index)


def period_loss_mask(net: pd.Series, freq: str, limit: float) -> pd.Series:
    """True where the strategy trades: within each week ('W') or month ('M'), sessions after
    the period's traded result has fallen to -limit or below are skipped."""
    periods = pd.PeriodIndex(pd.to_datetime(net.index), freq=freq)
    out = np.ones(len(net), dtype=bool)
    x = net.to_numpy(dtype=float)
    current, cum = None, 0.0
    for i, p in enumerate(periods):
        if p != current:
            current, cum = p, 0.0
        if cum <= -limit:
            out[i] = False
        else:
            cum += x[i]
    return pd.Series(out, index=net.index)


# --------------------------------------------------------------------------- walk-forward


@dataclass(frozen=True)
class Fold:
    name: str
    start: object
    end: object
    train_start: object

    @property
    def train_end(self):
        return pd.Timestamp(self.start).date() - pd.Timedelta(days=1)


def half_year_folds(first_test: str, last_end: str, train_start: str) -> list[Fold]:
    """Expanding-window folds with half-year test periods from ``first_test``."""
    folds = []
    start = pd.Timestamp(first_test)
    end_all = pd.Timestamp(last_end)
    while start <= end_all:
        end = min(start + pd.DateOffset(months=6) - pd.Timedelta(days=1), end_all)
        name = f"{start.year}H{1 if start.month <= 6 else 2}"
        folds.append(Fold(name, start.date(), end.date(), pd.Timestamp(train_start).date()))
        start = start + pd.DateOffset(months=6)
    return folds


@dataclass
class Procedure:
    """A rule fitted on training sessions that yields a daily series on test sessions."""

    name: str
    family: str
    label: str
    fitted: dict = field(default_factory=dict)  # fold -> description of the fit


def window_results(matrix: pd.DataFrame, trades_count: pd.DataFrame, meta: pd.DataFrame,
                   start, end) -> pd.DataFrame:
    """Per-run metrics on [start, end] in the format ``research.select_candidates`` reads."""
    net = window(matrix, start, end)
    cnt = window(trades_count, start, end)
    months = pd.PeriodIndex(pd.to_datetime(net.index), freq="M")
    monthly = net.groupby(months).sum()
    sd = net.std(ddof=1)
    out = meta.copy()
    out["trades"] = cnt.sum().reindex(out["run_id"]).to_numpy()
    out["sharpe"] = (net.mean() / sd * math.sqrt(YEAR)).replace([np.inf, -np.inf], np.nan
                                                               ).reindex(out["run_id"]).to_numpy()
    out["profitable_months"] = (monthly > 0).mean().reindex(out["run_id"]).to_numpy()
    out["net_pnl"] = net.sum().reindex(out["run_id"]).to_numpy()
    out["status"] = np.where(out["status"].eq("ok") & (out["trades"] > 0), "ok", "ok_no_trades")
    return out


def choose_gate(net_train: pd.Series, buckets_train: pd.DataFrame, features,
                min_sessions: int = 40) -> dict | None:
    """The single-feature tercile gate that most improves training Sharpe: enable the buckets
    whose training mean is positive (each enabled bucket needs ``min_sessions`` sessions).
    None when no gate disables anything or none improves training Sharpe."""
    base = sharpe(net_train)
    best, best_sr = None, base
    for f in features:
        b = buckets_train[f]
        enabled = []
        for level in (0.0, 1.0, 2.0):
            sel = net_train[b == level]
            if len(sel) >= min_sessions and sel.mean() > 0:
                enabled.append(level)
        if not enabled or len(enabled) == 3:
            continue
        gated = net_train.where(b.isin(enabled), 0.0)
        sr = sharpe(gated)
        if np.isfinite(sr) and sr > best_sr:
            best, best_sr = {"feature": f, "enabled": enabled, "train_sharpe": sr,
                             "train_sharpe_ungated": base}, sr
    return best


def inverse_vol_weights(train: pd.DataFrame) -> dict[str, float]:
    sd = train.std(ddof=1).replace(0, np.nan)
    w = (1 / sd).fillna(0.0)
    return (w / w.sum()).to_dict() if w.sum() > 0 else {}


def tax_combined_vs_standalone(members: pd.DataFrame) -> dict:
    """Economic tax of separate taxpayers (one per member) vs one taxpayer on the sum."""
    months = pd.PeriodIndex(pd.to_datetime(members.index), freq="M")
    monthly = members.groupby(months).sum()
    standalone = sum(economic_tax(monthly[c].to_numpy()).sum() for c in monthly)
    combined = economic_tax(monthly.sum(axis=1).to_numpy()).sum()
    return {"standalone": float(standalone), "combined": float(combined)}



def mask_sessions(signals: pd.Series | pd.DataFrame, data: pd.DataFrame, off) -> pd.DataFrame:
    """Signals with the target held flat on every bar of the sessions in ``off`` (an engine
    run of a session gate). Other columns (exits, per-entry levels) are kept."""
    from nexus_trade.backtest import to_targets

    frame = signals.to_frame("signal") if isinstance(signals, pd.Series) else signals.copy()
    target = to_targets(frame, allow_short=True).copy()
    target[data["session"].isin(off).to_numpy()] = 0.0
    frame["target"] = target
    return frame.drop(columns=[c for c in ("signal",) if c in frame.columns])
