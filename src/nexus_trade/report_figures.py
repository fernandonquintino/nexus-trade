"""Static PNG charts for Markdown reports (matplotlib, no browser needed).

Interactive Plotly charts stay in ``visualization`` for notebooks; these are the report's
portable images. Colors follow one fixed assignment: before tax = blue, after tax = orange;
gains = blue, losses = red (diverging pair); prices in neutral ink.
"""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

from nexus_trade.metrics import daily_performance, drawdown  # noqa: E402

BLUE, ORANGE, RED = "#257de0", "#f47230", "#ec4647"
INK, INK_2, GRID = "#191919", "#666666", "#e6e6e6"
PRE, POST = "before tax", "after tax"

plt.rcParams.update({
    "figure.dpi": 110, "savefig.dpi": 110, "font.size": 9,
    "axes.edgecolor": INK_2, "axes.labelcolor": INK, "axes.titlesize": 11,
    "axes.titleweight": "bold", "axes.titlelocation": "left", "axes.titlecolor": INK,
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.8,
    "xtick.color": INK_2, "ytick.color": INK_2, "legend.frameon": False,
    "lines.linewidth": 2,
})


def _figure(title: str, ylabel: str, width: float = 9.0, height: float = 3.6):
    fig, ax = plt.subplots(figsize=(width, height), layout="constrained")
    ax.set_title(title)
    ax.set_ylabel(ylabel)
    return fig, ax


def _money_axis(ax) -> None:
    ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:,.0f}"))


def _save(fig, path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, facecolor="white")
    plt.close(fig)
    return path


def _session_dates(index) -> pd.DatetimeIndex:
    return pd.to_datetime(pd.Index(index))


def equity_chart(daily: pd.DataFrame, equity_after_daily: pd.Series, initial: float, path):
    fig, ax = _figure("Equity at session close", "BRL")
    x = _session_dates(daily.index)
    ax.axhline(initial, color=INK_2, linewidth=1, linestyle="--")
    ax.plot(x, daily["end_equity"], color=BLUE, label=PRE)
    ax.plot(x, equity_after_daily.to_numpy(), color=ORANGE, label=POST)
    for series in (daily["end_equity"], equity_after_daily):
        ax.annotate(f"R$ {series.iloc[-1]:,.0f}", (x[-1], series.iloc[-1]), xytext=(4, 0),
                    textcoords="offset points", va="center", color=INK, fontsize=8)
    ax.legend(loc="upper left")
    _money_axis(ax)
    return _save(fig, path)


def drawdown_chart(daily: pd.DataFrame, equity_after_daily: pd.Series, initial: float, path):
    fig, ax = _figure("Drawdown from the running peak (session close)", "% of peak")
    x = _session_dates(daily.index)
    pre = drawdown(daily["end_equity"], initial)["drawdown_pct"] * 100
    post = drawdown(equity_after_daily, initial)["drawdown_pct"] * 100
    ax.fill_between(x, pre.to_numpy(), 0, color=BLUE, alpha=0.25, linewidth=0)
    ax.plot(x, pre.to_numpy(), color=BLUE, label=PRE)
    ax.plot(x, post.to_numpy(), color=ORANGE, label=POST)
    ax.legend(loc="lower left")
    return _save(fig, path)


def daily_pnl_chart(daily: pd.DataFrame, path):
    fig, ax = _figure("Net P&L per session (before tax)", "BRL")
    x = _session_dates(daily.index)
    colors = [BLUE if v >= 0 else RED for v in daily["pnl"]]
    ax.bar(x, daily["pnl"], color=colors, width=0.8, linewidth=0)
    ax.axhline(0, color=INK_2, linewidth=1)
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m-%d"))
    _money_axis(ax)
    return _save(fig, path)


def monthly_pnl_chart(monthly: pd.DataFrame, path):
    fig, ax = _figure("Net P&L per month", "BRL")
    labels = [str(m) for m in monthly.index]
    pos = range(len(labels))
    width = 0.38
    ax.bar([p - width / 2 - 0.01 for p in pos], monthly["net_pretax"], width, color=BLUE,
           label=PRE)
    ax.bar([p + width / 2 + 0.01 for p in pos], monthly["net_after_tax"], width, color=ORANGE,
           label=POST)
    ax.axhline(0, color=INK_2, linewidth=1)
    ax.set_xticks(list(pos), labels)
    ax.grid(axis="x", visible=False)
    ax.legend(loc="best")
    _money_axis(ax)
    return _save(fig, path)


