"""Markdown summary of a research study (baseline comparison, grids, stage 2), with PNG charts.

Only derived results are written (metrics, equity of the simulated account, charts): no price
data. Every attempted configuration is counted, so the reader sees how many trials produced
the best-looking numbers.
"""

from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

import pandas as pd

from nexus_trade import report_figures as rf
from nexus_trade.experiment import DEFAULT_REPORT_DIR, _fmt, _git_version, _table
from nexus_trade.metrics import SESSIONS_PER_MONTH, monthly_pnl
from nexus_trade.research import (
    STRATEGY_ORDER,
    GridResult,
    SelectionRule,
    Split,
    StudyData,
    comparison_table,
    heatmap_table,
    period_comparison,
)

STRATEGY_LABELS = {
    "moving_average_crossover": "SMA crossover", "ema_crossover": "EMA crossover",
    "donchian_breakout": "Donchian breakout", "bollinger_reversion": "Bollinger reversion",
    "rsi_reversion": "RSI reversion", "opening_range_breakout": "Opening range breakout",
    "opening_gap_reversal": "Opening gap reversal",
}
STRATEGY_COLORS = {STRATEGY_LABELS[name]: rf.SERIES[k] for k, name in enumerate(STRATEGY_ORDER)}
METRIC_LABELS = {"net_pnl": "net P&L before tax (BRL)", "sharpe": "Sharpe ratio (annualized)"}
STATUS_TEXT = {"ok": "ran, with trades", "ok_no_trades": "ran, no trades",
               "skipped": "skipped (cannot trade in this data)", "invalid": "invalid parameters",
               "failed": "failed (error)", "duplicate": "duplicate (not re-run)"}


@dataclass
class StudySummary:
    title: str
    symbol: str
    data: dict[str, StudyData]  # timeframe -> loaded data
    splits: dict[str, Split]
    evaluated: Split
    baseline: GridResult
    grids: dict[str, GridResult]  # section title -> grid
    candidates: pd.DataFrame
    rule: SelectionRule
    stage2: dict[str, GridResult] = field(default_factory=dict)  # section title -> grid
    selection_file: Path | None = None
    assumptions: list[list[str]] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)
    # Holdout: section title -> (development results of the same configurations, holdout grid)
    holdout_split: Split | None = None
    holdout: dict[str, tuple[pd.DataFrame, GridResult]] = field(default_factory=dict)


def _label(row) -> str:
    return f"{STRATEGY_LABELS.get(row['strategy'], row['strategy'])} {row['timeframe']}"


def _metrics_table(table: pd.DataFrame, label_column: str = "slug",
                   extra: list[tuple[str, str, str]] = ()) -> str:
    cols = [*extra, ("trades", "Trades", "count"), ("net_pnl", "Net P&L", "BRL"),
            ("total_return", "Return", "pct"), ("pnl_per_month", "Per month", "BRL"),
            ("return_per_month", "% / month", "pct"),
            ("fees", "Fees", "BRL"), ("slippage", "Slippage", "BRL"),
            ("sharpe", "Sharpe", "ratio"), ("sortino", "Sortino", "ratio"),
            ("profit_factor", "Profit factor", "ratio"), ("win_rate", "Win rate", "pct"),
            ("payoff", "Payoff", "ratio"), ("expectancy", "Per trade", "BRL"),
            ("max_drawdown", "Max DD", "BRL"), ("profitable_months", "Months > 0", "pct"),
            ("net_long", "Long", "BRL"), ("net_short", "Short", "BRL")]
    rows = []
    for _, r in table.iterrows():
        status = r["status"]
        if status in ("ok", "ok_no_trades"):
            rows.append([f"`{r[label_column]}`", r["timeframe"]]
                        + [_fmt(None if pd.isna(r[c]) else r[c], unit) for c, _, unit in cols])
        else:
            rows.append([f"`{r[label_column]}`", r["timeframe"],
                         f"{status}: {r['reason']}"] + [""] * (len(cols) - 1))
    return _table(["Configuration", "Bars"] + [h for _, h, _ in cols], rows)


