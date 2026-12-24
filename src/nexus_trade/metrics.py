"""Performance metrics computed from a BacktestResult (no plotting here).

Undefined metrics (no trades, no losses, too few observations, no variability) are
reported as ``None`` with an explanatory note - never as a misleading zero.
"""

import math

import numpy as np
import pandas as pd

from nexus_trade.backtest import BacktestResult

TRADING_DAYS_PER_YEAR = 252
MIN_SHARPE_OBSERVATIONS = 20


def drawdown(equity: pd.Series, initial_capital: float | None = None) -> pd.DataFrame:
    """Running peak, drawdown in BRL (<= 0) and in percent of the peak (<= 0)."""
    peak = equity.cummax()
    if initial_capital is not None:
        peak = peak.clip(lower=initial_capital)
    dd = equity - peak
    return pd.DataFrame({"peak": peak, "drawdown": dd, "drawdown_pct": dd / peak})


def max_drawdown(equity: pd.Series, initial_capital: float | None = None) -> tuple[float, float]:
    """Largest peak-to-trough decline as (BRL, fraction of peak), both reported as positive."""
    dd = drawdown(equity, initial_capital)
    return float(-dd["drawdown"].min()), float(-dd["drawdown_pct"].min())


def ratio_returns(result: BacktestResult, daily: pd.DataFrame) -> tuple[pd.Series, str]:
    """Daily returns for Sharpe/Sortino, and how they are measured.

    Margin-traded futures trade a fixed number of contracts whatever the equity, so a day's
    return is its P&L over the initial capital: percent returns on current equity would weigh
    the same R$ result more after losses (a losing run can then show a positive Sharpe).
    Cash equity is sized from current cash, so percent returns on equity are used.
    """
    if result.config.instrument.is_margined:
        return (daily["pnl"] / result.config.initial_capital,
                "daily P&L over the initial capital (fixed contracts)")
    return daily["return_pct"], "daily returns on equity"


def daily_performance(result: BacktestResult) -> pd.DataFrame:
    """One row per session in the backtest period. Positions are flat overnight, so the
    end-of-session equity is cash."""
    p = result.portfolio
    end_equity = p.groupby("session")["equity"].last()
    start_equity = end_equity.shift(1).fillna(result.config.initial_capital)
    t = result.trades.groupby("session")
    daily = pd.DataFrame({
        "start_equity": start_equity,
        "end_equity": end_equity,
        "pnl": end_equity - start_equity,
        "return_pct": (end_equity - start_equity) / start_equity,
        "trades": t.size(),
        "gross_pnl": t["gross_pnl"].sum(),
        "fees": t["fees"].sum(),
        "slippage_cost": t["slippage_cost"].sum(),
    })
    fill = {"trades": 0, "gross_pnl": 0.0, "fees": 0.0, "slippage_cost": 0.0}
    daily = daily.fillna(fill).astype({"trades": int})
    daily["tradable"] = result.sessions["tradable"].reindex(daily.index)
    daily.index.name = "session"
    return daily


def sharpe_ratio(daily_returns: pd.Series, risk_free_rate: float = 0.0):
    """Annualized Sharpe ratio of daily returns, or (None, reason) when not meaningful."""
    n = len(daily_returns)
    if n < MIN_SHARPE_OBSERVATIONS:
        return None, f"needs >= {MIN_SHARPE_OBSERVATIONS} daily returns (have {n})"
    rf_daily = (1 + risk_free_rate) ** (1 / TRADING_DAYS_PER_YEAR) - 1
    excess = daily_returns - rf_daily
    std = excess.std(ddof=1)
    if not np.isfinite(std) or math.isclose(std, 0.0, abs_tol=1e-12):
        return None, "daily returns have no variability"
    value = excess.mean() / std * math.sqrt(TRADING_DAYS_PER_YEAR)
    note = (f"annualized (sqrt {TRADING_DAYS_PER_YEAR}), {n} daily returns, "
            f"risk-free rate {risk_free_rate:.2%}/yr; short samples are unreliable")
    return float(value), note


def sortino_ratio(daily_returns: pd.Series, target: float = 0.0):
    """Annualized Sortino ratio: mean excess daily return over the downside deviation
    sqrt(mean(min(r - target, 0)^2)) of all days, times sqrt(252). (value, note)."""
    n = len(daily_returns)
    if n < MIN_SHARPE_OBSERVATIONS:
        return None, f"needs >= {MIN_SHARPE_OBSERVATIONS} daily returns (have {n})"
    excess = daily_returns - target
    downside = math.sqrt(float((excess.clip(upper=0) ** 2).mean()))
    if math.isclose(downside, 0.0, abs_tol=1e-12):
        if excess.mean() > 0:
            return math.inf, "no losing days (infinite)"
        return None, "no losing days and no gains"
    value = excess.mean() / downside * math.sqrt(TRADING_DAYS_PER_YEAR)
    return float(value), (f"annualized (sqrt {TRADING_DAYS_PER_YEAR}), target {target:.0%}, "
                          f"{n} daily returns")


