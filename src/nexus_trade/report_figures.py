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
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from nexus_trade.metrics import daily_performance, drawdown, gains_losses  # noqa: E402
from nexus_trade.visualization import price_overlays  # noqa: E402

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
    step = max(1, len(labels) // 12)
    ax.set_xticks(list(pos)[::step], labels[::step], rotation=45 if step > 1 else 0)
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
    has_rsi = "rsi" in indicators.columns
    if has_rsi:
        fig, (ax, ax_rsi) = plt.subplots(2, 1, figsize=(9.0, 5.0), sharex=True,
                                         height_ratios=[3, 1], layout="constrained")
        ax.set_title(title)
        ax.set_ylabel("price")
    else:
        fig, ax = _figure(title, "price")
    bars = data[data["session"] == session]
    ax.plot(bars.index, bars["close"], color=INK_2, linewidth=1.5, label="close")
    plain = iter([BLUE, ORANGE, INK])
    for col in price_overlays(indicators):
        band = any(word in col for word in ("upper", "lower", "high", "low"))
        ax.plot(bars.index, indicators.loc[bars.index, col], linewidth=1.5,
                color=ORANGE if band else next(plain, INK), linestyle="--" if band else "-",
                label=col)
    t = trades[trades["session"] == session]
    for name, marker, color in (("long", "^", BLUE), ("short", "v", RED)):
        e = t[t["direction"] == name]
        if e.empty:
            continue
        ax.scatter(e["entry_time"], e["entry_price"], marker=marker, s=60, color=color,
                   edgecolor=INK, linewidth=0.6, zorder=3, label=f"entry {name}")
    ax.scatter(t["exit_time"], t["exit_price"], marker="x", s=50, color=INK, zorder=3,
               label="exit")
    _money_axis(ax)
    ax.legend(loc="best", ncols=3, fontsize=8)
    if has_rsi:
        ax_rsi.plot(bars.index, indicators.loc[bars.index, "rsi"], color=BLUE, linewidth=1.5)
        for level in (30, 50, 70):
            ax_rsi.axhline(level, color=INK_2, linewidth=0.8, linestyle=":")
        ax_rsi.set_ylim(0, 100)
        ax_rsi.set_ylabel("RSI")
        ax = ax_rsi
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%H:%M", tz=bars.index.tz))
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
        "gains_losses": gains_losses_chart(
            {"All trades": gains_losses(result.trades, daily.index)},
            "Gains and losses per month (before tax)", directory / "gains_losses.png"),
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


# --------------------------------------------------------------------------- study charts
# Categorical slots in fixed order (validated order of the reference palette): a strategy keeps
# its colour in every chart. Diverging scale for signed values: blue (gain) <-> red (loss) with
# a neutral grey midpoint.
SERIES = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]
MIDPOINT = "#efefef"
SKIPPED = "#d9d9d9"
DIVERGING = matplotlib.colors.LinearSegmentedColormap.from_list(
    "loss_gain", [RED, MIDPOINT, BLUE])


def _diverging_norm(*frames: pd.DataFrame) -> matplotlib.colors.Normalize:
    """Symmetric scale around zero covering every finite value of ``frames``."""
    finite = np.concatenate([np.asarray(f, dtype=float).ravel() for f in frames])
    finite = finite[np.isfinite(finite)]
    limit = float(np.abs(finite).max()) if finite.size else 1.0
    limit = limit or 1.0
    return matplotlib.colors.TwoSlopeNorm(vmin=-limit, vcenter=0.0, vmax=limit)


def _value_text(value: float, metric: str) -> str:
    if metric in ("net_pnl", "gross_pnl", "max_drawdown", "expectancy"):
        return f"{value / 1000:.1f}k" if abs(value) >= 1000 else f"{value:.0f}"
    return f"{value:.2f}"


def _cells(ax, grid: np.ndarray, norm):
    """Colour cells with a 2px white gap between them; NaN cells stay blank."""
    rows, cols = grid.shape
    return ax.pcolormesh(np.arange(cols + 1) - 0.5, np.arange(rows + 1) - 0.5,
                         np.ma.masked_invalid(grid), cmap=DIVERGING, norm=norm,
                         edgecolors="white", linewidth=2)


