"""Markdown pages of the WIN robustness study (development part and seen-holdout part).

Every number on a page carries its evidence label: development in-sample, walk-forward
out-of-sample (joined 2023-2024 test folds), seen holdout (2025-2026, not a clean test) or
synthetic. Only derived results are written (no price data).
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats
from scipy.cluster.hierarchy import leaves_list, linkage
from scipy.spatial.distance import squareform

from nexus_trade import analysis as an
from nexus_trade import report_figures as rf
from nexus_trade.experiment import _table
from nexus_trade.regimes import ACTIONABLE_FEATURES, RETROSPECTIVE_FEATURES, SESSION_TYPES
from nexus_trade.research import STRATEGY_ORDER
from nexus_trade.robustness import (
    DEV,
    ENSEMBLES,
    FEATURES,
    SELECTION_GROUPS,
    VOL_STOP_GRID,
    Context,
    StoreView,
    all_series,
    evaluate,
    fit_all,
    fold_table,
    gate_series,
    joined,
    store_run_id,
    vol_stop_experiments,
    walk_forward,
)
from nexus_trade.study_report import STRATEGY_COLORS, STRATEGY_LABELS

FEATURE_LABELS = ACTIONABLE_FEATURES | SESSION_TYPES | RETROSPECTIVE_FEATURES
BUCKETS = {0.0: "low", 1.0: "mid", 2.0: "high"}
SHORT = {"moving_average_crossover": "SMA", "ema_crossover": "EMA",
         "donchian_breakout": "Donchian", "bollinger_reversion": "Bollinger",
         "rsi_reversion": "RSI", "opening_range_breakout": "ORB",
         "opening_gap_reversal": "Gap"}
LABEL_IS = "development in-sample (2022-2024)"
LABEL_WF = "walk-forward out-of-sample (joined test folds 2023H1-2024H2)"


def brl(v) -> str:
    return "n/a" if v is None or not np.isfinite(v) else f"{v:,.0f}"


def pct(v, digits: int = 2) -> str:
    return "n/a" if v is None or not np.isfinite(v) else f"{v:.{digits}%}"


def num(v, digits: int = 2) -> str:
    return "n/a" if v is None or not np.isfinite(v) else f"{v:.{digits}f}"


def interval(lo, hi) -> str:
    return f"[{brl(lo)}, {brl(hi)}]"


def key_label(key: str) -> str:
    if "|" in key:
        fam, proc = key.split("|")
        return f"{SHORT[fam]}: {proc.replace('_', ' ')}"
    return ENSEMBLES.get(key, key)


def _img(directory: Path, path: Path, alt: str) -> str:
    return f"![{alt}]({path.relative_to(directory).as_posix()})"


# --------------------------------------------------------------------------- the development


@dataclass
class Development:
    view: StoreView
    groups: dict[str, list[str]]
    ctx: Context
    outputs: list
    series: dict[str, pd.Series]
    evaluation: pd.DataFrame
    fits: dict
    weights: dict
    frozen: pd.DataFrame  # frozen candidates (selection.json) with store run ids
    trial_ids: list[str]
    verification: pd.DataFrame | None = None
    extra: dict = field(default_factory=dict)

    def run_label(self, rid: str) -> str:
        row = self.view.meta[self.view.meta["run_id"] == rid].iloc[0]
        return f"{row['slug']} {row['timeframe']}"

    def baseline_ids(self, timeframe: str = "5m") -> dict[str, str]:
        m = self.view.meta
        out = {}
        for fam in STRATEGY_ORDER:
            rows = m[m["run_id"].isin(self.groups["baseline"]) & (m["strategy"] == fam)
                     & (m["timeframe"] == timeframe)]
            if len(rows):
                out[fam] = rows["run_id"].iloc[0]
        return out


def build_development(sessions, features: pd.DataFrame, groups: dict[str, list[str]],
                      selection_path: Path, folds, reps: int = 2000,
                      study: str = "win") -> Development:
    view = StoreView.open(sessions, until=DEV.end, study=study)
    meta = view.meta
    ok = meta[meta["status"] == "ok"]
    in_universe = set().union(*[groups[g] for g in SELECTION_GROUPS])
    baselines, universe = {}, {}
    for fam in STRATEGY_ORDER:
        rows = meta[meta["run_id"].isin(groups["baseline"]) & (meta["strategy"] == fam)
                    & (meta["timeframe"] == "5m")]
        baselines[fam] = rows["run_id"].iloc[0]
        universe[fam] = ok[ok["run_id"].isin(in_universe) & (ok["strategy"] == fam)
                           & (ok["timeframe"] == "5m")]["run_id"].tolist()
    vol_ids: dict[str, dict] = {}
    for exp in vol_stop_experiments():
        vol_ids.setdefault(exp.strategy, {})[(exp.stop_range_k, exp.target_range_mult)] = \
            store_run_id(exp)
    feats = features[features.index <= DEV.end]
    ctx = Context(view, baselines, universe, vol_ids, feats)
    outputs = walk_forward(ctx, folds)
    series = joined(outputs)
    evaluation = evaluate(series, outputs, reps=reps)
    fits, weights = fit_all(ctx, DEV.start, DEV.end)
    from nexus_trade.research import experiment_from_record
    from nexus_trade.robustness import frozen_selection
    rows = []
    for s in frozen_selection(selection_path):
        exp = experiment_from_record(s["experiment"]).with_(enforce_margin=False)
        rows.append({"frozen_id": s["run_id"], "run_id": store_run_id(exp),
                     "strategy": exp.strategy, "timeframe": exp.timeframe, "slug": exp.slug,
                     "score": s["development_score"]})
    frozen = pd.DataFrame(rows)
    trial_ids = [r for r in ok["run_id"] if r in in_universe]
    return Development(view, groups, ctx, outputs, series, evaluation, fits, weights, frozen,
                       trial_ids)


# --------------------------------------------------------------------------- statistics page


def individual_rows(dev: Development) -> list[tuple[str, str]]:
    """(label, run id): 5m and 1m baselines, then the frozen candidates."""
    rows = []
    for tf in ("5m", "1m"):
        for fam, rid in dev.baseline_ids(tf).items():
            rows.append((f"baseline {SHORT[fam]} {tf}", rid))
    for r in dev.frozen.itertuples():
        rows.append((f"frozen {r.slug} {r.timeframe}", r.run_id))
    return [(label, rid) for label, rid in rows if rid in dev.view.net.columns]


def statistics_tables(dev: Development, reps: int = 2000) -> dict:
    view = dev.view
    meta = view.meta.set_index("run_id")
    trials_by_tf = {}
    for tf in ("5m", "1m"):
        ids = [r for r in dev.trial_ids if meta.at[r, "timeframe"] == tf]
        m = view.net[ids]
        sr = (m.mean() / m.std(ddof=1)).replace([np.inf, -np.inf], np.nan).dropna().to_numpy()
        trials_by_tf[tf] = (sr, len(ids), an.effective_trials(m))
    rows, blocks = [], []
    for label, rid in individual_rows(dev):
        sr_trials, n_raw, n_eff = trials_by_tf[meta.at[rid, "timeframe"]]
        x = view.series(rid)
        d = view.daily_of(rid)
        t = view.trades(rid)
        st = an.series_stats(x, view.trades_n[rid])
        ci = an.bootstrap_ci(x.to_numpy(), None, reps)
        hac = an.newey_west_se(x.to_numpy())
        rows.append({
            "label": label, "run_id": rid, **st, "ci_lo": ci["pnl_lo"], "ci_hi": ci["pnl_hi"],
            "sharpe_lo": ci["sharpe_lo"], "sharpe_hi": ci["sharpe_hi"], "block": ci["block"],
            "hac_t": x.mean() / hac if hac > 0 else np.nan, "lag1": an.lag1(x),
            "dsr_raw": an.deflated_sharpe(x.to_numpy(), sr_trials, n_raw),
            "dsr_eff": an.deflated_sharpe(x.to_numpy(), sr_trials, n_eff),
            "months_needed": an.months_needed(x.to_numpy()),
            "breakeven": an.breakeven_slippage(d),
            "stop_target": bool(t["exit_reason"].isin(["stop_loss", "take_profit"]).any())
            if len(t) else False,
            "no_top1_days": an.without_top(x[x != 0], 0.01),
            "no_top5_days": an.without_top(x[x != 0], 0.05),
            "no_top1_trades": an.without_top(t["net_pnl"], 0.01) if len(t) else np.nan,
            "no_top5_trades": an.without_top(t["net_pnl"], 0.05) if len(t) else np.nan,
            **an.trade_stats(t),
        })
        if label.endswith("5m"):
            sens = an.block_sensitivity(x.to_numpy(), reps=reps)
            blocks.append({"label": label, **{
                f"{r.block_rule}": f"{brl(r.pnl_lo)} .. {brl(r.pnl_hi)}"
                for r in sens.itertuples()},
                "auto_block": sens.iloc[0]["block"]})
    table = pd.DataFrame(rows).set_index("label")
    fdr = an.bh_fdr(2 * stats.norm.sf(np.abs(table["hac_t"].to_numpy())), q=0.10)
    table["fdr_10"] = fdr
    return {"table": table, "blocks": pd.DataFrame(blocks).set_index("label"),
            "trials": {tf: {"n_raw": v[1], "n_eff": v[2], "sr_sd": float(np.std(v[0], ddof=1))}
                       for tf, v in trials_by_tf.items()}}


def pbo_tables(dev: Development) -> tuple[pd.DataFrame, dict]:
    meta = dev.view.meta
    trials = meta[meta["run_id"].isin(dev.trial_ids)]
    rows, logits = [], {}
    for tf in ("5m", "1m"):
        sub = trials[trials["timeframe"] == tf]
        for fam in [*STRATEGY_ORDER, "all"]:
            ids = sub["run_id"] if fam == "all" else sub[sub["strategy"] == fam]["run_id"]
            res = an.pbo(dev.view.net[list(ids)])
            rows.append({"family": "all families" if fam == "all" else SHORT[fam],
                         "bars": tf, "configs": res["configs"], "pbo": res["pbo"]})
            if fam == "all":
                logits[tf] = res["logits"]
    return pd.DataFrame(rows), logits


def yearly_tables(dev: Development) -> dict:
    view, meta = dev.view, dev.view.meta
    years = sorted({s.year for s in view.sessions})
    trials = meta[meta["run_id"].isin(dev.trial_ids)]
    per_year = {}
    for y in years:
        w = view.net[[s.year == y for s in view.net.index]]
        per_year[y] = (w.mean() / w.std(ddof=1) * np.sqrt(an.YEAR)).replace(
            [np.inf, -np.inf], np.nan)
    sharpe_year = pd.DataFrame(per_year)
    rank_rows = []
    for tf in ("5m", "1m"):
        for fam in STRATEGY_ORDER:
            ids = trials[(trials["timeframe"] == tf) & (trials["strategy"] == fam)]["run_id"]
            row = {"family": SHORT[fam], "bars": tf, "configs": len(ids)}
            for a, b in zip(years[:-1], years[1:], strict=True):
                s = sharpe_year.loc[list(ids), [a, b]].dropna()
                row[f"{a}->{b}"] = (stats.spearmanr(s[a], s[b]).statistic
                                    if len(s) > 4 else np.nan)
            rank_rows.append(row)
    best_rows = []
    for tf in ("5m", "1m"):
        ids = trials[(trials["timeframe"] == tf)
                     & (trials["strategy"] == "moving_average_crossover")]["run_id"]
        for y in years:
            s = sharpe_year.loc[list(ids), y].dropna()
            if s.empty:
                continue
            rid = s.idxmax()
            best_rows.append({"bars": tf, "year": y, "best": dev.run_label(rid),
                              "sharpe": s.max(),
                              "same_config_other_years": ", ".join(
                                  f"{yy}: {sharpe_year.at[rid, yy]:.2f}" for yy in years
                                  if yy != y)})
    return {"sharpe_year": sharpe_year, "rank": pd.DataFrame(rank_rows),
            "best": pd.DataFrame(best_rows), "years": years}


def write_statistics(dev: Development, directory: Path, reps: int = 2000) -> Path:
    fig = directory / "figures"
    st = statistics_tables(dev, reps)
    dev.extra["statistics"] = st
    t = st["table"]
    pbo_rows, logits = pbo_tables(dev)
    yr = yearly_tables(dev)
    lines = [
        "# Statistics: uncertainty, overfitting, stability, costs, concentration",
        "",
        f"Evidence label: **{LABEL_IS}** unless stated. Unit: net P&L per session in R$ for "
        "one WIN contract, every session counted (zero without trades); per month = x 21 "
        "sessions; % of R$ 10,000. Intervals: 95% stationary block bootstrap (Politis-Romano), "
        "automatic mean block length (Politis-White), 2,000 resamples. Sharpe annualized with "
        "sqrt(252) (assumes independent days; the intervals do not).",
        "",
        "## Individual configurations",
        "",
        _table(["Configuration", "Per month", "95% CI", "% / month", "Sharpe [95% CI]",
                "HAC t", "Lag-1", "Active days", "Trades", "Months needed", "DSR (raw N)",
                "DSR (eff. N)", "FDR 10%"],
               [[f"`{i}`", brl(r.pnl_per_month), interval(r.ci_lo, r.ci_hi),
                 pct(r.return_per_month), f"{num(r.sharpe)} [{num(r.sharpe_lo)}, "
                 f"{num(r.sharpe_hi)}]", num(r.hac_t), num(r.lag1), f"{r.active_sessions:,}",
                 f"{r.trades:,}", num(r.months_needed, 0), num(r.dsr_raw), num(r.dsr_eff),
                 "yes" if r.fdr_10 else "no"] for i, r in t.iterrows()]),
        "",
        "- **Deflated Sharpe (DSR)**: probability that the configuration's true per-day "
        "Sharpe exceeds the expected best of N unskilled trials, given its skewness, kurtosis "
        "and length. Trials are the development selection universe of the same bar size: "
        + "; ".join(f"{tf}: raw N = {v['n_raw']}, effective N = {v['n_eff']:.1f}, spread of "
                    f"per-day Sharpe {v['sr_sd']:.4f}" for tf, v in st["trials"].items())
        + ". Effective N is the participation ratio of the correlation eigenvalues (grid "
        "neighbours are nearly the same strategy). The spread across trials sets the bar: "
        "wide spreads (costs, very different trade frequencies) make the expected best-of-N "
        "high. A probability, not a pass mark.",
        "- **HAC t**: daily mean over its Newey-West standard error; **FDR 10%**: "
        "Benjamini-Hochberg across the rows of this table (two-sided HAC p-values).",
        "- **Months needed**: data needed to tell a mean like this from zero (5% two-sided, "
        "80% power, lag-1 autocorrelation inflation). Compare with the 36 development "
        "months: most edges here are far too small to be confirmed by one more year.",
        "",
        "### Block-length sensitivity (95% CI of the per-month result, 5m)",
        "",
        _table(["Configuration", "auto", "auto block", "1", "5", "10", "21"],
               [[f"`{i}`", r["auto"], num(r["auto_block"], 1), r["1"], r["5"], r["10"], r["21"]]
                for i, r in st["blocks"].iterrows()]),
        "",
        "A conclusion that changes sign across block lengths is fragile.",
        "",
    ]
    forest = t[t.index.str.endswith("5m")][["pnl_per_month", "ci_lo", "ci_hi"]]
    forest.columns = ["point", "lo", "hi"]
    path = rf.forest_chart(forest, "Per month, 95% bootstrap interval (5m, development)",
                           "R$ per month, one contract",
                           fig / "stat_forest_5m.png")
    lines += [_img(directory, path, "forest plot"), ""]
    lines += [
        "## Overfitting of the selection procedure (PBO)",
        "",
        "Probability of backtest overfitting by combinatorially symmetric cross-validation: "
        "development split into 16 blocks of about 47 sessions; in each of the 12,870 "
        "half/half splits the best in-sample Sharpe is located in the other half. PBO = share "
        "of splits where it ranks at or below the median. It describes the procedure (pick the "
        "best of a family), not any configuration; it assumes exchangeable blocks.",
        "",
        _table(["Family", "Bars", "Configurations", "PBO"],
               [[r.family, r.bars, r.configs, num(r.pbo)] for r in pbo_rows.itertuples()]),
        "",
    ]
    if "5m" in logits and len(logits["5m"]):
        path = rf.histogram_chart(logits["5m"], "Rank logit of the in-sample best, all 5m "
                                  "configurations (left of 0 = overfit split)",
                                  "logit of the out-of-sample relative rank",
                                  fig / "stat_pbo_5m.png")
        lines += [_img(directory, path, "PBO histogram"), ""]
    rank = yr["rank"]
    cols = [c for c in rank.columns if "->" in c]
    lines += [
        "## Parameter stability",
        "",
        "Spearman rank correlation of the grid's yearly Sharpe between consecutive years "
        "(1 = the same configurations stay best, 0 = no relation):",
        "",
        _table(["Family", "Bars", "Configurations", *cols],
               [[r["family"], r["bars"], r["configs"], *[num(r[c]) for c in cols]]
                for _, r in rank.iterrows()]),
        "",
        "Best SMA configuration of each year, and how it did in the other years:",
        "",
        _table(["Bars", "Year", "Best", "Sharpe", "Same configuration, other years"],
               [[r.bars, r.year, f"`{r.best}`", num(r.sharpe), r.same_config_other_years]
                for r in yr["best"].itertuples()], align="llllr"),
        "",
    ]
    base5 = dev.baseline_ids("5m")
    ids = list(base5.values()) + [r.run_id for r in dev.frozen.itertuples()
                                  if r.timeframe == "5m"]
    ids = [r for r in ids if r in yr["sharpe_year"].index]
    sy = yr["sharpe_year"].loc[ids]
    lines += ["Yearly Sharpe of the 5m baselines and 5m frozen candidates:", "",
              _table(["Configuration", *map(str, yr["years"])],
                     [[f"`{dev.run_label(r)}`", *[num(sy.at[r, y]) for y in yr["years"]]]
                      for r in ids]), ""]
    rolling = {STRATEGY_LABELS[f]: dev.view.series(r).rolling(126).mean().dropna()
               * an.SESSIONS_PER_MONTH for f, r in base5.items()}
    path = _rolling_chart(rolling, fig / "stat_rolling_5m.png")
    lines += ["## Degradation over time", "",
              "Rolling 6-month (126 sessions) mean daily P&L, as R$ per month, 5m baselines:",
              "", _img(directory, path, "rolling P&L"), ""]
    lines += [
        "## Cost robustness",
        "",
        "Breakeven slippage: the slippage per execution and contract that brings the net "
        "result to zero, in points (and ticks of 5 points), against the assumed 2.5 points "
        "(0.5 tick). Exact for market-order strategies; approximate (flagged) when stops or "
        "targets are set from slipped fills.",
        "",
        _table(["Configuration", "Breakeven (points)", "Ticks", "vs 2.5 assumed", "Exits"],
               [[f"`{i}`", num(r.breakeven, 1), num(r.breakeven / 5, 2),
                 "above" if r.breakeven > 2.5 else "below",
                 "stop/target (approx.)" if r.stop_target else "market"]
                for i, r in t.iterrows()]),
        "",
        "## Concentration",
        "",
        _table(["Configuration", "Net", "w/o top 1% days", "w/o top 5% days",
                "w/o top 1% trades", "w/o top 5% trades", "Profit factor", "Per trade"],
               [[f"`{i}`", brl(r.net), brl(r.no_top1_days), brl(r.no_top5_days),
                 brl(r.no_top1_trades), brl(r.no_top5_trades), num(r.profit_factor),
                 num(r.expectancy)] for i, r in t.iterrows()]),
        "",
    ]
    tod = _time_of_day(dev)
    lines += ["### Net P&L by entry hour (5m baselines, R$ total)", "",
              _table(["Hour", *tod.columns], [[str(h), *[brl(v) for v in row]]
                                              for h, row in tod.iterrows()]), ""]
    out = directory / "statistics.md"
    out.write_text("\n".join(lines), encoding="utf-8")
    return out


def _rolling_chart(series: dict[str, pd.Series], path: Path) -> Path:
    fig, ax = rf._figure("Rolling 6-month net P&L per month (development, 5m baselines)",
                         "R$ per month", height=4.0)
    for name, s in series.items():
        ax.plot(pd.to_datetime(pd.Index(s.index)), s.to_numpy(),
                color=STRATEGY_COLORS[name], linewidth=1.5, label=name)
    ax.axhline(0, color=rf.INK_2, linewidth=1)
    ax.legend(loc="upper left", ncols=4, fontsize=8)
    rf._money_axis(ax)
    return rf._save(fig, path)


def _time_of_day(dev: Development) -> pd.DataFrame:
    cols = {}
    for fam, rid in dev.baseline_ids("5m").items():
        t = dev.view.trades(rid)
        if len(t):
            cols[SHORT[fam]] = t.groupby(pd.to_datetime(t["entry_time"]).dt.hour)[
                "net_pnl"].sum()
    return pd.DataFrame(cols).fillna(0.0)


# --------------------------------------------------------------------------- regimes page


def regime_cells(net: pd.Series, buckets: pd.Series) -> list[dict]:
    rows = []
    for level in sorted(buckets.dropna().unique()):
        x = net[buckets == level]
        active = int((x != 0).sum())
        se = an.newey_west_se(x.to_numpy()) if len(x) > 10 else np.nan
        tval = x.mean() / se if se and se > 0 else np.nan
        rows.append({"level": level, "sessions": len(x), "active": active,
                     "per_month": x.mean() * an.SESSIONS_PER_MONTH,
                     "p": 2 * stats.norm.sf(abs(tval)) if np.isfinite(tval) else np.nan})
    return rows


def write_regimes(dev: Development, directory: Path) -> Path:
    fig = directory / "figures"
    feats = dev.ctx.features
    names = [f for f in FEATURES if f != "short_session"]
    edges = {f: tuple(feats[f].quantile([1 / 3, 2 / 3])) for f in names}
    retro = {f: tuple(feats[f].quantile([1 / 3, 2 / 3])) for f in ("day_range", "trend_day")}
    buckets = pd.DataFrame(index=feats.index)
    for f, (lo, hi) in (edges | retro).items():
        x = feats[f]
        buckets[f] = np.where(x.isna(), np.nan, np.where(x <= lo, 0, np.where(x <= hi, 1, 2)))
    buckets["short_session"] = feats["short_session"]
    buckets["direction"] = feats["direction"].map({-1.0: 0.0, 0.0: 1.0, 1.0: 2.0})
    base5 = dev.baseline_ids("5m")
    cells = []
    for fam, rid in base5.items():
        net = dev.view.series(rid)
        for f in buckets.columns:
            for c in regime_cells(net, buckets[f].reindex(net.index)):
                cells.append({"family": SHORT[fam], "feature": f, **c})
    cells = pd.DataFrame(cells)
    cells["insufficient"] = (cells["active"] < an.MIN_ACTIVE_SESSIONS)
    cells["fdr"] = an.bh_fdr(cells["p"].where(~cells["insufficient"]).to_numpy(), q=0.10)
    lines = [
        "# Regimes",
        "",
        f"Evidence label: heatmaps are **{LABEL_IS}**, descriptive (terciles fitted on the "
        f"whole development period); the gating rows are **{LABEL_WF}** (terciles, buckets "
        "and the gate fitted on each training window only).",
        "",
        "Actionable features are known before any order of the session can fill (earlier "
        "sessions, or the opening gap, which a 5m signal can only act on from the second bar). "
        "Retrospective features (the day's own range, trend and direction) are known at the "
        "close and are never used to gate: they show *which days* a strategy earns on.",
        "",
        _table(["Feature", "Meaning", "Kind"],
               [[f"`{f}`", FEATURE_LABELS[f], "actionable" if f in ACTIONABLE_FEATURES
                 or f in SESSION_TYPES else "retrospective"]
                for f in [*names, "short_session", "day_range", "trend_day", "direction"]],
               align="lll"),
        "",
        f"Cells with fewer than {an.MIN_ACTIVE_SESSIONS} sessions with trades are hatched "
        "(insufficient). `*` marks cells significant after Benjamini-Hochberg at 10% across all "
        f"{int((~cells['insufficient']).sum())} sufficient strategy x feature x bucket cells "
        "(HAC p-values).",
        "",
    ]
    for kind, feats_list in (("actionable", [*names, "short_session"]),
                             ("retrospective", ["day_range", "trend_day", "direction"])):
        for f in feats_list:
            sub = cells[cells["feature"] == f]
            levels = sorted(sub["level"].unique())
            col_names = {0.0: "low", 1.0: "mid", 2.0: "high"}
            if f == "short_session":
                col_names = {0.0: "18:25 close", 1.0: "17:55 close"}
            if f == "direction":
                col_names = {0.0: "down day", 1.0: "flat", 2.0: "up day"}
            vals = sub.pivot(index="family", columns="level", values="per_month")
            txt = sub.assign(t=sub.apply(lambda r: f"{r.per_month:,.0f}{'*' if r.fdr else ''}"
                                         f"\n{r.active}d", axis=1)).pivot(
                index="family", columns="level", values="t")
            muted = sub.pivot(index="family", columns="level", values="insufficient")
            order = [SHORT[f2] for f2 in STRATEGY_ORDER]
            vals, txt, muted = (vals.reindex(order), txt.reindex(order), muted.reindex(order))
            vals.columns = txt.columns = muted.columns = [col_names[x] for x in levels]
            path = rf.matrix_chart(vals, f"{f}: mean P&L per month by bucket ({kind})",
                                   "R$ per month (mean day x 21)",
                                   fig / f"regime_{f}.png", text=txt, muted=muted)
            lines += [f"### `{f}` ({kind})", "", FEATURE_LABELS[f], "",
                      _img(directory, path, f), ""]
    ev = dev.evaluation
    gated = [k for k in ev.index if k.endswith("|gated")]
    lines += ["## Gating, walk-forward", "", _procedure_table(ev.loc[gated]), "",
              "Gates chosen per fold (feature: enabled buckets):", "",
              _table(["Family", *[o.fold.name for o in dev.outputs], "Full development"],
                     [[SHORT[f], *[_gate_text(o.fits[f].gate) for o in dev.outputs],
                       _gate_text(dev.fits[f].gate)] for f in STRATEGY_ORDER], align="llllll"),
              ""]
    out = directory / "regimes.md"
    out.write_text("\n".join(lines), encoding="utf-8")
    return out


def _gate_text(gate) -> str:
    if gate is None:
        return "none"
    names = ({0.0: "18:25 close", 1.0: "17:55 close"} if gate["feature"] == "short_session"
             else BUCKETS)
    return f"{gate['feature']}: " + "/".join(names.get(b, str(b)) for b in gate["enabled"])


# --------------------------------------------------------------------------- procedure table


def _procedure_table(ev: pd.DataFrame) -> str:
    rows = []
    for key, r in ev.iterrows():
        has_ref = "diff_auto" in r and pd.notna(r.get("diff_auto"))
        rows.append([
            key_label(key), brl(r.pnl_per_month), interval(r.ci_lo, r.ci_hi),
            pct(r.return_per_month), f"{num(r.sharpe)} [{num(r.sharpe_lo)}, {num(r.sharpe_hi)}]",
            pct(r.max_dd_pct, 1), brl(r.after_tax_per_month),
            f"{brl(r.diff_auto)} {interval(r.diff_lo_auto, r.diff_hi_auto)}" if has_ref else "-",
            f"{interval(r.diff_lo_5, r.diff_hi_5)} / {interval(r.diff_lo_21, r.diff_hi_21)}"
            if has_ref else "-",
            f"{brl(r.diff_after_tax)} {interval(r.diff_after_tax_lo, r.diff_after_tax_hi)}"
            if has_ref else "-",
            f"{int(r.folds_positive)}/{int(r.folds)}" if "folds" in r and pd.notna(
                r.get("folds")) else "-",
            f"{int(r.folds_better)}/{int(r.folds)}" if has_ref and pd.notna(
                r.get("folds_better")) else "-",
        ])
    return _table(["Procedure", "Per month", "95% CI", "% / month", "Sharpe [95% CI]",
                   "Max DD % of 10k", "After tax / month", "Diff vs reference [CI]",
                   "Diff CI, block 5 / 21", "After-tax diff [CI]", "Folds > 0",
                   "Folds better"], rows)


# --------------------------------------------------------------------------- risk rules page


def _rule_stats(net: pd.Series) -> dict:
    s = an.series_stats(net)
    return {"per_month": s["pnl_per_month"], "sharpe": s["sharpe"], "max_dd": s["max_dd"],
            "active": s["active_sessions"]}


def write_risk_rules(dev: Development, directory: Path) -> Path:
    fig = directory / "figures"
    view = dev.view
    base5 = dev.baseline_ids("5m")
    lines = [
        "# Stop criteria and risk rules",
        "",
        f"Sensitivity tables are **{LABEL_IS}** for every threshold (never only the best "
        f"point); the procedure rows are **{LABEL_WF}** (threshold chosen on each training "
        "window by training Sharpe; ties keep the simpler rule).",
        "",
        "Semantics (exact post hoc, verified against the engine below): a session rule refuses "
        "an entry once that session's realized net (trades exited at or before the entry's "
        "fill) is at or below -L, or after N losing trades in a row; later entries of the "
        "session are refused too, open positions run to their normal exit. Suspension, weekly "
        "and monthly limits disable whole sessions, decided before the session from earlier "
        "results (paper P&L for suspension).",
        "",
    ]
    limits = [None, 50.0, 100.0, 200.0, 400.0, 800.0]
    losses = [None, 2, 3, 5]

    def sens_table(title, options, make):
        rows, curves = [], {}
        for fam, rid in base5.items():
            trades = view.trades(rid)
            base = view.series(rid)
            row = [SHORT[fam]]
            curve = {}
            for opt in options:
                s = make(trades, base, opt)
                st = _rule_stats(s)
                avoided = float((base - s).clip(lower=0).sum())
                forgone = float((s - base).clip(lower=0).sum())
                row.append(f"{brl(st['per_month'])} / {num(st['sharpe'])} / "
                           f"{brl(st['max_dd'])}")
                curve[str(opt) if opt is not None else "none"] = st["per_month"]
                del avoided, forgone
            rows.append(row)
            curves[STRATEGY_LABELS[fam]] = curve
        header = ["Family", *[("none" if o is None else f"{o:g}") for o in options]]
        return [f"### {title}", "", "Cells: per month (R$) / Sharpe / max drawdown (R$).", "",
                _table(header, rows), ""], pd.DataFrame(curves).T

    sessions = view.sessions
    block, curves = sens_table(
        "Session loss limit L (R$ per contract)", limits,
        lambda t, b, o: b if o is None else an.daily_from_trades(
            an.trades_after_session_limits(t, o, None), sessions))
    lines += block
    path = rf.sensitivity_chart(curves[[c for c in curves.columns]], STRATEGY_COLORS,
                                "session loss limit (R$)", "Per-month P&L vs session loss limit "
                                "(development, in-sample)", fig / "risk_session_limit.png")
    lines += [_img(directory, path, "session limit sensitivity"), ""]
    block, _ = sens_table(
        "Stop after N consecutive losing trades in a session", losses,
        lambda t, b, o: b if o is None else an.daily_from_trades(
            an.trades_after_session_limits(t, None, o), sessions))
    lines += block
    block, _ = sens_table(
        "Strategy suspension: trailing window (sessions), suspend below 0, resume above 0",
        [None, 10, 20, 60],
        lambda t, b, o: b if o is None else b.where(an.suspension_mask(b, o), 0.0))
    lines += block
    block, _ = sens_table(
        "Strategy suspension on paper drawdown D (R$) from the strategy's peak (resume when "
        "the trailing 20 sessions turn positive)", [None, 500.0, 1000.0, 2000.0],
        lambda t, b, o: b if o is None else b.where(
            an.suspension_mask(b, 20, threshold=1e12, drawdown=o), 0.0))
    lines += block
    block, _ = sens_table(
        "Weekly loss limit (R$)", [None, 200.0, 500.0, 1000.0],
        lambda t, b, o: b if o is None else b.where(an.period_loss_mask(b, "W", o), 0.0))
    lines += block
    block, _ = sens_table(
        "Monthly loss limit (R$)", [None, 500.0, 1000.0, 2000.0],
        lambda t, b, o: b if o is None else b.where(an.period_loss_mask(b, "M", o), 0.0))
    lines += block
    # portfolio limit on separate books of the 7 baselines (one contract each)
    member_trades = pd.concat([view.trades(r) for r in base5.values()], ignore_index=True)
    total = view.net[list(base5.values())].sum(axis=1)
    prow = []
    for lim in [None, 200.0, 400.0, 800.0, 1600.0]:
        s = total if lim is None else an.daily_from_trades(
            an.trades_after_session_limits(member_trades, lim, None), sessions)
        st = _rule_stats(s)
        prow.append([("none" if lim is None else brl(lim)), brl(st["per_month"]),
                     num(st["sharpe"]), brl(st["max_dd"])])
    lines += ["### Portfolio session loss limit (7 baselines, one contract each, separate "
              "books; after the trigger no member enters again that session)", "",
              _table(["Limit (R$)", "Per month", "Sharpe", "Max DD"], prow), ""]
    # volatility-scaled exits
    vrows = []
    for fam in STRATEGY_ORDER:
        row = [SHORT[fam], brl(_rule_stats(view.series(base5[fam]))["per_month"])]
        for k, m in VOL_STOP_GRID:
            rid = dev.ctx.vol_ids[fam][(k, m)]
            st = _rule_stats(view.series(rid))
            row.append(f"{brl(st['per_month'])} / {num(st['sharpe'])}")
        vrows.append(row)
    lines += ["### Volatility-scaled stop and target (engine runs)", "",
              "Stop = k x the average daily range of the previous 20 sessions (in points, "
              "rounded to the tick; known at the open); target = multiple of the stop or none. "
              "Cells: per month (R$) / Sharpe.", "",
              _table(["Family", "Baseline", *[_vol_text((k, m)) for k, m in VOL_STOP_GRID]],
                     vrows), ""]
    ev = dev.evaluation
    keys = [k for k in ev.index if k.split("|")[-1] in ("session_rule", "suspension",
                                                        "vol_stop")]
    lines += ["## Walk-forward procedures", "", _procedure_table(ev.loc[keys]), "",
              "Choices per fold:", "",
              _table(["Family", "Rule", *[o.fold.name for o in dev.outputs], "Full development"],
                     [[SHORT[f], name, *[fmt(o.fits[f]) for o in dev.outputs], fmt(dev.fits[f])]
                      for f in STRATEGY_ORDER for name, fmt in (
                          ("session", lambda x: _rule_text(x.session_rule)),
                          ("suspension", lambda x: str(x.suspension or "none")),
                          ("vol stop", lambda x: _vol_text(x.vol_stop)))], align="lllllll"),
              ""]
    if dev.verification is not None:
        v = dev.verification
        lines += ["## Engine verification of the post-hoc rules", "",
                  "Each rule applied post hoc to the stored unconstrained run vs a direct engine "
                  "run with the rule (session rules: `daily_loss_limit` / "
                  "`max_consecutive_losses`; gates and suspensions: signals held flat on the "
                  "disabled sessions), development period:", "",
                  _table(["Configuration", "Rule", "Sessions", "Max abs daily diff (R$)",
                          "Equal within R$ 0.01"],
                         [[f"`{r.config}`", r.rule, r.sessions, f"{r.max_diff:.6f}",
                           "yes" if r.max_diff <= 0.01 else "NO"] for r in v.itertuples()]),
                  "",
                  "The portfolio loss limit is not engine-verified (it would need a joint "
                  "multi-account engine); it uses the same trade-filter code that is verified "
                  "above for one account.", ""]
    out = directory / "risk_rules.md"
    out.write_text("\n".join(lines), encoding="utf-8")
    return out


def _rule_text(rule) -> str:
    lim, n = rule
    if lim is None and n is None:
        return "none"
    return f"L={lim:g}" if lim is not None else f"N={n}"


def _vol_text(v) -> str:
    if v is None:
        return "none"
    k, m = v
    return f"k={k:g}, t={'none' if m is None else f'{m:g}x'}"


# --------------------------------------------------------------------------- ensembles page


def write_ensembles(dev: Development, directory: Path) -> Path:
    fig = directory / "figures"
    view = dev.view
    base5 = dev.baseline_ids("5m")
    ids = list(base5.values())
    names = [SHORT[f] for f in base5]
    m = view.net[ids].set_axis(names, axis=1)
    corr = m.corr()
    weekly = m.groupby(pd.PeriodIndex(pd.to_datetime(m.index), freq="W")).sum().corr()
    dist = squareform(np.clip(1 - corr.to_numpy(), 0, None), checks=False)
    order = [names[i] for i in leaves_list(linkage(dist, "average"))]
    path = rf.matrix_chart(corr.loc[order, order], "Correlation of daily P&L, 5m baselines "
                           "(development; clustered order)", "correlation",
                           fig / "ens_correlation.png", fmt=lambda v: f"{v:.2f}")
    # co-loss: P(j loses | i in its worst decile of days)
    co = pd.DataFrame(index=names, columns=names, dtype=float)
    for i in names:
        worst = m[i] <= m[i].quantile(0.10)
        for j in names:
            co.at[i, j] = float((m.loc[worst, j] < 0).mean())
    roll = []
    for end in range(126, len(m) + 1, 5):
        c = m.iloc[end - 126:end].corr().to_numpy()
        roll.append((m.index[end - 1], np.nanmean(c[np.triu_indices(len(names), 1)])))
    roll = pd.Series(dict(roll))
    bars = view.bars(ids)
    port = an.portfolio_bars(bars)
    flat_share = float((port["gross_position"] == 0).mean())
    conflict = float(((port["members_long"] > 0) & (port["members_short"] > 0)).mean())
    in_mkt = port["gross_position"] > 0
    margin_saving = float(1 - port.loc[in_mkt, "net_position"].abs().sum()
                          / port.loc[in_mkt, "gross_position"].sum()) if in_mkt.any() else 0.0
    q = bars.pivot_table(index=bars.index, columns="run_id", values="quantity").fillna(0)
    dq = q.diff().fillna(q)
    exec_gross = float(dq.abs().sum().sum())
    exec_net = float(dq.sum(axis=1).abs().sum())
    member_min = sum(float(g["cum_low"].min()) for _, g in bars.groupby("run_id"))
    port_min = float(port["cum_low"].min())
    taxes = an.tax_combined_vs_standalone(view.net[ids])
    lines = [
        "# Ensembles",
        "",
        f"Diagnostics: **{LABEL_IS}**. Ensemble rows: **{LABEL_WF}**, members and weights fitted "
        "on each training window.",
        "",
        "Accounting: ensembles are separate books (one per member). Normalized ensembles have "
        "weights summing to one contract-equivalent: a research construct (fractional "
        "contracts), **not executable**, used for scale-free comparison (Sharpe, % per month). "
        "The executable version is one separately funded account per member (one contract "
        "each): see the capital and taxes page. In a single account B3 nets WIN positions, so "
        "separate books in one account are not executable; netting is not simulated (diagnostic "
        "only, below).",
        "",
        "## Diversification diagnostics (5m baselines)",
        "",
        _img(directory, path, "correlation matrix"),
        "",
        "Weekly correlation:",
        "",
        _table(["", *names], [[i, *[num(weekly.at[i, j]) for j in names]] for i in names]),
        "",
        "Co-loss: share of row member's worst-decile days on which the column member also lost:",
        "",
        _table(["", *names], [[i, *[pct(co.at[i, j], 0) for j in names]] for i in names]),
        "",
        f"Rolling 126-session mean pairwise correlation: min {num(roll.min())}, median "
        f"{num(roll.median())}, max {num(roll.max())}.",
        "",
        "## Bar-level positions of the 7 baselines (separate books)",
        "",
        _table(["Measure", "Value"], [
            ["Bars with no member in the market", pct(flat_share, 1)],
            ["Bars with members on opposite sides", pct(conflict, 1)],
            ["Margin a netted account would save (in-market bars)", pct(margin_saving, 1)],
            ["Executions a netted account would save", pct(1 - exec_net / exec_gross, 1)
             if exec_gross else "n/a"],
            ["Lowest portfolio P&L at the bars' adverse extremes (R$)", brl(port_min)],
            ["Sum of the members' own lowest P&L (R$, a conservative bound)", brl(member_min)],
        ], align="lr"),
        "",
        "The portfolio's lowest point is not the sum of the members' lowest points: they occur "
        "at different times.",
        "",
        f"Taxes, one taxpayer vs one per member (economic, development): combined "
        f"R$ {taxes['combined']:,.0f}, standalone R$ {taxes['standalone']:,.0f}. Standalone "
        "taxation pays at least as much (losses cannot offset across taxpayers), so "
        "separate-account executable runs taxed on their own are conservative (over-reserve "
        f"R$ {taxes['standalone'] - taxes['combined']:,.0f}).",
        "",
        "## Ensembles, walk-forward",
        "",
        _procedure_table(dev.evaluation.loc[list(ENSEMBLES)]),
        "",
        "Members (weights) fitted on the whole development period, frozen for 2025 onwards:",
        "",
        _table(["Ensemble", "Members"],
               [[ENSEMBLES[k], ", ".join(f"{dev.run_label(r)} ({w:.2f})" for r, w in v.items())
                 or "none"] for k, v in dev.weights.items()], align="ll"),
        "",
    ]
    dev.extra["ensemble_diag"] = {"conflict": conflict, "margin_saving": margin_saving,
                                  "median_corr": float(roll.median())}
    out = directory / "ensembles.md"
    out.write_text("\n".join(lines), encoding="utf-8")
    return out


# --------------------------------------------------------------------------- walk-forward page


def write_walk_forward(dev: Development, directory: Path) -> Path:
    fig = directory / "figures"
    ev = dev.evaluation
    folds = [o.fold for o in dev.outputs]
    ft = fold_table(dev.outputs)
    procedure_count = len(ev)
    lines = [
        "# Walk-forward evaluation (development 2022-2024)",
        "",
        f"Evidence label: **{LABEL_WF}**. Expanding training windows from 2022-01-01; test "
        "folds:",
        "",
        _table(["Fold", "Training", "Test"],
               [[f.name, f"{f.train_start} -> {f.train_end}", f"{f.start} -> {f.end}"]
                for f in folds], align="lll"),
        "",
        "Fitted on each training window only: the plateau selection (minimum activity "
        f"{200 / 36:.1f} trades per month), tercile edges and the regime gate, session-rule "
        "and suspension thresholds, the volatility-stop choice, ensemble members and weights. "
        "Nothing selected on the whole development period (the frozen candidates of "
        "`selection.json`, the in-sample stop/target grids) enters any fold.",
        "",
        "Each procedure is compared with its reference on the same sessions (paired stationary "
        "block bootstrap: the same resampled sessions for both series; automatic block length, "
        "and 5 and 21 sessions). Per-family procedures are compared with the family's baseline; "
        "ensembles with the equal-weight ensemble. After-tax: the joined series is one "
        "continuous taxpayer (losses carried across folds); the after-tax difference "
        "resamples calendar months and recomputes the tax on every path.",
        "",
        f"**{procedure_count} procedures** were evaluated (researcher degrees of freedom: the "
        "families of rules, features and grids were designed after seeing development and "
        "aggregate 2025-2026 results; the rules were written down before any of these numbers "
        "was computed).",
        "",
        "## All procedures",
        "",
        _procedure_table(ev),
        "",
        "## Per fold (net per month, R$)",
        "",
        _table(["Procedure", *ft.columns], [[key_label(k), *[brl(v) for v in row]]
                                            for k, row in ft.iterrows()]),
        "",
        "## Fits per fold (selection)",
        "",
        _table(["Family", *[f.name for f in folds], "Full development (frozen)"],
               [[SHORT[fam], *[(f"`{dev.run_label(o.fits[fam].selected)}`"
                                if o.fits[fam].selected else "none") for o in dev.outputs],
                 f"`{dev.run_label(dev.fits[fam].selected)}`" if dev.fits[fam].selected
                 else "none"] for fam in STRATEGY_ORDER], align="llllll"),
        "",
    ]
    short = {"ens_equal": "Equal weight", "ens_inverse_vol": "Inverse vol",
             "ens_selected": "Selections", "ens_positive": "Positive training Sharpe",
             "ens_trend_reversion": "Trend / reversion"}
    colors = {short[k]: rf.SERIES[i] for i, k in enumerate(ENSEMBLES)}
    path = rf.cumulative_chart({short[k]: dev.series[k] for k in ENSEMBLES}, colors,
                               "Ensembles, joined walk-forward test folds (normalized, one "
                               "contract-equivalent)", fig / "wf_ensembles.png",
                               boundaries=[f.start for f in folds[1:]])
    lines += [_img(directory, path, "ensembles walk-forward"), ""]
    fams = {STRATEGY_LABELS[f]: dev.series[f"{f}|baseline"] for f in STRATEGY_ORDER}
    path = rf.cumulative_chart(fams, STRATEGY_COLORS, "Baselines, joined walk-forward test "
                               "folds (one contract)", fig / "wf_baselines.png",
                               boundaries=[f.start for f in folds[1:]])
    lines += [_img(directory, path, "baselines walk-forward"), ""]
    out = directory / "walk_forward.md"
    out.write_text("\n".join(lines), encoding="utf-8")
    return out


# --------------------------------------------------------------------------- capital & taxes


def capital_rows(view: StoreView, items: list[tuple[str, str]], scale: dict | None = None
                 ) -> pd.DataFrame:
    rows = []
    for label, rid in items:
        d = view.daily_of(rid)
        t = view.trades(rid)
        net = view.series(rid)
        tax = an.after_tax_series(net)
        before = an.capital_profile(d, t)
        after = an.capital_profile(d, t, tax_cash=tax["cash_flows"])
        months = len(net) / an.SESSIONS_PER_MONTH
        rows.append({
            "label": label, "per_month": net.sum() / months,
            "after_tax_econ": tax["economic_net"] / months,
            "after_tax_cash": tax["cash_net"] / months,
            "refund": tax["refund_receivable"], "owed_after": tax["owed_after"],
            "req_before": before["required_capital"], "req_after": after["required_capital"],
            "exh_close": before["exhausted_close"], "exh_adverse": before["exhausted_adverse"],
            "exh_after": after["exhausted_adverse"], "short_entry": before["shortfall_entry"],
            "max_dd": before["max_dd"], "min_equity": after["min_equity"],
            "return_on_required": (tax["economic_net"] / months / after["required_capital"]
                                   if after["required_capital"] > 0 else np.nan),
        })
    return pd.DataFrame(rows).set_index("label")


def _capital_table(t: pd.DataFrame) -> str:
    def d(x):
        return "never" if x is None or pd.isna(x) else str(pd.Timestamp(x).date())
    return _table(
        ["Configuration", "Per month pre-tax", "After tax (economic)", "After tax (cash)",
         "Required capital pre-tax", "Required capital after tax (cash)",
         "Return / month on required", "R$ 10k exhausted (adverse)", "First entry short of "
         "margin", "Max DD (R$)", "Max DD % of 10k"],
        [[f"`{i}`", brl(r.per_month), brl(r.after_tax_econ), brl(r.after_tax_cash),
          brl(r.req_before), brl(r.req_after), pct(r.return_on_required),
          d(r.exh_adverse), d(r.short_entry), brl(r.max_dd), pct(r.max_dd / an.INITIAL, 1)]
         for i, r in t.iterrows()])


def write_capital_taxes(dev: Development, directory: Path, executable: str = "") -> Path:
    view = dev.view
    items = [(f"baseline {SHORT[f]} 5m", r) for f, r in dev.baseline_ids("5m").items()]
    items += [(f"frozen {r.slug} {r.timeframe}", r.run_id) for r in dev.frozen.itertuples()
              if r.timeframe == "5m"]
    items += [(f"baseline {SHORT[f]} 1m", r) for f, r in dev.baseline_ids("1m").items()]
    items = [(label, rid) for label, rid in items if rid in view.net.columns]
    cap = capital_rows(view, items)
    dev.extra["capital"] = cap
    sma = dev.frozen.sort_values("score", ascending=False).iloc[0]
    tax = an.after_tax_series(view.series(sma.run_id))["table"]
    yearly = tax.groupby(tax.index.year).agg(
        net=("net_pretax", "sum"), tax_due=("tax_due", "sum"), irrf=("irrf_withheld", "sum"),
        darf=("darf_paid", "sum"), refund=("irrf_refund", "sum"),
        carry=("loss_carry_out", "last"))
    lines = [
        "# Capital and taxes",
        "",
        "Two result types are kept apart everywhere:",
        "",
        "- **Hypothetical (unconstrained)**: research runs with the margin check off, one "
        "contract on every signal whatever the equity. Sessions are then independent, so these "
        "are the series every analysis uses. Equity may go negative.",
        "- **Executable with R$ 10,000**: engine runs with the margin check on (R$ 155 per "
        "contract) and, after tax, IRRF and DARF leaving cash during the run before later "
        "margin decisions (the refund is never counted as cash).",
        "",
        "Capital quantities (cash basis; 'after tax' subtracts the tax cash flows):",
        "",
        "- **R$ 10k exhausted**: first session whose equity reaches zero at the bars' adverse "
        "extremes (a bound: closes understate intrabar lows).",
        "- **First entry short of margin**: where executable trading with R$ 10,000 would "
        "stop. (Margin calls while holding are not modelled.)",
        "- **Required capital**: the smallest initial capital with every entry funded and "
        "equity always positive: max(margin x contracts - cumulative P&L before each entry, "
        "-cumulative P&L at the adverse extremes).",
        "- **Max drawdown** is shown separately: it is not a capital requirement (a deep "
        "drawdown after large gains threatens no capital).",
        "",
        "Taxes (IN RFB 1.585/2015 arts. 56, 65; see `taxes.py`): 20% of the monthly net "
        "day-trade result, losses carried forward indefinitely, 1% IRRF on each profitable "
        "session (credited within the calendar year, refundable through the annual return "
        "afterwards), DARF paid on the last business day of the following month, DARF below "
        "R$ 10 deferred. Economic after-tax = pre-tax - tax accrued; cash after-tax also "
        "leaves out the year-end refund receivable and DARFs due after the period. Each period "
        "evaluated on its own starts with zero balances.",
        "",
        f"## Hypothetical, {LABEL_IS}",
        "",
        _capital_table(cap),
        "",
        f"### Tax by year: `{sma.slug} {sma.timeframe}` (frozen candidate, hypothetical, "
        "development)",
        "",
        _table(["Year", "Net pre-tax", "Tax accrued", "IRRF withheld", "DARF paid",
                "IRRF refund receivable", "Loss carried out"],
               [[str(y), brl(r.net), brl(r.tax_due), brl(r.irrf), brl(r.darf), brl(r.refund),
                 brl(r.carry)] for y, r in yearly.iterrows()]),
        "",
    ]
    if executable:
        lines += [executable]
    out = directory / "capital_and_taxes.md"
    out.write_text("\n".join(lines), encoding="utf-8")
    return out


# --------------------------------------------------------------------------- verification


def verification_table(dev: Development, data: pd.DataFrame) -> pd.DataFrame:
    """Post-hoc rules vs direct engine runs on representative configurations (development)."""
    from nexus_trade.robustness import engine_daily

    view = dev.view
    base5 = dev.baseline_ids("5m")
    rows = []
    sessions = view.sessions
    for fam in ("moving_average_crossover", "bollinger_reversion", "opening_range_breakout"):
        rid = base5[fam]
        exp = view.meta[view.meta["run_id"] == rid]["experiment"].iloc[0]
        trades = view.trades(rid)
        for lim, n in ((100.0, None), (None, 2)):
            res = engine_daily(exp.with_(daily_loss_limit=lim, max_consecutive_losses=n),
                               data, DEV)
            eng = an.daily_from_trades(res.trades, sessions)
            post = an.daily_from_trades(an.trades_after_session_limits(trades, lim, n),
                                        sessions)
            rows.append({"config": dev.run_label(rid), "rule": _rule_text((lim, n)),
                         "sessions": len(sessions),
                         "max_diff": float((eng - post).abs().max())})
    rid = base5["moving_average_crossover"]
    exp = view.meta[view.meta["run_id"] == rid]["experiment"].iloc[0]
    base = view.series(rid)
    fit = dev.fits["moving_average_crossover"]
    gate = fit.gate or {"feature": "vol20", "enabled": [0.0, 1.0]}

    gated = gate_series(base, dev.ctx.features, gate, fit.edges)
    on = gate_series(pd.Series(1.0, index=base.index), dev.ctx.features, gate, fit.edges)
    off = set(base.index[on == 0])
    res = engine_daily(exp, data, DEV, off=off)
    eng = an.daily_from_trades(res.trades, sessions)
    rows.append({"config": dev.run_label(rid), "rule": f"gate {_gate_text(gate)}",
                 "sessions": len(sessions), "max_diff": float((eng - gated).abs().max())})
    susp = base.where(an.suspension_mask(base, 20), 0.0)
    off = set(base.index[~an.suspension_mask(base, 20)])
    res = engine_daily(exp, data, DEV, off=off)
    eng = an.daily_from_trades(res.trades, sessions)
    rows.append({"config": dev.run_label(rid), "rule": "suspension 20 sessions",
                 "sessions": len(sessions), "max_diff": float((eng - susp).abs().max())})
    return pd.DataFrame(rows)


def write_json(obj, path: Path) -> None:
    path.write_text(json.dumps(obj, indent=1, default=str), encoding="utf-8")


# --------------------------------------------------------------------------- seen holdout


LABEL_HOLD = "seen holdout (2025-01-01 to 2026-12-16; not a clean test)"


def context_for(view: StoreView, groups: dict[str, list[str]], features: pd.DataFrame
                ) -> Context:
    meta = view.meta
    ok = meta[meta["status"] == "ok"]
    in_universe = set().union(*[groups[g] for g in SELECTION_GROUPS])
    baselines, universe = {}, {}
    for fam in STRATEGY_ORDER:
        rows = meta[meta["run_id"].isin(groups["baseline"]) & (meta["strategy"] == fam)
                    & (meta["timeframe"] == "5m")]
        baselines[fam] = rows["run_id"].iloc[0]
        universe[fam] = ok[ok["run_id"].isin(in_universe) & (ok["strategy"] == fam)
                           & (ok["timeframe"] == "5m")]["run_id"].tolist()
    vol_ids: dict[str, dict] = {}
    for exp in vol_stop_experiments():
        vol_ids.setdefault(exp.strategy, {})[(exp.stop_range_k, exp.target_range_mult)] = \
            store_run_id(exp)
    feats = features if view.until is None else features[features.index <= view.until]
    return Context(view, baselines, universe, vol_ids, feats)


@dataclass
class Holdout:
    view: StoreView
    ctx: Context
    fits: dict
    weights: dict
    hold_series: dict
    dev_series: dict
    evaluation: pd.DataFrame
    dev_evaluation: pd.DataFrame
    wf_outputs: list
    wf_evaluation: pd.DataFrame
    freeze: dict
    executable: pd.DataFrame | None = None
    exec_check: pd.DataFrame | None = None


def build_holdout(sessions, features: pd.DataFrame, groups: dict[str, list[str]],
                  refinements_path: Path, freeze: dict, reps: int = 2000,
                  study: str = "win") -> Holdout:
    from nexus_trade.robustness import HOLD, fit_from_description

    view = StoreView.open(sessions, until=None, study=study)
    ctx = context_for(view, groups, features)
    ref = json.loads(Path(refinements_path).read_text(encoding="utf-8"))
    fits = {f: fit_from_description(d, f) for f, d in ref["families"].items()}
    weights = ref["ensembles"]
    full = all_series(ctx, fits, weights)
    hold = {k: an.window(s, HOLD.start, HOLD.end) for k, s in full.items()}
    devs = {k: an.window(s, DEV.start, DEV.end) for k, s in full.items()}
    folds = an.half_year_folds(str(HOLD.start), str(HOLD.end), str(DEV.start))
    outputs = walk_forward(ctx, folds)
    return Holdout(view, ctx, fits, weights, hold, devs, evaluate(hold, None, reps),
                   evaluate(devs, None, reps), outputs, evaluate(joined(outputs), outputs, reps),
                   freeze)


def executable_specs(h: Holdout, selection_path: Path) -> list[dict]:
    """Engine runs with margin on (R$ 10,000) and taxes in the cash flow: baselines, the frozen
    5m candidates and each frozen refinement, on development and on the holdout."""
    from nexus_trade.research import experiment_from_record
    from nexus_trade.robustness import HOLD, frozen_selection

    meta = h.view.meta
    exp_of = dict(zip(meta["run_id"], meta["experiment"], strict=True))
    frozen5 = {s["experiment"]["strategy"]: experiment_from_record(s["experiment"])
               for s in frozen_selection(selection_path) if s["experiment"]["timeframe"] == "5m"}
    specs = []
    for split in (DEV, HOLD):
        sessions = [s for s in h.view.sessions if split.start <= s <= split.end]
        for fam, fit in h.fits.items():
            base = exp_of[fit.baseline]
            paper = h.view.series(fit.baseline)
            on_gate = gate_series(pd.Series(1.0, index=paper.index), h.ctx.features, fit.gate,
                                  fit.edges)
            gate_off = {s for s in sessions if on_gate.get(s, 1.0) == 0}
            susp = (an.suspension_mask(paper, fit.suspension) if fit.suspension
                    else pd.Series(True, index=paper.index))
            susp_off = {s for s in sessions if not susp.get(s, True)}
            lim, n = fit.session_rule
            variants = {"baseline": (base, None), "frozen candidate": (frozen5.get(fam), None),
                        "selected": (exp_of.get(fit.selected), None),
                        "session rule": (base.with_(daily_loss_limit=lim,
                                                    max_consecutive_losses=n), None),
                        "vol stop": (exp_of.get(fit.vol_stop_id, base), None),
                        "gated": (base, gate_off), "suspension": (base, susp_off)}
            for name, (exp, off) in variants.items():
                if exp is None:
                    continue
                for taxed in (True, False) if name in ("baseline", "frozen candidate") else (
                        True,):
                    specs.append({"split": split, "family": fam, "variant": name,
                                  "taxed": taxed, "off": off or set(),
                                  "exp": exp.with_(enforce_margin=True, taxes_in_cash=taxed)})
    return specs


def _exec_task(spec: dict) -> dict:
    from nexus_trade.research import _WORKER_DATA
    from nexus_trade.robustness import engine_daily

    res = engine_daily(spec["exp"], _WORKER_DATA["5m"], spec["split"], off=spec["off"])
    p, o = res.portfolio, res.orders
    initial = res.config.initial_capital
    refused = o[(o["status"] == "cancelled") & o["reason"].str.contains("margin", na=False)]
    low = p["equity_low"]
    exhausted = p.index[low <= 0]
    sessions = p["session"].nunique()
    daily = res.trades.groupby("session")["net_pnl"].sum()
    return {"split": spec["split"].name, "family": spec["family"], "variant": spec["variant"],
            "taxed": spec["taxed"], "slug": spec["exp"].slug,
            "net": float(p["equity"].iloc[-1] - initial),
            "per_month": float(p["equity"].iloc[-1] - initial)
            / (sessions / an.SESSIONS_PER_MONTH),
            "taxes_paid": float(p["cum_taxes"].iloc[-1]), "trades": len(res.trades),
            "refused": len(refused),
            "first_refusal": refused["signal_time"].min() if len(refused) else None,
            "exhausted": exhausted[0] if len(exhausted) else None,
            "min_equity": float(low.min()),
            "max_dd": an.max_drawdown_brl(p.groupby("session")["equity"].last().diff().fillna(
                p.groupby("session")["equity"].last().iloc[0] - initial)),
            "daily": daily.to_dict()}


def run_executable(h: Holdout, data5: pd.DataFrame, selection_path: Path, workers: int = 4
                   ) -> pd.DataFrame:
    from concurrent.futures import ProcessPoolExecutor

    from nexus_trade.research import _init_worker

    specs = executable_specs(h, selection_path)
    with ProcessPoolExecutor(max_workers=workers, initializer=_init_worker,
                             initargs=({"5m": data5},)) as pool:
        rows = list(pool.map(_exec_task, specs, chunksize=2))
    table = pd.DataFrame(rows)
    h.executable = table
    # executable without taxes == hypothetical until the first entry refused for margin
    checks = []
    for r in table[(table["variant"] == "baseline") & ~table["taxed"]].itertuples():
        rid = h.fits[r.family].baseline
        paper = h.view.series(rid)
        split = DEV if r.split == "development" else None
        if split is None:
            from nexus_trade.robustness import HOLD
            split = HOLD
        paper = an.window(paper, split.start, split.end)
        ex = pd.Series(r.daily).reindex(paper.index, fill_value=0.0)
        stop = None if r.first_refusal is None or pd.isna(r.first_refusal) else pd.Timestamp(
            r.first_refusal).date()
        upto = paper.index < stop if stop is not None else np.ones(len(paper), dtype=bool)
        checks.append({"family": SHORT[r.family], "split": r.split,
                       "sessions_compared": int(upto.sum()),
                       "first_refusal": stop,
                       "max_diff": float((ex[upto] - paper[upto]).abs().max())
                       if upto.any() else 0.0})
    h.exec_check = pd.DataFrame(checks)
    return table


def executable_section(h: Holdout) -> str:
    t = h.executable
    if t is None:
        return ""

    def d(x):
        return "never" if x is None or pd.isna(x) else str(pd.Timestamp(x).date())

    lines = ["## Executable with R$ 10,000 (engine, margin on)", "",
             "One account per configuration, R$ 10,000, one contract, R$ 155 margin checked at "
             "each entry; 'after tax' runs pay IRRF and DARF from cash during the run, before "
             "later margin checks (DARFs due after the period end are not deducted; the "
             "year-end IRRF refund is never cash). Development runs are in-sample; holdout "
             "runs are the seen holdout. Each period starts from R$ 10,000 and zero tax "
             "balances.", ""]
    for split in ("development", "holdout"):
        sub = t[t["split"] == split]
        lines += [f"### {split}", "",
                  _table(["Family", "Variant", "Tax", "Configuration", "Net (R$)", "Per month",
                          "Taxes paid", "Trades", "Entries refused (margin)", "First refusal",
                          "Equity <= 0", "Min equity"],
                         [[SHORT[r.family], r.variant, "after" if r.taxed else "before",
                           f"`{r.slug}`", brl(r.net), brl(r.per_month), brl(r.taxes_paid),
                           r.trades, r.refused, d(r.first_refusal), d(r.exhausted),
                           brl(r.min_equity)] for r in sub.itertuples()]), ""]
    base = t[(t["variant"] == "baseline") & t["taxed"]]
    for split in ("development", "holdout"):
        sub = base[base["split"] == split]
        exhausted = int(sub["exhausted"].notna().sum())
        lines += [f"Separate-account ensemble (7 baselines, one R$ 10,000 account each, "
                  f"R$ 70,000 in total), {split}, after tax: total net R$ "
                  f"{sub['net'].sum():,.0f} (R$ {sub['per_month'].sum():,.0f} per month, "
                  f"{sub['per_month'].sum() / 70_000:.2%} of R$ 70,000); accounts that "
                  f"reached zero equity: {exhausted} of {len(sub)}; accounts with refused "
                  f"entries: {int((sub['refused'] > 0).sum())}.", ""]
    if h.exec_check is not None and len(h.exec_check):
        c = h.exec_check
        lines += ["Check: executable runs before tax equal the hypothetical runs, session by "
                  "session, until the first entry refused for margin:", "",
                  _table(["Family", "Period", "Sessions compared", "First refusal",
                          "Max abs diff (R$)"],
                         [[r.family, r.split, r.sessions_compared, d(r.first_refusal),
                           f"{r.max_diff:.6f}"] for r in c.itertuples()]), ""]
    return "\n".join(lines)


def _compare_table(dev_ev: pd.DataFrame, hold_ev: pd.DataFrame, keys) -> str:
    rows = []
    for k in keys:
        a, b = dev_ev.loc[k], hold_ev.loc[k]
        rows.append([key_label(k), brl(a.pnl_per_month), brl(b.pnl_per_month),
                     interval(b.ci_lo, b.ci_hi), pct(a.return_per_month), pct(b.return_per_month),
                     num(a.sharpe), num(b.sharpe), brl(a.after_tax_per_month),
                     brl(b.after_tax_per_month),
                     f"{brl(b.diff_auto)} {interval(b.diff_lo_auto, b.diff_hi_auto)}"
                     if "diff_auto" in b and pd.notna(b.get("diff_auto")) else "-"])
    return _table(["Procedure (frozen)", "Dev / month", "Holdout / month", "Holdout 95% CI",
                   "Dev %", "Holdout %", "Dev Sharpe", "Holdout Sharpe", "Dev after tax",
                   "Holdout after tax", "Holdout diff vs reference [CI]"], rows)


def write_seen_holdout(h: Holdout, dev_frozen: pd.DataFrame, directory: Path) -> Path:
    from nexus_trade.robustness import HOLD

    fig = directory / "figures"
    view = h.view
    lines = [
        "# Seen holdout: 2025-01-01 to 2026-12-16",
        "",
        f"Evidence label: **{LABEL_HOLD}**. The aggregate 2025-2026 results of the 7 baselines "
        "and of the 14 frozen candidates were viewed on 2026-12-18, before the refinements "
        "were designed. A positive result here is consistent with a refinement but is not "
        "independent confirmation. Only the original frozen selection had a clean holdout.",
        "",
        f"Refinements frozen in `refinements.json` (SHA-256 `{h.freeze['sha256'][:16]}...`, "
        f"commit {h.freeze['commit']}) before this page was computed; this run checked that "
        "the file is committed unchanged.",
        "",
        "## Frozen procedures: development (in-sample fit) vs seen holdout, per month",
        "",
        "Hypothetical (unconstrained) results, one contract; each period taxed on its own from "
        "zero balances.",
        "",
        _compare_table(h.dev_evaluation, h.evaluation, list(h.evaluation.index)),
        "",
    ]
    table = pd.DataFrame({"development": h.dev_evaluation["return_per_month"],
                          "holdout": h.evaluation["return_per_month"]})
    keys = [f"{f}|baseline" for f in STRATEGY_ORDER] + list(ENSEMBLES)
    sub = table.loc[keys].set_axis([key_label(k) for k in keys])
    path = rf.period_chart(sub, ("development", "holdout"), "Return per month on R$ 10,000: "
                           "development vs seen holdout (hypothetical)", "% per month",
                           fig / "hold_baselines.png")
    lines += [_img(directory, path, "development vs holdout"), ""]
    # frozen candidates of the original study
    rows = []
    for r in dev_frozen.itertuples():
        if r.run_id not in view.net.columns:
            continue
        s = view.series(r.run_id)
        a, b = an.window(s, DEV.start, DEV.end), an.window(s, HOLD.start, HOLD.end)
        sa, sb = an.series_stats(a), an.series_stats(b)
        ci = an.bootstrap_ci(b.to_numpy(), None, 2000)
        rows.append([f"`{r.slug}`", r.timeframe, brl(sa["pnl_per_month"]),
                     brl(sb["pnl_per_month"]), interval(ci["pnl_lo"], ci["pnl_hi"]),
                     num(sa["sharpe"]), num(sb["sharpe"]),
                     brl(an.after_tax_series(b)["economic_net"] / sb["months"])])
    lines += ["## Original frozen candidates (selection.json), hypothetical", "",
              "The same configurations as the margin-constrained table of the original study, "
              "now without the margin truncation.", "",
              _table(["Configuration", "Bars", "Dev / month", "Holdout / month",
                      "Holdout 95% CI", "Dev Sharpe", "Holdout Sharpe", "Holdout after tax"],
                     rows), ""]
    lines += ["## Walk-forward continued through 2025-2026", "",
              "Folds 2025H1-2026H2, every procedure refit on all sessions before each fold "
              "(training includes the development period and earlier holdout folds). The "
              "2026H2 fold ends on 2026-12-16.", "",
              _procedure_table(h.wf_evaluation), ""]
    ft = fold_table(h.wf_outputs)
    lines += ["Per fold (net per month, R$):", "",
              _table(["Procedure", *ft.columns], [[key_label(k), *[brl(v) for v in row]]
                                                  for k, row in ft.iterrows()]), ""]
    fams = {STRATEGY_LABELS[f]: h.hold_series[f"{f}|baseline"] for f in STRATEGY_ORDER}
    path = rf.cumulative_chart(fams, STRATEGY_COLORS, "Baselines, seen holdout (hypothetical, "
                               "one contract)", fig / "hold_cumulative.png")
    lines += [_img(directory, path, "holdout cumulative"), ""]
    lines += [executable_section(h)]
    out = directory / "seen_holdout.md"
    out.write_text("\n".join(lines), encoding="utf-8")
    return out


# --------------------------------------------------------------------------- data and splits


def write_data_and_splits(features: pd.DataFrame, view: StoreView, baselines: dict,
                          directory: Path) -> Path:
    from nexus_trade.robustness import HOLD

    fig = directory / "figures"
    f = features[(features.index >= DEV.start) & (features.index <= HOLD.end)].copy()
    f["year"] = [d.year for d in f.index]
    yearly = f.groupby("year").agg(
        sessions=("day_range", "size"), day_range=("day_range", "median"),
        trend_days=("trend_day", lambda x: (x > 0.5).mean()),
        up_days=("direction", lambda x: (x > 0).mean()),
        abs_gap=("gap", lambda x: x.abs().median()),
        short_sessions=("short_session", "mean"), level=("index_level", "mean"))
    vol = f.groupby("year")["volume20"].median()
    yearly["volume"] = vol / vol.iloc[0]
    is_dev = f.index <= DEV.end
    ks_rows = []
    for col, label in (("day_range", "day range % of price"), ("trend_day", "trend-day measure"),
                       ("gap", "opening gap / average range"),
                       ("range_expansion", "previous-day range expansion"),
                       ("vol20", "20-session average range %"), ("direction", "direction")):
        a, b = f.loc[is_dev, col].dropna(), f.loc[~is_dev, col].dropna()
        ks = stats.ks_2samp(a, b)
        ks_rows.append([label, num(a.median(), 4), num(b.median(), 4), num(ks.statistic, 3),
                        f"{ks.pvalue:.3g}"])
    trades_year = {}
    for fam, rid in baselines.items():
        d = view.daily_of(rid)
        yrs = pd.Series([s.year for s in d["session"]], index=d.index)
        trades_year[SHORT[fam]] = d.groupby(yrs)["trades"].sum() / (
            d.groupby(yrs).size() / an.SESSIONS_PER_MONTH)
    ty = pd.DataFrame(trades_year)
    lines = [
        "# Data and splits: how representative are the periods?",
        "",
        "Market descriptors per year from the 5m WIN$N bars (continuous series, contract rolls "
        "marked; the opening gap is not defined on roll sessions). Development = 2022-2024, "
        "seen holdout = 2025-01-01 to 2026-12-16.",
        "",
        _table(["Year", "Sessions", "Median day range", "Trend days (>0.5)", "Up days",
                "Median abs gap (avg ranges)", "17:55 sessions", "Mean index level",
                "Volume (vs 2022)"],
               [[str(y), int(r.sessions), pct(r.day_range), pct(r.trend_days, 0),
                 pct(r.up_days, 0), num(r.abs_gap), pct(r.short_sessions, 0), brl(r.level),
                 num(r.volume)] for y, r in yearly.iterrows()]),
        "",
        "Development vs holdout distributions (two-sample Kolmogorov-Smirnov; sessions are not "
        "independent, so p-values are indicative only):",
        "",
        _table(["Descriptor", "Development median", "Holdout median", "KS statistic",
                "p-value"], ks_rows),
        "",
        "Signal frequency, trades per month per year (5m baselines, hypothetical):",
        "",
        _table(["Year", *ty.columns], [[str(y), *[num(v, 1) for v in row]]
                                       for y, row in ty.iterrows()]),
        "",
        "Structural differences that matter for interpretation:",
        "",
        "- **Session length**: sessions closing at 17:55 (US daylight saving) are "
        f"{f.loc[is_dev, 'short_session'].mean():.0%} of development (see the table: none "
        "from 2024 on in this data, per the session-hours rule) and absent from the holdout, "
        "so the entry cutoff and flattening (relative to the close) differ by 30 minutes.",
        "- **Index level**: yearly means from "
        f"{yearly.loc[yearly.index <= DEV.end.year, 'level'].min():,.0f} to "
        f"{yearly.loc[yearly.index <= DEV.end.year, 'level'].max():,.0f} points in "
        f"development vs {yearly.loc[yearly.index > DEV.end.year, 'level'].min():,.0f} to "
        f"{yearly.loc[yearly.index > DEV.end.year, 'level'].max():,.0f} in the holdout: "
        "fixed-point stops, targets and slippage are relatively smaller later; the "
        "volatility-scaled exits address this.",
        "- **Costs**: the 2.5-point slippage was measured on 2026 quotes and applied to every "
        "year.",
        "",
        "The walk-forward folds (2023H1-2024H2, then 2025H1-2026H2) give eight half-year test "
        "periods instead of one split; they are the primary evidence.",
        "",
    ]
    path = _range_box_chart(f, fig / "data_day_range.png")
    lines += [_img(directory, path, "day range by year"), ""]
    out = directory / "data_and_splits.md"
    out.write_text("\n".join(lines), encoding="utf-8")
    return out


def _range_box_chart(f: pd.DataFrame, path: Path) -> Path:
    fig, ax = rf._figure("Daily range as % of price, per year (5m WIN$N)", "% of price",
                         height=3.4)
    years = sorted(f["year"].unique())
    data = [f.loc[f["year"] == y, "day_range"].dropna().to_numpy() * 100 for y in years]
    parts = ax.boxplot(data, tick_labels=[str(y) for y in years], patch_artist=True,
                       showfliers=False, widths=0.5)
    for box in parts["boxes"]:
        box.set_facecolor(rf.BLUE)
        box.set_alpha(0.55)
        box.set_edgecolor(rf.BLUE)
    for median in parts["medians"]:
        median.set_color(rf.INK)
    ax.grid(axis="x", visible=False)
    return rf._save(fig, path)


# --------------------------------------------------------------------------- summary


def evidence_profiles(dev: Development, h: Holdout | None) -> str:
    st = dev.extra.get("statistics")
    pbo_rows, _ = pbo_tables(dev)
    yr = yearly_tables(dev)
    cap = dev.extra.get("capital")
    rows = []
    for fam in STRATEGY_ORDER:
        base_key = f"{fam}|baseline"
        ev = dev.evaluation
        fam_keys = [k for k in ev.index if k.startswith(fam + "|") and k != base_key]
        best = max(fam_keys, key=lambda k: ev.at[k, "pnl_per_month"])
        b = ev.loc[base_key]
        frozen = dev.frozen[(dev.frozen["strategy"] == fam) & (dev.frozen["timeframe"] == "5m")]
        dsr = pbo = rank = be = conc = req = "n/a"
        if st is not None and len(frozen):
            label = f"frozen {frozen.iloc[0].slug} 5m"
            if label in st["table"].index:
                r = st["table"].loc[label]
                dsr = num(r.dsr_eff)
                be = num(r.breakeven, 1)
                conc = brl(r.no_top5_days)
        p = pbo_rows[(pbo_rows["family"] == SHORT[fam]) & (pbo_rows["bars"] == "5m")]
        if len(p):
            pbo = num(p.iloc[0].pbo)
        rk = yr["rank"]
        rr_ = rk[(rk["family"] == SHORT[fam]) & (rk["bars"] == "5m")]
        if len(rr_):
            vals = rr_[[c for c in rk.columns if "->" in c]].to_numpy(dtype=float)
            rank = num(np.nanmean(vals))
        if cap is not None:
            lab = f"baseline {SHORT[fam]} 5m"
            if lab in cap.index:
                req = brl(cap.loc[lab, "req_after"])
        hold = "-"
        if h is not None:
            hb = h.evaluation.loc[base_key]
            hold = f"{brl(hb.pnl_per_month)} {interval(hb.ci_lo, hb.ci_hi)}"
        rows.append([SHORT[fam], f"{int(b.folds_positive)}/{int(b.folds)}",
                     f"{brl(b.pnl_per_month)} {interval(b.ci_lo, b.ci_hi)}",
                     f"{key_label(best)}: {brl(ev.at[best, 'diff_auto'])} "
                     f"{interval(ev.at[best, 'diff_lo_auto'], ev.at[best, 'diff_hi_auto'])}",
                     dsr, pbo, rank, be, conc, req, hold])
    return _table(["Family", "WF folds > 0 (baseline)", "WF baseline / month [CI]",
                   "Best WF refinement: diff / month [CI]", "DSR (frozen 5m, eff. N)",
                   "PBO (5m family)", "Year-to-year rank corr.", "Breakeven slippage (pts)",
                   "Net w/o top 5% days (frozen, dev)", "Required capital (baseline, dev)",
                   "Seen holdout baseline / month [CI]"], rows)


def write_summary(dev: Development, h: Holdout | None, directory: Path, findings: list[str],
                  limitations: list[str], directions: list[str], computation: list[str]
                  ) -> Path:
    pages = [("data_and_splits.md", "Data and splits: representativeness of the periods"),
             ("statistics.md", "Statistics: intervals, Deflated Sharpe, PBO, stability, "
              "costs, concentration"),
             ("regimes.md", "Regimes and gating"),
             ("risk_rules.md", "Stop criteria and risk rules, with engine verification"),
             ("ensembles.md", "Ensembles and diversification"),
             ("walk_forward.md", "Walk-forward evaluation of every procedure"),
             ("seen_holdout.md", "Seen holdout 2025-2026 and executable runs"),
             ("capital_and_taxes.md", "Capital requirements and taxes")]
    lines = [
        "# WIN strategy study: robustness evaluation",
        "",
        "Mini Ibovespa futures (WIN$N), 1m and 5m bars, 2022-01-01 to 2026-12-16; one "
        "contract; costs as in the original study (B3 fees R$ 0.25 per contract and side, "
        "2.5 points of slippage per execution). Synthetic data only in the tests; no price "
        "data in this repository.",
        "",
        "Evidence labels used throughout: **development in-sample** (2022-2024, fitted and "
        "evaluated on the same data), **walk-forward out-of-sample** (2023H1-2024H2 test folds, "
        "everything fitted on earlier sessions only), **seen holdout** (2025-2026; its "
        "aggregates were viewed before the refinements were designed: not a clean test), "
        "**forward** (sessions after the freeze commit; none yet).",
        "",
        "## Pages",
        "",
        *[f"- [{title}]({name})" for name, title in pages if (directory / name).exists()
          or name in ("seen_holdout.md", "data_and_splits.md")],
        "",
        "## Findings",
        "",
        *[f"- {x}" for x in findings],
        "",
        "## Evidence profiles (5m)",
        "",
        "No pass/fail: each column is one dimension of evidence; see the pages for intervals "
        "and sample sizes.",
        "",
        evidence_profiles(dev, h),
        "",
        "## Limitations",
        "",
        *[f"- {x}" for x in limitations],
        "",
        "## Promising directions",
        "",
        *[f"- {x}" for x in directions],
        "",
        "## Reproducibility and computation",
        "",
        *[f"- {x}" for x in computation],
        "",
    ]
    out = directory / "summary.md"
    out.write_text("\n".join(lines), encoding="utf-8")
    return out
