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
    add("Financial", "Total return", (final - initial) / initial, "pct")
    add("Financial", "Average daily return", float(daily["return_pct"].mean()), "pct",
        f"mean over all {len(daily)} sessions in the period, including days without trades")

    add("Trading", "Period", f"{sessions[0]} -> {sessions[-1]}", "text")
    add("Trading", "Trading days (sessions)", len(daily), "count")
    untradable = int((~daily["tradable"]).sum())
    add("Trading", "Sessions skipped (incomplete data)", untradable, "count",
        "no bar at/after the flatten time" if untradable else "")
    add("Trading", "Completed trades", n_trades, "count")
    if (trades["direction"] == "short").any():
        longs = trades[trades["direction"] == "long"]["net_pnl"]
        shorts = trades[trades["direction"] == "short"]["net_pnl"]
        add("Trading", "Long trades", len(longs), "count", f"net R$ {longs.sum():,.2f}")
        add("Trading", "Short trades", len(shorts), "count", f"net R$ {shorts.sum():,.2f}")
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
        "" if n_trades else none_if_empty)
    add("Trading", "Largest winning trade", float(wins.max()) if len(wins) else None, "BRL",
        "" if len(wins) else "no winning trades")
    add("Trading", "Largest losing trade", float(losses.min()) if len(losses) else None, "BRL",
        "" if len(losses) else "no losing trades")
    pf, pf_note = _profit_factor(wins, losses, n_trades)
    add("Trading", "Profit factor", pf, "ratio", pf_note)
    add("Trading", "Average trade duration", trades["duration"].mean() if n_trades else None,
        "duration", "" if n_trades else none_if_empty)

    dd_brl, dd_pct = max_drawdown(p["equity"], initial)
    add("Risk", "Maximum drawdown", dd_brl, "BRL", "peak-to-trough on bar-close equity")
    add("Risk", "Maximum drawdown (%)", dd_pct, "pct", "relative to the running peak")
    sharpe, sharpe_note = sharpe_ratio(daily["return_pct"], risk_free_rate)
    add("Risk", "Sharpe ratio", sharpe, "ratio", sharpe_note)
    active = daily[daily["trades"] > 0]
    add("Risk", "Profitable trading days",
        float((active["pnl"] > 0).mean()) if len(active) else None, "pct",
        f"share of the {len(active)} days with at least one trade" if len(active)
        else "no days with trades")
    add("Risk", "Time in market", float(p["in_position"].mean()), "pct",
        "share of bars ending with an open position")
    return pd.DataFrame(rows)


def _profit_factor(wins: pd.Series, losses: pd.Series, n_trades: int):
    if n_trades == 0:
        return None, "no completed trades"
    if len(losses) == 0:
        if len(wins) == 0:
            return None, "all trades broke even"
        return math.inf, "no losing trades (infinite)"
    return float(wins.sum() / -losses.sum()), "sum of wins / |sum of losses|"