def _status_table(results: pd.DataFrame) -> str:
    counts = results.groupby(["timeframe", "status"]).size().unstack(fill_value=0)
    rows = [[tf] + [str(counts.at[tf, s]) if s in counts.columns else "0"
                    for s in STATUS_TEXT] for tf in counts.index]
    return _table(["Bars"] + list(STATUS_TEXT.values()), rows)


def _skip_reasons(results: pd.DataFrame) -> list[str]:
    bad = results[~results["status"].isin(["ok", "ok_no_trades", "duplicate"])]
    if bad.empty:
        return []
    lines = []
    for (tf, status, reason), group in bad.groupby(["timeframe", "status", "reason"]):
        lines.append(f"- {tf}, {status} ({len(group)}): {reason} - e.g. "
                     + ", ".join(f"`{s}`" for s in group["slug"].head(3)))
    return lines


def _crossover_heatmaps(results: pd.DataFrame, strategy: str, directory: Path,
                        stem: str) -> list[tuple[str, Path]]:
    subset = results[results["strategy"] == strategy]
    out = []
    for tf in sorted(subset["timeframe"].unique()):
        for metric in ("net_pnl", "sharpe"):
            panels = {}
            for mode, reset in (("continuous (restart at rolls)", False),
                                ("restart every session", True)):
                values, status = heatmap_table(subset, metric, timeframe=tf,
                                               p_reset_each_session=reset)
                if not status.empty:
                    panels[mode] = (values, status)
            if not panels:
                continue
            title = (f"{STRATEGY_LABELS[strategy]}, {tf} bars: {METRIC_LABELS[metric]} by "
                     "window pair")
            path = rf.heatmap_chart(panels, title, metric, METRIC_LABELS[metric],
                                    directory / f"{stem}_{tf}_{metric}.png")
            out.append((title, path))
    return out


def _baseline_charts(s: StudySummary, directory: Path) -> list[tuple[str, Path]]:
    out = []
    results = s.baseline.results
    for tf in sorted(results["timeframe"].unique()):
        rows = results[(results["timeframe"] == tf) & results["status"].isin(["ok",
                                                                               "ok_no_trades"])]
        equity, months, long_short = {}, {}, {}
        for r in rows.itertuples():
            art = s.baseline.artifacts.get(r.run_id)
            if art is None:
                continue
            label = STRATEGY_LABELS[r.strategy]
            equity[label] = art["daily"]["end_equity"]
            months[label] = monthly_pnl(art["result"])
            long_short[label] = {"net_long": r.net_long or 0.0, "net_short": r.net_short or 0.0}
        if not equity:
            continue
        initial = next(iter(s.baseline.artifacts.values()))["result"].config.initial_capital
        title = f"Equity at session close, {tf} bars, one contract, before tax"
        out.append((title, rf.equity_comparison_chart(
            equity, STRATEGY_COLORS, initial, title, directory / f"baseline_equity_{tf}.png")))
        matrix = pd.DataFrame(months).T
        title = f"Net P&L per month and strategy, {tf} bars (BRL, before tax)"
        out.append((title, rf.monthly_matrix_chart(matrix, title,
                                                   directory / f"baseline_monthly_{tf}.png")))
        title = f"Long vs short trades, {tf} bars: net P&L after costs"
        out.append((title, rf.long_short_chart(pd.DataFrame(long_short).T, title,
                                               directory / f"baseline_long_short_{tf}.png")))
    return out


PERIOD_COLUMNS = [("trades_per_month", "Trades / month", "rate"),
                  ("pnl_per_month", "Net P&L / month", "BRL"),
                  ("return_per_month", "Return / month", "pct"),
                  ("annual_return", "Annualized", "pct"),
                  ("sharpe", "Sharpe", "ratio"),
                  ("profitable_months", "Months > 0", "pct"),
                  ("max_drawdown_pct", "Max DD %", "pct")]