SESSIONS_PER_MONTH = TRADING_DAYS_PER_YEAR / 12  # 21: one "month" when normalizing periods


def annualized_return(initial: float, final: float, sessions: int, compound: bool = True):
    """Annual return over ``sessions`` trading days (252 per year). (value, note).

    ``compound=False`` scales the total return linearly (fixed position size, e.g. one WIN
    contract whatever the equity: gains are not reinvested, so compounding would overstate).
    """
    if sessions < MIN_SHARPE_OBSERVATIONS:
        return None, f"needs >= {MIN_SHARPE_OBSERVATIONS} sessions (have {sessions})"
    years = sessions / TRADING_DAYS_PER_YEAR
    if not compound:
        return (float((final - initial) / initial / years),
                f"total return / {years:.2f} years ({sessions} sessions), not compounded "
                "(fixed contracts)")
    if final <= 0:
        return None, "equity reached zero or below"
    value = (final / initial) ** (1 / years) - 1
    return float(value), f"compounded over {sessions} sessions, {TRADING_DAYS_PER_YEAR} per year"


def per_month(total: float, sessions: int) -> float | None:
    """``total`` spread over the period's length in months of 21 sessions (comparable across
    periods of different length)."""
    return None if sessions == 0 else float(total / (sessions / SESSIONS_PER_MONTH))


def calmar_ratio(annual_return, max_dd_pct: float):
    if annual_return is None:
        return None, "annualized return undefined"
    if math.isclose(max_dd_pct, 0.0, abs_tol=1e-12):
        return None, "no drawdown"
    return float(annual_return / max_dd_pct), "annualized return / max drawdown (%)"


def monthly_pnl(result: BacktestResult) -> pd.Series:
    """Net P&L per calendar month over all sessions in the period (months without trades
    count as zero; months without data are absent)."""
    daily = daily_performance(result)
    months = pd.PeriodIndex(pd.to_datetime(pd.Index(daily.index)), freq="M")
    return daily["pnl"].groupby(months).sum()


def _half_year(day) -> str:
    return f"{day.year}H{1 if day.month <= 6 else 2}"


PERIODS = {  # name -> label of the period a session belongs to
    "week": lambda d: str((pd.Timestamp(d) - pd.Timedelta(days=d.weekday())).date()),
    "month": lambda d: f"{d.year}-{d.month:02d}",
    "quarter": lambda d: f"{d.year}Q{(d.month + 2) // 3}",
    "half": _half_year,
    "year": lambda d: str(d.year),
}


def gains_losses(trades: pd.DataFrame, sessions, by="month", net: str = "net_pnl"
                 ) -> pd.DataFrame:
    """Winning and losing trades added up separately per period, after costs.

    One row per period that has a session, in order: ``start`` (its first session), ``gains``,
    ``losses`` (zero or negative), ``net`` and ``trades``. ``by`` is a name in ``PERIODS`` or a
    function from a session date to a label. ``trades`` needs ``session`` and the ``net`` column;
    trades outside ``sessions`` are refused.
    """
    if not callable(by) and by not in PERIODS:
        raise ValueError(f"by must be one of {', '.join(PERIODS)} or a function, not {by!r}")
    label = by if callable(by) else PERIODS[by]
    days = pd.Series(sorted(set(sessions)), dtype=object)
    labels = pd.Series([label(d) for d in days], index=days.tolist(), dtype=object)
    if not set(trades["session"]) <= set(labels.index):
        raise ValueError("some trades are outside the given sessions")
    out = days.groupby(labels.to_numpy(), sort=False).first().to_frame("start")
    result = trades[net].astype(float)
    period = trades["session"].map(labels)
    columns = {"gains": result.clip(lower=0), "losses": result.clip(upper=0), "net": result}
    for name, values in columns.items():
        out[name] = values.groupby(period).sum().reindex(out.index, fill_value=0.0)
    out["trades"] = result.groupby(period).size().reindex(out.index, fill_value=0).astype(int)
    return out.rename_axis("period")