def heatmap_chart(panels: dict[str, tuple[pd.DataFrame, pd.DataFrame]], title: str,
                  metric: str, metric_label: str, path, xlabel: str = "long window (bars)",
                  ylabel: str = "short window (bars)"):
    """Side-by-side heatmaps sharing one diverging colour scale centred on zero.

    ``panels``: panel title -> (values, status) from ``research.heatmap_table``. Skipped or
    invalid configurations are grey and labelled; untested pairs stay blank.
    """
    norm = _diverging_norm(*[v for v, _ in panels.values()])
    width = 4.6 * len(panels) + 1.2
    fig, axes = plt.subplots(1, len(panels), figsize=(width, 4.4), layout="constrained",
                             squeeze=False)
    image = None
    for ax, (name, (values, status)) in zip(axes[0], panels.items(), strict=True):
        ax.grid(False)
        ax.set_title(name, fontsize=10)
        grid = values.to_numpy(dtype=float)
        image = _cells(ax, grid, norm)
        for r, c in np.ndindex(grid.shape):
            state = status.iat[r, c]
            if isinstance(state, str) and state not in ("ok", "ok_no_trades"):
                ax.add_patch(matplotlib.patches.Rectangle(
                    (c - 0.5, r - 0.5), 1, 1, facecolor=SKIPPED, hatch="///",
                    edgecolor="white", linewidth=0))
                ax.text(c, r, "skip" if state == "skipped" else state[:4], ha="center",
                        va="center", fontsize=6.5, color=INK_2)
            elif not np.isnan(grid[r, c]):
                ax.text(c, r, _value_text(grid[r, c], metric), ha="center", va="center",
                        fontsize=6.5, color=INK)
        ax.set_xticks(range(len(values.columns)), [f"{v:g}" for v in values.columns])
        ax.set_yticks(range(len(values.index)), [f"{v:g}" for v in values.index])
        ax.set_xlabel(xlabel)
        ax.set_ylabel(ylabel)
        for side in ("top", "right", "left", "bottom"):
            ax.spines[side].set_visible(False)
    fig.suptitle(title, x=0.01, ha="left", fontweight="bold", fontsize=11)
    bar = fig.colorbar(image, ax=axes[0].tolist(), shrink=0.85)
    bar.set_label(metric_label)
    bar.outline.set_visible(False)
    return _save(fig, Path(path))


def equity_comparison_chart(equity: dict[str, pd.Series], colors: dict[str, str],
                            initial: float, title: str, path):
    """Session-close equity of several strategies on one axis (same capital and costs)."""
    fig, ax = _figure(title, "BRL", height=4.2)
    ax.axhline(initial, color=INK_2, linewidth=1, linestyle="--")
    ends = []
    for name, series in equity.items():
        x = _session_dates(series.index)
        ax.plot(x, series.to_numpy(), color=colors[name], linewidth=1.6, label=name)
        ends.append((float(series.iloc[-1]), name, x[-1]))
    # Direct labels at the line ends, pushed apart on the axis scale so they never overlap;
    # the x axis is extended to the right to make room for them.
    low, high = ax.get_ylim()
    gap = (high - low) * 0.05
    start = min(_session_dates(s.index)[0] for s in equity.values())
    end = max(e[2] for e in ends)
    pad = (end - start) * 0.01
    last_y = None
    for y, name, x_end in sorted(ends):
        y_text = y if last_y is None else max(y, last_y + gap)
        ax.text(x_end + pad, y_text, f"{name}  R$ {y:,.0f}", va="center", fontsize=8,
                color=INK)
        last_y = y_text
    ax.set_xlim(right=end + (end - start) * 0.27)
    locator = mdates.AutoDateLocator(minticks=3, maxticks=8)
    ax.xaxis.set_major_locator(locator)
    ax.xaxis.set_major_formatter(mdates.ConciseDateFormatter(locator))
    ax.legend(loc="upper left", ncols=4, fontsize=8)
    _money_axis(ax)
    return _save(fig, Path(path))