def _period_table(table: pd.DataFrame, names: tuple[str, str]) -> str:
    header = ["Configuration", "Bars"]
    for _, label, _ in PERIOD_COLUMNS:
        header += [f"{label} ({names[0][:3]})", f"{label} ({names[1]})"]
    rows = []
    for _, r in table.iterrows():
        row = [f"`{r['slug']}`", r["timeframe"]]
        for column, _, unit in PERIOD_COLUMNS:
            for name in names:
                value = r[f"{column}_{name}"]
                row.append(_fmt(None if pd.isna(value) else value, unit))
        rows.append(row)
    return _table(header, rows)


def _holdout_section(s: "StudySummary", directory: Path, image) -> list[str]:
    split = s.holdout_split
    names = ("development", split.name)
    md = [f"## Holdout: {split.start} to {split.end}", "",
          "Run once, after the selection was frozen in `selection.json`; nothing was chosen or "
          "tuned on this period. The periods differ in length, so they are compared per month "
          f"({SESSIONS_PER_MONTH:.0f} sessions) and per year, never on totals. Returns are on "
          "the R$ 10,000 initial capital for one contract, not compounded.", ""]
    for section, (dev_results, grid) in s.holdout.items():
        table = period_comparison(dev_results, grid.results, names)
        md += [f"### {section}", "", _period_table(table, names), ""]
        chart = table.assign(label=[f"{STRATEGY_LABELS.get(r.strategy, r.strategy)} "
                                    f"{r.timeframe} ({r.slug})" if len(table) > 7 else
                                    f"{STRATEGY_LABELS.get(r.strategy, r.strategy)} "
                                    f"{r.timeframe}" for r in table.itertuples()])
        chart = chart.set_index("label")[[f"return_per_month_{n}" for n in names]]
        chart.columns = list(names)
        title = f"{section}: return per month, development vs {split.name}"
        md += image(title, rf.period_chart(chart, names, title,
                                           "average return per month (on R$ 10,000)",
                                           directory / f"{_stem(section)}_per_month.png"))
        md += [f"#### {section}: {split.name} totals ({split.start} to {split.end})", "",
               _metrics_table(comparison_table(grid.results)), ""]
        kept = {r.run_id: r for r in grid.results.itertuples() if r.run_id in grid.artifacts}
        for tf in sorted({r.timeframe for r in kept.values()}):
            equity = {STRATEGY_LABELS[r.strategy]: grid.artifacts[rid]["daily"]["end_equity"]
                      for rid, r in kept.items() if r.timeframe == tf}
            initial = next(iter(grid.artifacts.values()))["result"].config.initial_capital
            title = f"Equity at session close, {split.name}, {tf} bars, one contract"
            md += image(title, rf.equity_comparison_chart(
                equity, STRATEGY_COLORS, initial, title,
                directory / f"{_stem(section)}_equity_{tf}.png"))
    return md


def _risk_heatmap(grid: GridResult, title: str, path: Path) -> Path | None:
    results = grid.results.copy()
    for column in ("stop_loss_points", "take_profit_points"):
        results[column] = results[column].fillna(0.0)
    panels = {}
    for metric in ("net_pnl", "sharpe"):
        values, status = heatmap_table(results, metric, rows="stop_loss_points",
                                       cols="take_profit_points")
        if status.empty:
            return None
        panels[METRIC_LABELS[metric]] = (values, status)
    # One chart per metric keeps one colour scale per chart.
    first = list(panels)[0]
    return rf.heatmap_chart({first: panels[first]}, title, "net_pnl", first, path,
                            xlabel="take profit (points, 0 = off)",
                            ylabel="stop loss (points, 0 = off)")