def summarize(result: BacktestResult, risk_free_rate: float = 0.0) -> pd.DataFrame:
    """Performance summary as a table: section, metric, value, unit, note."""
    cfg, p, trades = result.config, result.portfolio, result.trades
    daily = daily_performance(result)
    initial = cfg.initial_capital
    final = float(p["equity"].iloc[-1])
    net = trades["net_pnl"]
    wins, losses = net[net > 0], net[net < 0]
    n_trades = len(trades)
    rows = []

    def add(section, metric, value, unit, note=""):
        rows.append({"section": section, "metric": metric, "value": value, "unit": unit,
                     "note": note})

    none_if_empty = "no completed trades"
    sessions = daily.index
    add("Financial", "Initial capital", initial, "BRL")
    add("Financial", "Final capital", final, "BRL", "equity at the last bar (positions are flat)")
    add("Financial", "Gross P&L (before execution costs)", float(trades["gross_pnl"].sum()), "BRL",
        "at raw bar-open prices, before fees and slippage")
    add("Financial", "Total transaction costs (fees)", float(trades["fees"].sum()), "BRL")
    add("Financial", "Total estimated slippage", float(trades["slippage_cost"].sum()), "BRL")
    add("Financial", "Net P&L (after execution costs)", final - initial, "BRL", "before income tax")
    add("Financial", "Total return", (final - initial) / initial, "pct",
        "on the initial capital; futures are margined, so this depends on the capital chosen")
    fixed_size = cfg.instrument.is_margined
    annual, annual_note = annualized_return(initial, final, len(daily), compound=not fixed_size)
    add("Financial", "Annualized return", annual, "pct", annual_note)
    months_note = (f"over {len(daily)} sessions = {len(daily) / SESSIONS_PER_MONTH:.1f} months "
                   f"of {SESSIONS_PER_MONTH:.0f} sessions; comparable across periods")
    add("Financial", "Net P&L per month", per_month(final - initial, len(daily)), "BRL",
        months_note)
    add("Financial", "Return per month", per_month((final - initial) / initial, len(daily)),
        "pct", "on the initial capital, " + months_note)
    add("Financial", "Average daily return", float(daily["return_pct"].mean()), "pct",
        f"mean over all {len(daily)} sessions in the period, including days without trades")

    add("Trading", "Period", f"{sessions[0]} -> {sessions[-1]}", "text")
    add("Trading", "Trading days (sessions)", len(daily), "count")
    untradable = int((~daily["tradable"]).sum())
    add("Trading", "Sessions skipped (incomplete data)", untradable, "count",
        "no bar at/after the flatten time" if untradable else "")
    add("Trading", "Completed trades", n_trades, "count", "a reversal closes one trade and opens "
        "another")
    add("Trading", "Trades per month", per_month(n_trades, len(daily)), "rate",
        f"completed trades per {SESSIONS_PER_MONTH:.0f} sessions")
    fills = int((result.orders["status"] == "filled").sum())
    add("Trading", "Executions (filled orders)", fills, "count",
        "entries + exits; a reversal is one exit and one entry at the same open")
    if (trades["direction"] == "short").any():
        longs = trades[trades["direction"] == "long"]["net_pnl"]
        shorts = trades[trades["direction"] == "short"]["net_pnl"]
        add("Trading", "Long trades", len(longs), "count", f"net R$ {longs.sum():,.2f}")
        add("Trading", "Short trades", len(shorts), "count", f"net R$ {shorts.sum():,.2f}")
        add("Trading", "Net P&L long", float(longs.sum()), "BRL", "after costs")
        add("Trading", "Net P&L short", float(shorts.sum()), "BRL", "after costs")
    add("Trading", "Winning trades", len(wins), "count", "net P&L > 0")
    breakeven = n_trades - len(wins) - len(losses)
    add("Trading", "Losing trades", len(losses), "count",
        "net P&L < 0" + (f"; {breakeven} breakeven trades" if breakeven else ""))
    add("Trading", "Win rate", len(wins) / n_trades if n_trades else None, "pct",
        "" if n_trades else none_if_empty)
    add("Trading", "Average winning trade", float(wins.mean()) if len(wins) else None, "BRL",
        "" if len(wins) else "no winning trades")
    add("Trading", "Average losing trade", float(losses.mean()) if len(losses) else None, "BRL",
        "" if len(losses) else "no losing trades")
    add("Trading", "Average net P&L per trade", float(net.mean()) if n_trades else None, "BRL",
        "expectancy per trade, after costs" if n_trades else none_if_empty)
    payoff_note = ("mean win / |mean loss|" if len(wins) and len(losses)
                   else "needs winning and losing trades")
    add("Trading", "Payoff ratio",
        float(wins.mean() / -losses.mean()) if len(wins) and len(losses) else None, "ratio",
        payoff_note)
    add("Trading", "Largest winning trade", float(wins.max()) if len(wins) else None, "BRL",
        "" if len(wins) else "no winning trades")
    add("Trading", "Largest losing trade", float(losses.min()) if len(losses) else None, "BRL",
        "" if len(losses) else "no losing trades")
    pf, pf_note = _profit_factor(wins, losses, n_trades)
    add("Trading", "Profit factor", pf, "ratio", pf_note)
    add("Trading", "Average trade duration", trades["duration"].mean() if n_trades else None,
        "duration", "entry fill to exit fill" if n_trades else none_if_empty)
    if n_trades:
        reasons = trades["exit_reason"].value_counts()
        add("Trading", "Exits by reason", ", ".join(f"{k} {v}" for k, v in reasons.items()),
            "text")
    if cfg.stop_loss_points is not None or cfg.take_profit_points is not None:
        add("Trading", "Ambiguous stop/target bars", int(trades["ambiguous_exit"].sum()), "count",
            "stop and target both inside one bar: the stop was assumed (worst case)")

    dd_brl, dd_pct = max_drawdown(p["equity"], initial)
    add("Risk", "Maximum drawdown", dd_brl, "BRL", "peak-to-trough on bar-close equity")
    add("Risk", "Maximum drawdown (%)", dd_pct, "pct", "relative to the running peak")
    ratio_base, ratio_text = ratio_returns(result, daily)
    sharpe, sharpe_note = sharpe_ratio(ratio_base, risk_free_rate)
    add("Risk", "Sharpe ratio", sharpe, "ratio",
        sharpe_note if sharpe is None else f"{ratio_text}; {sharpe_note}")
    sortino, sortino_note = sortino_ratio(ratio_base)
    add("Risk", "Sortino ratio", sortino, "ratio",
        sortino_note if sortino is None else f"{ratio_text}; {sortino_note}")
    calmar, calmar_note = calmar_ratio(annual, dd_pct)
    add("Risk", "Calmar ratio", calmar, "ratio", calmar_note)
    months = monthly_pnl(result)
    add("Risk", "Profitable months", float((months > 0).mean()), "pct",
        f"share of the {len(months)} months with data, months without trades included")
    active = daily[daily["trades"] > 0]
    add("Risk", "Profitable trading days",
        float((active["pnl"] > 0).mean()) if len(active) else None, "pct",
        f"share of the {len(active)} days with at least one trade" if len(active)
        else "no days with trades")
    add("Risk", "Time in market", float(p["in_position"].mean()), "pct",
        "share of bars ending with an open position")
    return pd.DataFrame(rows)


