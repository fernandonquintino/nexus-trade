"""Interactive Plotly charts and readable tables for backtest results.

Pure presentation: every number shown here is computed in ``backtest`` or ``metrics``.
"""

import math

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from nexus_trade.backtest import BacktestResult
from nexus_trade.metrics import drawdown

GREEN, RED, BLUE, GREY, ORANGE = "#2ca02c", "#d62728", "#1f77b4", "#7f7f7f", "#ff7f0e"
BRL_HOVER = "R$ %{y:,.2f}"
_LAYOUT = {"template": "plotly_white", "hovermode": "x unified", "height": 420,
           "margin": {"l": 60, "r": 30, "t": 60, "b": 40}}


def _rangebreaks(index: pd.DatetimeIndex) -> list[dict]:
    """Hide weekends, nights and weekdays without data so intraday charts stay compact."""
    breaks = [{"bounds": ["sat", "mon"]}]
    if len(index) == 0:
        return breaks
    first_hour = math.floor(min(index.hour + index.minute / 60))
    last_hour = math.ceil(max(index.hour + index.minute / 60) + 1 / 60)
    breaks.append({"bounds": [last_hour, first_hour], "pattern": "hour"})
    days = pd.Index(index.normalize().tz_localize(None).unique())
    weekdays = pd.bdate_range(days.min(), days.max())
    missing = weekdays.difference(days)
    if len(missing):
        breaks.append({"values": [d.strftime("%Y-%m-%d") for d in missing]})
    return breaks


def _time_layout(fig: go.Figure, index: pd.DatetimeIndex, title: str, ytitle: str) -> go.Figure:
    fig.update_layout(title=title, yaxis_title=ytitle, xaxis_title="Date (America/Sao_Paulo)",
                      **_LAYOUT)
    fig.update_xaxes(rangebreaks=_rangebreaks(index))
    return fig


# --------------------------------------------------------------------------- portfolio


def plot_equity(result: BacktestResult) -> go.Figure:
    p = result.portfolio
    fig = go.Figure(go.Scatter(x=p.index, y=p["equity"], name="Equity", line={"color": BLUE},
                               hovertemplate=BRL_HOVER))
    fig.add_hline(y=result.config.initial_capital, line_dash="dash", line_color=GREY,
                  annotation_text="Initial capital", annotation_position="bottom right")
    return _time_layout(fig, p.index, "Portfolio equity (mark-to-market at bar close)",
                        "Portfolio value (BRL)")


def plot_cumulative_return(result: BacktestResult) -> go.Figure:
    p = result.portfolio
    cum = p["equity"] / result.config.initial_capital - 1
    fig = go.Figure(go.Scatter(x=p.index, y=cum, name="Cumulative return",
                               line={"color": BLUE}, hovertemplate="%{y:.2%}"))
    fig.add_hline(y=0, line_color=GREY, line_width=1)
    fig.update_yaxes(tickformat=".1%")
    return _time_layout(fig, p.index, "Cumulative return (net of costs)", "Return")


def plot_drawdown(result: BacktestResult) -> go.Figure:
    p = result.portfolio
    dd = drawdown(p["equity"], result.config.initial_capital)
    fig = go.Figure(go.Scatter(
        x=p.index, y=dd["drawdown_pct"], fill="tozeroy", name="Drawdown",
        line={"color": RED}, customdata=dd["drawdown"],
        hovertemplate="%{y:.2%} (R$ %{customdata:,.2f})",
    ))
    fig.update_yaxes(tickformat=".1%")
    return _time_layout(fig, p.index, "Drawdown from running equity peak", "Drawdown")


def plot_daily_pnl(daily: pd.DataFrame) -> go.Figure:
    colors = [GREEN if v > 0 else RED if v < 0 else GREY for v in daily["pnl"]]
    fig = go.Figure(go.Bar(
        x=[str(d) for d in daily.index], y=daily["pnl"], marker_color=colors, name="Daily P&L",
        customdata=daily["trades"], hovertemplate="R$ %{y:,.2f}<br>%{customdata} trade(s)",
    ))
    fig.update_layout(title="Daily net P&L (BRL)", xaxis_title="Session",
                      yaxis_title="Net P&L (BRL)", **_LAYOUT)
    fig.update_xaxes(type="category")
    return fig