def write_study_summary(s: StudySummary, directory: str | Path) -> Path:
    """Write ``<directory>/summary.md`` and ``<directory>/figures/*.png``; return the path."""
    directory = Path(directory)
    figures = directory / "figures"
    if figures.exists():
        for old in figures.glob("*.png"):
            old.unlink()
    figures.mkdir(parents=True, exist_ok=True)

    def image(title: str, path: Path) -> list[str]:
        return [f"![{title}]({path.relative_to(directory).as_posix()})", ""]

    all_results = pd.concat([s.baseline.results] + [g.results for g in s.grids.values()]
                            + [g.results for g in s.stage2.values()])
    trials = int((all_results["status"] != "duplicate").sum())
    md = [f"# {s.title}", ""]
    md += [_table(["", ""], [
        ["Instrument", s.symbol],
        ["Selection period", f"{s.evaluated.name}: {s.evaluated.start} to {s.evaluated.end}"],
        ["Holdout", "not evaluated" if s.holdout_split is None else
         f"{s.holdout_split.start} to {s.holdout_split.end}, frozen selection only"],
        ["Configurations run (trials)", f"{trials:,}"],
        ["Generated", f"{datetime.now():%Y-%m-%d %H:%M} by `nexus_trade.study_report`, "
                      f"code {_git_version()}"],
    ], align="ll"), ""]
    scope = ("the development period only; the holdout was not evaluated"
             if s.holdout_split is None else
             "the development period, except the holdout section, which ran the frozen "
             "selection once")
    md += ["> Research diagnostics, not evidence of profitability. Every number comes from "
           f"{scope}. With this many trials some configurations look good by chance alone.", ""]

    md += ["## Data and periods", ""]
    rows = []
    for tf, d in s.data.items():
        sessions = sorted(set(d.data["session"]))
        rows.append([tf, f"{len(d.data):,}", f"{len(sessions):,}",
                     f"{sessions[0]} to {sessions[-1]}",
                     "yes" if "contract" in d.data.columns else "no"])
    md += [_table(["Bars", "Clean bars", "Sessions", "Coverage", "Roll metadata"], rows), ""]
    first = next(iter(s.data.values())).data
    all_sessions = pd.Series(sorted(set(first["session"])))
    split_rows = []
    for sp in s.splits.values():
        n = int(all_sessions.between(sp.start, sp.end).sum())
        if sp.name == s.evaluated.name:
            use = "grids, selection and stage 2"
        elif s.holdout_split is not None and sp.name == s.holdout_split.name:
            use = "frozen selection, run once"
        else:
            use = "not evaluated"
        split_rows.append([sp.name, str(sp.start), str(sp.end), f"{n:,}",
                           f"{n / SESSIONS_PER_MONTH:.1f}", use])
    md += [_table(["Split", "Start", "End", "Sessions", f"Months ({SESSIONS_PER_MONTH:.0f} "
                   "sessions)", "Use"], split_rows, align="lllrrl"), ""]
    for tf, d in s.data.items():
        md += [f"Data checks, {tf} bars:", "", "```text", d.report.summary(), "```", ""]
        md += [f"> {note}" for note in d.notes]
    md += ["## Assumptions", "", _table(["Item", "Value", "Status / source"], s.assumptions,
                                        align="lll"), ""]

    md += ["## Baseline comparison", "",
           "Each strategy with its default parameters (indicator strategies continue across "
           "sessions and restart at contract rolls). Sorted by Sharpe ratio, descending; "
           "Sharpe uses every session, including sessions without trades.", ""]
    for tf in sorted(s.baseline.results["timeframe"].unique()):
        table = comparison_table(s.baseline.results[s.baseline.results["timeframe"] == tf])
        md += [f"### {tf} bars", "", _metrics_table(table), ""]
    for title, path in _baseline_charts(s, figures):
        md += [f"#### {title}", ""] + image(title, path)

    for section, grid in s.grids.items():
        results = grid.results
        md += [f"## {section}", "", _status_table(results), ""]
        md += _skip_reasons(results) + [""]
        for strategy in ("moving_average_crossover", "ema_crossover"):
            if (results["strategy"] == strategy).any():
                for title, path in _crossover_heatmaps(results, strategy, figures,
                                                       f"{strategy}_{section[:8]}".lower()
                                                       .replace(" ", "_")):
                    md += [f"#### {title}", "",
                           "Grey hatched cells: configurations that cannot trade (reason above). "
                           "Blank cells: pairs not tested. No interpolation.", ""]
                    md += image(title, path)
        for strategy in STRATEGY_ORDER:
            rows = results[results["strategy"] == strategy]
            if rows.empty or strategy == "moving_average_crossover" and len(rows) > 40:
                continue
            md += [f"### {STRATEGY_LABELS[strategy]}", "",
                   _metrics_table(comparison_table(rows)), ""]

    md += ["## Candidates (selected on development only)", "",
           f"Rule: eligible runs have status `ok`, at least {s.rule.min_trades} trades and a "
           f"share of profitable months of at least {s.rule.min_profitable_months:.0%}. Score = "
           f"median `{s.rule.metric}` of the configuration and its neighbours one step away on "
           "the strategy's two main parameters (windows; window and buffer, width or "
           "threshold; range and buffer; minimum gap), other settings equal, which favours "
           f"plateaus over isolated peaks. Top {s.rule.top} per strategy and bar size.", ""]
    if s.candidates.empty:
        md += ["_No configuration met the rule._", ""]
    else:
        table = s.candidates.assign(score=s.candidates["score"].round(2))
        md += [_metrics_table(table), ""]
        md += [_table(["Configuration", "Bars", "Score"],
                      [[f"`{r.slug}`", r.timeframe, f"{r.score:.2f}"]
                       for r in table.itertuples()]), ""]
    if s.selection_file is not None:
        md += [f"Frozen selection: `{s.selection_file.name}` (written before any holdout "
               "run).", ""]

    for section, grid in s.stage2.items():
        results = grid.results
        if results["slippage_points"].nunique() > 1:
            table = comparison_table(results).sort_values(["slug", "slippage_points"])
            table_md = _metrics_table(table, extra=[("slippage_points", "Slippage (points)",
                                                     "ratio")])
        else:
            table_md = _metrics_table(comparison_table(results))
        md += [f"## {section}", "", table_md, ""]
        if results["stop_loss_points"].nunique(dropna=False) > 1 and \
                results["take_profit_points"].nunique(dropna=False) > 1:
            path = _risk_heatmap(grid, section, figures / f"{_stem(section)}.png")
            if path is not None:
                md += image(section, path)
        if results["slippage_points"].nunique() > 1:
            table = results.pivot_table(index="slug", columns="slippage_points",
                                        values="net_pnl", aggfunc="first")
            colors = {}
            for slug in table.index:
                strategy = results.loc[results["slug"] == slug, "strategy"].iloc[0]
                colors[slug] = STRATEGY_COLORS[STRATEGY_LABELS[strategy]]
            path = rf.sensitivity_chart(table, colors, "slippage per execution (points)",
                                        section, figures / f"{_stem(section)}.png")
            md += image(section, path)

    if s.holdout_split is not None and s.holdout:
        md += _holdout_section(s, figures, image)
    md += ["## Caveats", ""] + [f"- {n}" for n in s.notes] + [""]
    path = directory / "summary.md"
    path.write_text("\n".join(md), encoding="utf-8")
    return path


def _stem(text: str) -> str:
    return "".join(ch if ch.isalnum() else "_" for ch in text.lower()).strip("_")[:60]


DEFAULT_STUDY_DIR = DEFAULT_REPORT_DIR / "studies"


def study_assumptions(base) -> list[list[str]]:
    """The cost, sizing and session assumptions shared by every run of a study (from the
    base experiment), without strategy-specific rows."""
    from nexus_trade.experiment import _assumptions

    per_strategy = {"Entries", "Stop loss / take profit", "Maximum holding time"}
    rows = [r for r in _assumptions(base) if r[0] not in per_strategy]
    rows.append(["Strategy exits", "signal-based for the five indicator strategies; 150-point "
                 "stop and target for the opening range and gap baselines; always flat at the "
                 "session close", "strategy definitions (see each strategy's report)"])
    rows.append(["Indicator resets", "continuous across sessions, restarting at contract rolls "
                 "(WIN$N roll dates from the WIN$D/WIN$N offset)", "study setting"])
    return rows