def monthly_matrix_chart(matrix: pd.DataFrame, title: str, path):
    """Rows = strategies, columns = months, colour = net P&L (diverging), value printed."""
    height = 0.42 * len(matrix.index) + 1.6
    fig, ax = plt.subplots(figsize=(max(9.0, 0.32 * len(matrix.columns) + 2.5), height),
                           layout="constrained")
    ax.grid(False)
    grid = matrix.to_numpy(dtype=float)
    image = _cells(ax, grid, _diverging_norm(matrix))
    ax.invert_yaxis()
    ax.set_yticks(range(len(matrix.index)), list(matrix.index))
    if len(matrix.columns) <= 18:
        for r, c in np.ndindex(grid.shape):
            if not np.isnan(grid[r, c]):
                ax.text(c, r, _value_text(grid[r, c], "net_pnl"), ha="center", va="center",
                        fontsize=7, color=INK)
    step = max(1, len(matrix.columns) // 18)
    ax.set_xticks(range(0, len(matrix.columns), step),
                  [str(c) for c in matrix.columns[::step]], rotation=45, ha="right")
    for side in ("top", "right", "left", "bottom"):
        ax.spines[side].set_visible(False)
    ax.set_title(title)
    bar = fig.colorbar(image, ax=ax, shrink=0.9)
    bar.set_label("net P&L per month (BRL)")
    bar.outline.set_visible(False)
    return _save(fig, Path(path))


def long_short_chart(table: pd.DataFrame, title: str, path):
    """Net P&L of long and short trades per strategy (grouped horizontal bars)."""
    fig, ax = _figure(title, "", height=0.5 * len(table) + 1.5)
    pos = np.arange(len(table))
    height = 0.38
    ax.barh(pos - height / 2 - 0.01, table["net_long"], height, color=BLUE, label="long trades")
    ax.barh(pos + height / 2 + 0.01, table["net_short"], height, color=ORANGE,
            label="short trades")
    ax.axvline(0, color=INK_2, linewidth=1)
    ax.set_yticks(pos, list(table.index))
    ax.invert_yaxis()
    ax.grid(axis="y", visible=False)
    ax.set_xlabel("net P&L after costs (BRL)")
    ax.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:,.0f}"))
    ax.legend(loc="lower right")
    return _save(fig, Path(path))


def sensitivity_chart(table: pd.DataFrame, colors: dict[str, str], xlabel: str, title: str,
                      path):
    """One line per configuration: net P&L against a cost or risk setting (columns = x)."""
    fig, ax = _figure(title, "net P&L (BRL)", width=10.5)
    for name, row in table.iterrows():
        ax.plot(list(table.columns), row.to_numpy(dtype=float), marker="o", markersize=5,
                color=colors.get(name, INK), label=name)
    ax.axhline(0, color=INK_2, linewidth=1)
    ax.set_xlabel(xlabel)
    ax.set_xticks(list(table.columns))
    _money_axis(ax)
    ax.legend(loc="center left", bbox_to_anchor=(1.01, 0.5), fontsize=8)
    return _save(fig, Path(path))


def period_chart(table: pd.DataFrame, names: tuple[str, str], title: str, xlabel: str, path,
                 percent: bool = True):
    """Two periods side by side per configuration (grouped horizontal bars); ``table`` has one
    row per configuration (index = label) and one column per period name."""
    fig, ax = _figure(title, "", height=0.5 * len(table) + 1.6)
    pos = np.arange(len(table))
    height = 0.38
    for k, (name, color) in enumerate(zip(names, (BLUE, ORANGE), strict=True)):
        offset = (k - 0.5) * (height + 0.02)
        ax.barh(pos + offset, table[name].fillna(0.0), height, color=color, label=name)
    ax.axvline(0, color=INK_2, linewidth=1)
    ax.set_yticks(pos, list(table.index))
    ax.invert_yaxis()
    ax.grid(axis="y", visible=False)
    ax.set_xlabel(xlabel)
    fmt = (lambda v, _: f"{v:.1%}") if percent else (lambda v, _: f"{v:,.0f}")
    ax.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(fmt))
    ax.legend(loc="lower right")
    return _save(fig, Path(path))


# --------------------------------------------------------------------------- robustness charts


def forest_chart(table: pd.DataFrame, title: str, xlabel: str, path, colors=None):
    """Point estimates with interval whiskers, one row per item (index = label); columns
    ``point``, ``lo``, ``hi``. A zero line marks 'no effect'."""
    fig, ax = _figure(title, "", height=0.36 * len(table) + 1.4)
    pos = np.arange(len(table))
    for k, (name, row) in enumerate(table.iterrows()):
        color = (colors or {}).get(name, BLUE)
        ax.plot([row["lo"], row["hi"]], [k, k], color=color, linewidth=2,
                solid_capstyle="round")
        ax.plot([row["point"]], [k], "o", color=color, markersize=8,
                markeredgecolor="white", markeredgewidth=2)
    ax.axvline(0, color=INK_2, linewidth=1)
    ax.set_yticks(pos, list(table.index))
    ax.invert_yaxis()
    ax.grid(axis="y", visible=False)
    ax.set_xlabel(xlabel)
    ax.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:,.0f}"))
    return _save(fig, Path(path))