def plot_trade_returns(trades: pd.DataFrame) -> go.Figure:
    fig = go.Figure()
    fig.update_layout(title="Distribution of trade returns (net of costs)",
                      xaxis_title="Net return per trade (%)", yaxis_title="Number of trades",
                      **{**_LAYOUT, "hovermode": "closest"})
    if trades.empty:
        fig.add_annotation(text="No completed trades", showarrow=False, x=0.5, y=0.5,
                           xref="paper", yref="paper", font={"size": 16})
        return fig
    returns = trades["return_pct"] * 100
    fig.add_trace(go.Histogram(x=returns, nbinsx=min(40, max(10, len(returns) // 2)),
                               marker_color=BLUE, name="Trades"))
    fig.add_vline(x=0, line_color=GREY)
    fig.add_vline(x=returns.mean(), line_dash="dash", line_color=ORANGE,
                  annotation_text=f"mean {returns.mean():.3f}%")
    return fig


def plot_costs(result: BacktestResult) -> go.Figure:
    p = result.portfolio
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=p.index, y=p["cum_fees"], name="Fees", line={"color": ORANGE},
                             hovertemplate=BRL_HOVER))
    fig.add_trace(go.Scatter(x=p.index, y=p["cum_slippage"], name="Slippage (estimated)",
                             line={"color": RED}, hovertemplate=BRL_HOVER))
    fig.add_trace(go.Scatter(x=p.index, y=p["cum_fees"] + p["cum_slippage"], name="Total",
                             line={"color": GREY, "dash": "dot"}, hovertemplate=BRL_HOVER))
    return _time_layout(fig, p.index, "Cumulative execution costs", "Cost (BRL)")


# --------------------------------------------------------------------------- prices

# Indicator columns that are not on the price scale (never drawn on the price axis).
NON_PRICE_COLUMNS = {"signal", "target", "rsi", "gap_points", "oil_change_pct", "index_change_pct",
                     "oil_gap_pct", "fair_gap_sd", "stop_points", "target_points"}


def price_overlays(indicators: pd.DataFrame) -> list[str]:
    """Numeric indicator columns on the price scale (moving averages, bands, ranges)."""
    return [c for c in indicators.columns
            if c not in NON_PRICE_COLUMNS and pd.api.types.is_float_dtype(indicators[c])]


def _signal_events(indicators: pd.DataFrame) -> pd.Series:
    """+1 / -1 / 0 (exit) at bars where the strategy asked for something, else NaN."""
    if "target" in indicators.columns:
        events = indicators["target"].astype(float)
    else:
        events = indicators["signal"].astype(float).replace(0, np.nan)
    for column in ("exit_long", "exit_short"):
        if column in indicators.columns:
            events = events.where(events.notna() | ~indicators[column], 0.0)
    return events