COMPACT_METRICS = {
    "Net P&L (after execution costs)": "net_pnl",
    "Gross P&L (before execution costs)": "gross_pnl",
    "Total transaction costs (fees)": "fees",
    "Total estimated slippage": "slippage",
    "Total return": "total_return",
    "Annualized return": "annual_return",
    "Net P&L per month": "pnl_per_month",
    "Return per month": "return_per_month",
    "Completed trades": "trades",
    "Trades per month": "trades_per_month",
    "Executions (filled orders)": "executions",
    "Win rate": "win_rate",
    "Profit factor": "profit_factor",
    "Payoff ratio": "payoff",
    "Average net P&L per trade": "expectancy",
    "Average trade duration": "avg_duration_min",
    "Net P&L long": "net_long",
    "Net P&L short": "net_short",
    "Ambiguous stop/target bars": "ambiguous_exits",
    "Maximum drawdown": "max_drawdown",
    "Maximum drawdown (%)": "max_drawdown_pct",
    "Sharpe ratio": "sharpe",
    "Sortino ratio": "sortino",
    "Calmar ratio": "calmar",
    "Profitable months": "profitable_months",
    "Trading days (sessions)": "sessions",
    "Time in market": "time_in_market",
}


def compact_metrics(result: BacktestResult, summary: pd.DataFrame | None = None) -> dict:
    """The summary as one flat dict (for comparison tables); undefined values are None."""
    summary = summarize(result) if summary is None else summary
    values = dict(zip(summary["metric"], summary["value"], strict=True))
    out = {key: values.get(metric) for metric, key in COMPACT_METRICS.items()}
    if out["net_long"] is None and len(result.trades):  # long-only runs
        out["net_long"] = float(result.trades["net_pnl"].sum())
        out["net_short"] = 0.0
    if out["avg_duration_min"] is not None:
        out["avg_duration_min"] = pd.Timedelta(out["avg_duration_min"]).total_seconds() / 60
    return out


def _profit_factor(wins: pd.Series, losses: pd.Series, n_trades: int):
    if n_trades == 0:
        return None, "no completed trades"
    if len(losses) == 0:
        if len(wins) == 0:
            return None, "all trades broke even"
        return math.inf, "no losing trades (infinite)"
    return float(wins.sum() / -losses.sum()), "sum of wins / |sum of losses|"