def matrix_chart(values: pd.DataFrame, title: str, colorbar_label: str, path,
                 text: pd.DataFrame | None = None, muted: pd.DataFrame | None = None,
                 fmt=lambda v: f"{v:,.0f}", xlabel: str = "", ylabel: str = ""):
    """Annotated diverging matrix (signed values, centred on zero); ``muted`` cells (True) are
    drawn grey and hatched (e.g. too few observations to be evidence)."""
    grid = values.to_numpy(dtype=float)
    fig, ax = plt.subplots(figsize=(max(5.5, 0.9 * grid.shape[1] + 3.2),
                                    0.42 * grid.shape[0] + 1.8), layout="constrained")
    ax.grid(False)
    image = _cells(ax, grid, _diverging_norm(values))
    ax.invert_yaxis()
    for r, c in np.ndindex(grid.shape):
        if muted is not None and bool(muted.iat[r, c]):
            ax.add_patch(matplotlib.patches.Rectangle(
                (c - 0.5, r - 0.5), 1, 1, facecolor=SKIPPED, hatch="///", edgecolor="white",
                linewidth=0))
        label = text.iat[r, c] if text is not None else (
            "" if np.isnan(grid[r, c]) else fmt(grid[r, c]))
        ax.text(c, r, label, ha="center", va="center", fontsize=7, color=INK)
    ax.set_xticks(range(grid.shape[1]), [str(c) for c in values.columns], rotation=30,
                  ha="right")
    ax.set_yticks(range(grid.shape[0]), [str(i) for i in values.index])
    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    for side in ("top", "right", "left", "bottom"):
        ax.spines[side].set_visible(False)
    ax.set_title(title)
    bar = fig.colorbar(image, ax=ax, shrink=0.85)
    bar.set_label(colorbar_label)
    bar.outline.set_visible(False)
    return _save(fig, Path(path))


def cumulative_chart(series: dict[str, pd.Series], colors: dict[str, str], title: str, path,
                     boundaries=(), ylabel: str = "cumulative net P&L (BRL)"):
    """Cumulative daily P&L lines, direct-labelled at their ends; dashed fold boundaries."""
    fig, ax = _figure(title, ylabel, height=4.2)
    ends = []
    for name, s in series.items():
        x = _session_dates(s.index)
        y = s.cumsum().to_numpy()
        ax.plot(x, y, color=colors.get(name, INK), linewidth=1.6, label=name)
        ends.append((float(y[-1]) if len(y) else 0.0, name, x[-1] if len(x) else None))
    for b in boundaries:
        ax.axvline(pd.Timestamp(b), color=INK_2, linewidth=1, linestyle="--")
    ax.axhline(0, color=INK_2, linewidth=1)
    low, high = ax.get_ylim()
    gap = (high - low) * 0.05
    last = None
    xs = [e[2] for e in ends if e[2] is not None]
    if xs:
        start = min(_session_dates(s.index)[0] for s in series.values() if len(s))
        end = max(xs)
        for y, name, x_end in sorted(ends):
            y_text = y if last is None else max(y, last + gap)
            ax.text(x_end + (end - start) * 0.01, y_text, f"{name}  {y:,.0f}", va="center",
                    fontsize=8, color=INK)
            last = y_text
        ax.set_xlim(right=end + (end - start) * 0.3)
    locator = mdates.AutoDateLocator(minticks=3, maxticks=8)
    ax.xaxis.set_major_locator(locator)
    ax.xaxis.set_major_formatter(mdates.ConciseDateFormatter(locator))
    _money_axis(ax)  # lines are named at their ends: no legend
    return _save(fig, Path(path))


def histogram_chart(values, title: str, xlabel: str, path, marker: float | None = 0.0):
    fig, ax = _figure(title, "splits", height=3.2)
    ax.hist(np.asarray(values, dtype=float), bins=40, color=BLUE, edgecolor="white",
            linewidth=1)
    if marker is not None:
        ax.axvline(marker, color=RED, linewidth=1.5)
    ax.set_xlabel(xlabel)
    return _save(fig, Path(path))