def plot_price(
    data: pd.DataFrame,
    indicators: pd.DataFrame | None = None,
    trades: pd.DataFrame | None = None,
    start=None,
    end=None,
    title: str | None = None,
) -> go.Figure:
    """Candlesticks + volume for sessions in [start, end] (default: the last session),
    with indicator lines, the strategy's signals and the trades' fills.

    Prices are in the data's own unit (BRL for stocks, index points for WIN). Signals are small
    hollow circles at the close of the bar that produced them; fills are drawn separately at
    their actual time and price: long entries green up-triangles, short entries red
    down-triangles, exits black crosses. An ``rsi`` column gets its own panel."""
    sessions = data["session"]
    start = pd.Timestamp(start).date() if start is not None else sessions.iloc[-1]
    end = pd.Timestamp(end).date() if end is not None else start
    window = (sessions >= start) & (sessions <= end)
    bars = data[window]
    if bars.empty:
        raise ValueError(f"no bars between {start} and {end}")

    has_rsi = indicators is not None and "rsi" in indicators.columns
    rows = 3 if has_rsi else 2
    fig = make_subplots(rows=rows, cols=1, shared_xaxes=True, vertical_spacing=0.03,
                        row_heights=[0.62, 0.22, 0.16] if has_rsi else [0.78, 0.22])
    fig.add_trace(go.Candlestick(x=bars.index, open=bars["open"], high=bars["high"],
                                 low=bars["low"], close=bars["close"], name="Price",
                                 increasing_line_color=GREEN, decreasing_line_color=RED),
                  row=1, col=1)
    if indicators is not None:
        lines = indicators.loc[window, price_overlays(indicators)]
        for color, col in zip([BLUE, ORANGE, "#9467bd", "#8c564b"], lines.columns, strict=False):
            fig.add_trace(go.Scatter(x=lines.index, y=lines[col], name=col, mode="lines",
                                     line={"color": color, "width": 1.5}), row=1, col=1)
        events = _signal_events(indicators.loc[window])
        for value, name, color in ((1, "Signal long", GREEN), (-1, "Signal short", RED),
                                   (0, "Signal exit", GREY)):
            at = events.index[events == value]
            if len(at):
                fig.add_trace(go.Scatter(
                    x=at, y=bars.loc[at, "close"], mode="markers", name=f"{name} (bar close)",
                    marker={"symbol": "circle-open", "size": 9, "color": color,
                            "line": {"width": 2}}), row=1, col=1)
        if has_rsi:
            fig.add_trace(go.Scatter(x=bars.index, y=indicators.loc[window, "rsi"], name="RSI",
                                     line={"color": BLUE, "width": 1.5}), row=2, col=1)
            for level in (30, 50, 70):
                fig.add_hline(y=level, line_dash="dot", line_color=GREY, row=2, col=1)
            fig.update_yaxes(title_text="RSI", range=[0, 100], row=2, col=1)
    if trades is not None and not trades.empty:
        t = trades[(trades["session"] >= start) & (trades["session"] <= end)]
        direction = t["direction"] if "direction" in t else pd.Series("long", index=t.index)
        for name, symbol, color in (("long", "triangle-up", GREEN),
                                    ("short", "triangle-down", RED)):
            e = t[direction == name]
            if e.empty:
                continue
            fig.add_trace(go.Scatter(
                x=e["entry_time"], y=e["entry_price"], mode="markers",
                name=f"Entry {name} (fill)",
                marker={"symbol": symbol, "size": 12, "color": color,
                        "line": {"color": "black", "width": 1}},
                customdata=e[["quantity"]],
                hovertemplate=f"Entry {name} %{{customdata[0]}} @ %{{y:,.2f}}",
            ), row=1, col=1)
        fig.add_trace(go.Scatter(
            x=t["exit_time"], y=t["exit_price"], mode="markers", name="Exit (fill)",
            marker={"symbol": "x", "size": 10, "color": "black"},
            customdata=t[["quantity", "net_pnl", "exit_reason"]],
            hovertemplate=("Exit %{customdata[0]} @ %{y:,.2f}<br>net R$ %{customdata[1]:,.2f}"
                           "<br>%{customdata[2]}"),
        ), row=1, col=1)
    fig.add_trace(go.Bar(x=bars.index, y=bars["volume"], name="Volume", marker_color=GREY,
                         showlegend=False), row=rows, col=1)
    period = f"{start}" if start == end else f"{start} -> {end}"
    fig.update_layout(title=title or f"Price, indicators and trades ({period})",
                      xaxis_rangeslider_visible=False, **{**_LAYOUT, "height": 600})
    fig.update_yaxes(title_text="Price", row=1, col=1)
    fig.update_yaxes(title_text="Volume", row=rows, col=1)
    fig.update_xaxes(rangebreaks=_rangebreaks(bars.index))
    fig.update_xaxes(title_text="Time (America/Sao_Paulo)", row=rows, col=1)
    return fig


# --------------------------------------------------------------------------- research

DIVERGING_SCALE = [[0.0, "#ec4647"], [0.5, "#efefef"], [1.0, "#257de0"]]