def trade_pnl_chart(trades: pd.DataFrame, path):
    fig, ax = _figure("Distribution of net P&L per trade (before tax)", "trades")
    groups = [("long", BLUE), ("short", ORANGE)]
    present = [(n, c) for n, c in groups if (trades["direction"] == n).any()]
    data = [trades.loc[trades["direction"] == n, "net_pnl"] for n, _ in present]
    if data:
        ax.hist(data, bins=30, color=[c for _, c in present], label=[n for n, _ in present],
                stacked=True, edgecolor="white", linewidth=1)
    ax.axvline(0, color=INK_2, linewidth=1)
    ax.set_xlabel("net P&L per trade (BRL)")
    if len(present) > 1:
        ax.legend(loc="upper right")
    return _save(fig, path)


def costs_chart(daily: pd.DataFrame, path):
    fig, ax = _figure("Cumulative execution costs", "BRL")
    x = _session_dates(daily.index)
    ax.plot(x, daily["fees"].cumsum(), color=BLUE, label="fees (exchange + brokerage)")
    ax.plot(x, daily["slippage_cost"].cumsum(), color=ORANGE, label="slippage (estimated)")
    ax.legend(loc="upper left")
    _money_axis(ax)
    return _save(fig, path)


def session_chart(data: pd.DataFrame, indicators: pd.DataFrame, trades: pd.DataFrame,
                  session, title: str, path):
    fig, ax = _figure(title, "price")
    bars = data[data["session"] == session]
    ax.plot(bars.index, bars["close"], color=INK_2, linewidth=1.5, label="close")
    lines = [c for c in indicators.columns if c not in ("signal", "target")]
    for col, color in zip(lines, [BLUE, ORANGE], strict=False):
        ax.plot(bars.index, indicators.loc[bars.index, col], color=color, linewidth=1.5,
                label=col)
    t = trades[trades["session"] == session]
    for name, marker, color in (("long", "^", BLUE), ("short", "v", RED)):
        e = t[t["direction"] == name]
        ax.scatter(e["entry_time"], e["entry_price"], marker=marker, s=60, color=color,
                   edgecolor=INK, linewidth=0.6, zorder=3, label=f"entry {name}")
    ax.scatter(t["exit_time"], t["exit_price"], marker="x", s=50, color=INK, zorder=3,
               label="exit")
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%H:%M", tz=bars.index.tz))
    _money_axis(ax)
    ax.legend(loc="best", ncols=3, fontsize=8)
    return _save(fig, path)


def save_report_figures(result, signals: pd.DataFrame, data: pd.DataFrame,
                        equity_after: pd.Series, monthly: pd.DataFrame,
                        directory: Path) -> dict[str, Path]:
    """Write every report chart into ``directory``; returns {chart name: path}."""
    daily = daily_performance(result)
    after_daily = equity_after.groupby(result.portfolio["session"]).last()
    initial = result.config.initial_capital
    out = {
        "equity": equity_chart(daily, after_daily, initial, directory / "equity.png"),
        "drawdown": drawdown_chart(daily, after_daily, initial, directory / "drawdown.png"),
        "daily_pnl": daily_pnl_chart(daily, directory / "daily_pnl.png"),
        "monthly_pnl": monthly_pnl_chart(monthly, directory / "monthly_pnl.png"),
        "costs": costs_chart(daily, directory / "costs.png"),
    }
    trades = result.trades
    if len(trades):
        out["trade_pnl"] = trade_pnl_chart(trades, directory / "trade_pnl.png")
        worst = trades.loc[trades["net_pnl"].idxmin()]
        out["worst_session"] = session_chart(
            data, signals, trades, worst["session"],
            f"Session of the largest losing trade: {worst['session']} "
            f"(R$ {worst['net_pnl']:,.2f})", directory / "worst_session.png")
    return out