def gains_losses_chart(panels: dict[str, pd.DataFrame], title: str, path, by: str = "month",
                       split=None):
    """Winning trades above zero, losing trades below, and a line joining the net results.

    ``panels``: name -> table from ``metrics.gains_losses``, stacked on one money scale. ``by``
    only names the periods in the text (use "period" for a custom grouping). ``split``: first
    date of the test period; a dashed line marks it and the totals are given for each side.
    """
    starts = pd.concat([t["start"] for t in panels.values()])
    starts = starts[~starts.index.duplicated()].sort_values()
    x = np.arange(len(starts))
    cut = None if split is None else int((starts < split).sum()) - 0.5
    fig, axes = plt.subplots(len(panels), 1, figsize=(12.5, 2.9 * len(panels) + 0.9),
                             sharex=True, sharey=True, layout="constrained", squeeze=False)
    for ax, (name, table) in zip(axes[:, 0], panels.items(), strict=True):
        at = starts.index.get_indexer(table.index)
        ax.bar(at, table["gains"], 0.78, color=BLUE, label="winning trades")
        ax.bar(at, table["losses"], 0.78, color=RED, label="losing trades")
        ax.plot(at, table["net"], color="white", linewidth=3.6, zorder=3)  # halo over the bars
        ax.plot(at, table["net"], color=INK, linewidth=1.5, marker="o", markersize=4.5,
                markeredgecolor="white", markeredgewidth=0.8, zorder=4, label="net result")
        ax.axhline(0, color=INK_2, linewidth=1)
        total = f"{table['net'].sum():+,.0f}"
        if cut is not None:
            before = table["start"] < split
            total = (f"{table.loc[before, 'net'].sum():+,.0f} before the dashed line, "
                     f"{table.loc[~before, 'net'].sum():+,.0f} after")
            ax.axvline(cut, color=INK_2, linewidth=1.2, linestyle=(0, (4, 3)))
        ax.set_title(f"{name}: {total}; {(table['net'] > 0).sum()} of {len(table)} {by}s positive",
                     fontsize=10)
        ax.set_ylabel("R$")
        ax.grid(axis="x", visible=False)
        ax.set_axisbelow(True)
        _money_axis(ax)
    step = int(np.ceil(len(x) / 20))
    axes[-1, 0].set_xticks(x[::step], starts.index[::step],
                           rotation=45 if len(x) > 12 else 0)
    axes[-1, 0].set_xlim(-0.7, len(x) - 0.3)
    handles, labels = axes[0, 0].get_legend_handles_labels()
    order = [labels.index(n) for n in ("winning trades", "losing trades", "net result")]
    fig.legend([handles[i] for i in order], [labels[i] for i in order],
               loc="outside lower center", ncols=3)
    fig.suptitle(title, x=0.005, ha="left", fontsize=11, fontweight="bold")
    return _save(fig, Path(path))


def paper_chart(plan: dict, items, path):
    """Paper-trading progress: one panel per strategy on a common scale, with the range expected
    from past results and the level at which the strategy stops."""
    review = plan["review_sessions"]
    longest = max((len(p.net) for p in items), default=0)
    right = min(max(review, int(longest * 1.1)), plan["strategies"][0]["expected"]["sessions"][-1])
    fig, axes = plt.subplots(1, len(items), figsize=(11, 3.9), sharey=True, layout="constrained",
                             squeeze=False)
    for ax, p, s in zip(axes[0], items, plan["strategies"], strict=True):
        e = s["expected"]
        x = np.arange(right + 1)
        lo, hi = (np.interp(x, e["sessions"], e[k]) for k in ("lo", "hi"))
        ax.fill_between(x, lo, hi, color=BLUE, alpha=0.13, linewidth=0,
                        label="95% range from past results")
        total = np.r_[0.0, p.net.cumsum().to_numpy()]
        n = len(total) - 1
        floor = np.maximum.accumulate(total) - p.limit
        ax.plot(np.r_[np.arange(n + 1), right], np.r_[floor, floor[-1]], color=RED, linewidth=1.5,
                linestyle="--", label="stop level")
        ax.plot(np.arange(n + 1), total, color=BLUE, linewidth=2, label="paper result")
        ax.plot([n], [total[-1]], "o", color=BLUE, markersize=7, markeredgecolor="white",
                markeredgewidth=1.5)
        ax.axhline(0, color=INK_2, linewidth=1)
        ax.set_title(f"{p.name}: {total[-1]:+,.0f}")
        ax.set_xlabel("sessions since the start")
        ax.set_xlim(0, right)
        _money_axis(ax)
    axes[0][0].set_ylabel("cumulative result, R$")
    handles, labels = axes[0][0].get_legend_handles_labels()
    fig.legend(handles[::-1], labels[::-1], loc="outside lower center", ncols=3)
    return _save(fig, Path(path))