def plot_heatmap(values: pd.DataFrame, status: pd.DataFrame, title: str, value_label: str,
                 xlabel: str = "long window (bars)", ylabel: str = "short window (bars)"
                 ) -> go.Figure:
    """Two-parameter heatmap (from ``research.heatmap_table``): diverging scale centred on
    zero; skipped/invalid cells shown grey with their status; untested pairs blank."""
    z = values.to_numpy(dtype=float)
    limit = float(np.nanmax(np.abs(z))) if np.isfinite(z).any() else 1.0
    text = np.where(status.isin(["ok", "ok_no_trades"]).to_numpy(),
                    np.vectorize(lambda v: "" if np.isnan(v) else f"{v:,.2f}")(z),
                    status.fillna("").to_numpy())
    fig = go.Figure(go.Heatmap(
        z=z, x=[f"{c:g}" for c in values.columns], y=[f"{r:g}" for r in values.index],
        colorscale=DIVERGING_SCALE, zmin=-limit, zmax=limit, zmid=0, text=text,
        texttemplate="%{text}", xgap=2, ygap=2, colorbar={"title": value_label},
        hovertemplate=f"{ylabel} %{{y}}, {xlabel} %{{x}}<br>{value_label}: %{{z:,.2f}}"
                      "<br>%{text}<extra></extra>"))
    skipped = status.notna() & ~status.isin(["ok", "ok_no_trades"])
    if skipped.to_numpy().any():
        grey = np.where(skipped.to_numpy(), 1.0, np.nan)
        fig.add_trace(go.Heatmap(z=grey, x=[f"{c:g}" for c in values.columns],
                                 y=[f"{r:g}" for r in values.index], showscale=False,
                                 colorscale=[[0, "#d9d9d9"], [1, "#d9d9d9"]], xgap=2, ygap=2,
                                 text=text, texttemplate="%{text}", hoverinfo="skip"))
    fig.update_layout(title=title, xaxis_title=xlabel, yaxis_title=ylabel,
                      **{**_LAYOUT, "hovermode": "closest", "height": 480})
    fig.update_xaxes(type="category")
    fig.update_yaxes(type="category")
    return fig


def plot_equity_comparison(equity: dict[str, pd.Series], colors: dict[str, str] | None = None,
                           title: str = "Equity at session close") -> go.Figure:
    """Several strategies' session-close equity on one axis (same capital and costs)."""
    fig = go.Figure()
    for name, series in equity.items():
        fig.add_trace(go.Scatter(x=[str(d) for d in series.index], y=series, name=name,
                                 line={"width": 1.6, **({"color": colors[name]}
                                                        if colors and name in colors else {})},
                                 hovertemplate=BRL_HOVER))
    fig.update_layout(title=title, xaxis_title="Session", yaxis_title="Equity (BRL)",
                      **_LAYOUT)
    return fig


def plot_close_overview(data: pd.DataFrame, title: str = "Close price, all sessions") -> go.Figure:
    fig = go.Figure(go.Scatter(x=data.index, y=data["close"], name="Close",
                               line={"color": BLUE, "width": 1}, hovertemplate="R$ %{y:.2f}"))
    return _time_layout(fig, data.index, title, "Price (BRL)")


# --------------------------------------------------------------------------- tables


def _format_value(value, unit: str) -> str:
    if value is None:
        return "n/a"
    if isinstance(value, float) and math.isinf(value):
        return "∞"
    if unit == "BRL":
        return f"R$ {value:,.2f}"
    if unit == "pct":
        return f"{value:.2%}"
    if unit == "ratio":
        return f"{value:.2f}"
    if unit == "count":
        return f"{int(value):,}"
    if unit == "rate":
        return f"{value:,.1f}"
    if unit == "duration":
        total = int(pd.Timedelta(value).total_seconds())
        return f"{total // 3600}h {total % 3600 // 60:02d}m"
    return str(value)


def summary_table(summary: pd.DataFrame) -> pd.DataFrame:
    """Human-readable version of ``metrics.summarize`` output."""
    table = summary.copy()
    table["value"] = [_format_value(v, u) for v, u in zip(table["value"], table["unit"],
                                                            strict=True)]
    return table.drop(columns="unit").set_index(["section", "metric"])


def trades_table(trades: pd.DataFrame) -> pd.DataFrame:
    """Completed trades with rounded numbers and return in percent."""
    cols = ["direction", "entry_time", "exit_time", "quantity", "entry_price", "exit_price",
            "gross_pnl",
            "fees", "slippage_cost", "net_pnl", "return_pct", "duration", "exit_reason"]
    table = trades[cols].copy()
    table["entry_time"] = table["entry_time"].dt.strftime("%Y-%m-%d %H:%M")
    table["exit_time"] = table["exit_time"].dt.strftime("%Y-%m-%d %H:%M")
    table["return_pct"] = table["return_pct"] * 100
    table["duration"] = [_format_value(d, "duration") for d in table["duration"]]
    money = ["entry_price", "exit_price", "gross_pnl", "fees", "slippage_cost", "net_pnl"]
    table[money] = table[money].round(2)
    table["return_pct"] = table["return_pct"].round(3)
    table.index = pd.RangeIndex(1, len(table) + 1, name="trade")
    return table.rename(columns={"return_pct": "return_%"})
