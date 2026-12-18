"""WIN robustness study: the experiment sets, the walk-forward procedures and the evaluation.

Stages (see notebooks 04 and 05):

A. ``stage_a_groups``: every configuration of the original study, run once over the full
   period with research accounting (margin off) into the store.
B-D. ``Development``: reads the store up to 2024-12-31 only; fits and evaluates the
   procedures in walk-forward folds; ``freeze`` writes ``refinements.json``.
E. after the freeze commit: ``check_freeze``, the seen holdout and executable runs.
"""

from __future__ import annotations

import hashlib
import json
import math
import subprocess
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

from nexus_trade import analysis as an
from nexus_trade.experiment import Experiment
from nexus_trade.research import (
    STRATEGY_ORDER,
    SelectionRule,
    Split,
    baseline_experiments,
    experiment_from_record,
    experiment_signals,
    experiments_for,
    holding_grid,
    load_index,
    load_store,
    research_accounting,
    risk_grid,
    run_id,
    select_candidates,
    slippage_grid,
    sma_full_grid,
    strategy_presets,
)

STUDY = "win"
FULL = Split("full", date(2022, 1, 1), date(2026, 12, 16))
DEV = Split("development", date(2022, 1, 1), date(2024, 12, 31))
HOLD = Split("holdout", date(2025, 1, 1), date(2026, 12, 16))
TIMEFRAMES = ("5m", "1m")
TREND = ("moving_average_crossover", "ema_crossover", "donchian_breakout",
         "opening_range_breakout")
REVERSION = ("bollinger_reversion", "rsi_reversion", "opening_gap_reversal")
SELECTION_GROUPS = ("baseline", "sma_grid", "presets")
TRADES_PER_MONTH_MIN = 200 / 36  # the original rule (200 trades in 36 months), as a rate
VOL_STOP_GRID = [(k, m) for k in (0.25, 0.5, 1.0) for m in (1.0, 2.0, None)]
SESSION_RULE_GRID = [(None, None)] + [(lim, None) for lim in (50.0, 100.0, 200.0, 400.0)] + [
    (None, n) for n in (2, 3, 5)]
SUSPENSION_GRID = [None, 10, 20, 60]  # trailing window (sessions), threshold 0
FEATURES = ("vol20", "trend20", "range_expansion", "gap", "volume20", "short_session")


def store_run_id(exp: Experiment, split: Split = FULL) -> str:
    return run_id(exp.with_(start=str(split.start), end=str(split.end)), split)


def dev_base() -> Experiment:
    return Experiment.win(str(DEV.start), str(DEV.end))


def frozen_selection(path: str | Path) -> list[dict]:
    return json.loads(Path(path).read_text(encoding="utf-8"))["selected"]


def stage_a_groups(selection_path: str | Path) -> dict[str, list[Experiment]]:
    """Every configuration of the original WIN study, as research runs (margin off)."""
    base = dev_base()
    groups = {
        "baseline": [e.with_(timeframe=tf) for tf in TIMEFRAMES
                     for e in baseline_experiments(base)],
        "sma_grid": [e.with_(timeframe=tf) for tf in TIMEFRAMES
                     for e in experiments_for(base, "moving_average_crossover",
                                              sma_full_grid())],
        "presets": [e.with_(timeframe=tf) for tf in TIMEFRAMES
                    for name, params in strategy_presets().items()
                    if name != "moving_average_crossover"
                    for e in experiments_for(base, name, params)],
        "slippage": [s for e in baseline_experiments(base) for s in slippage_grid(e)],
    }
    selected = sorted(frozen_selection(selection_path), key=lambda s: -s["development_score"])
    top = [experiment_from_record(s["experiment"]) for s in selected
           if s["experiment"]["timeframe"] == "5m"][:2]
    groups["stage2_in_sample"] = [x for e in top for x in risk_grid(e) + holding_grid(e)]
    return {g: [research_accounting(e) for e in exps] for g, exps in groups.items()}


def vol_stop_experiments() -> list[Experiment]:
    """Stage C: volatility-scaled exits on the 5m baselines (defaults fixed before any data)."""
    return [research_accounting(e.with_(stop_range_k=k, target_range_mult=m))
            for e in baseline_experiments(dev_base()) for k, m in VOL_STOP_GRID]


def group_ids(groups: dict[str, list[Experiment]]) -> dict[str, list[str]]:
    return {g: list(dict.fromkeys(store_run_id(e) for e in exps)) for g, exps in groups.items()}


# --------------------------------------------------------------------------- the store, read


def index_meta(index: pd.DataFrame) -> pd.DataFrame:
    """Store index with the experiment fields that the selection rule groups on."""
    meta = index.drop_duplicates("run_id", keep="last").copy()
    exps = meta["record"].map(lambda r: experiment_from_record(json.loads(r)) if r else None)
    for name in ("stop_loss_points", "take_profit_points", "max_holding_minutes",
                 "slippage_points", "stop_range_k", "target_range_mult",
                 "max_entries_per_session"):
        meta[name] = exps.map(lambda e, n=name: getattr(e, n) if e is not None else None)
    meta["experiment"] = exps
    return meta.reset_index(drop=True)


@dataclass
class StoreView:
    """The stored tables up to ``until`` (None: everything; only after the freeze)."""

    meta: pd.DataFrame
    sessions: list
    net: pd.DataFrame
    trades_n: pd.DataFrame
    daily: pd.DataFrame
    until: object
    study: str = STUDY
    _trades: dict = field(default_factory=dict)

    @classmethod
    def open(cls, sessions, until, study: str = STUDY, run_ids=None) -> StoreView:
        meta = index_meta(load_index(study))
        if run_ids is not None:
            meta = meta[meta["run_id"].isin(set(run_ids))]
        # the study period only (bars before it exist for indicator warm-up)
        sessions = [s for s in sessions if s >= FULL.start and (until is None or s <= until)]
        daily = load_store(study, "daily", meta["run_id"], until=until)
        net = an.daily_matrix(daily, sessions, "net")
        trades_n = an.daily_matrix(daily, sessions, "trades")
        return cls(meta, sessions, net, trades_n, daily, until, study)

    def trades(self, rid: str) -> pd.DataFrame:
        if rid not in self._trades:
            self._trades[rid] = load_store(self.study, "trades", [rid], until=self.until)
        return self._trades[rid]

    def daily_of(self, rid: str) -> pd.DataFrame:
        return self.daily[self.daily["run_id"] == rid]

    def series(self, rid: str | None) -> pd.Series:
        if rid is None or rid not in self.net.columns:
            return pd.Series(0.0, index=self.net.index)
        return self.net[rid]

    def bars(self, run_ids) -> pd.DataFrame:
        return load_store(self.study, "bars", run_ids, until=self.until)


# --------------------------------------------------------------------------- procedures


@dataclass
class FamilyFit:
    """Everything fitted for one strategy family on one training window."""

    family: str
    baseline: str
    selected: str | None
    gate: dict | None
    edges: dict
    session_rule: tuple
    suspension: int | None
    vol_stop: tuple | None
    vol_stop_id: str | None


@dataclass
class Context:
    """Precomputed full-length inputs shared by every fold (all causal)."""

    view: StoreView
    baselines: dict[str, str]  # family -> 5m baseline run id
    universe: dict[str, list[str]]  # family -> 5m run ids eligible for selection
    vol_ids: dict[str, dict[tuple, str]]  # family -> {(k, mult): run id}
    features: pd.DataFrame
    session_rule_series: dict[str, dict[tuple, pd.Series]] = field(default_factory=dict)
    suspension_series: dict[str, dict] = field(default_factory=dict)

    def __post_init__(self):
        sessions = self.view.sessions
        for fam, rid in self.baselines.items():
            trades = self.view.trades(rid)
            self.session_rule_series[fam] = {
                rule: an.daily_from_trades(an.trades_after_session_limits(trades, *rule),
                                           sessions)
                for rule in SESSION_RULE_GRID}
            base = self.view.series(rid)
            self.suspension_series[fam] = {
                w: base if w is None else base.where(an.suspension_mask(base, w), 0.0)
                for w in SUSPENSION_GRID}


def _train(series: pd.Series, start, end) -> pd.Series:
    return an.window(series, start, end)


def _best(options: dict, start, end):
    """Option with the highest training Sharpe; ties keep the earlier (simpler) option."""
    best_key, best_sr = None, -np.inf
    for key, s in options.items():
        sr = an.sharpe(_train(s, start, end))
        if np.isfinite(sr) and sr > best_sr + 1e-12:
            best_key, best_sr = key, sr
    return best_key


def gate_series(base: pd.Series, features: pd.DataFrame, gate: dict | None,
                edges: dict) -> pd.Series:
    if gate is None:
        return base
    f = gate["feature"]
    x = features[f].reindex(base.index)
    if f == "short_session":
        bucket = x
    else:
        lo, hi = edges[f]
        bucket = pd.Series(np.where(x.isna(), np.nan, np.where(x <= lo, 0, np.where(
            x <= hi, 1, 2))), index=base.index)
    on = bucket.isna() | bucket.isin(gate["enabled"])  # unknown feature: no gate
    return base.where(on, 0.0)


def fit_family(ctx: Context, fam: str, train_start, train_end) -> FamilyFit:
    view = ctx.view
    base_id = ctx.baselines[fam]
    base = view.series(base_id)
    months = len(_train(base, train_start, train_end)) / an.SESSIONS_PER_MONTH
    # selection: the original plateau rule, minimum activity as a rate
    meta = view.meta[view.meta["run_id"].isin(ctx.universe[fam])]
    results = an.window_results(view.net, view.trades_n, meta, train_start, train_end)
    rule = SelectionRule(metric="sharpe", min_trades=int(round(TRADES_PER_MONTH_MIN * months)),
                         min_profitable_months=0.0, top=1)
    chosen = select_candidates(results, rule)
    selected = chosen["run_id"].iloc[0] if len(chosen) else None
    # regime gate: terciles fitted on the training sessions
    train_feats = an.window(ctx.features, train_start, train_end)
    edges = {f: tuple(float(q) for q in train_feats[f].quantile([1 / 3, 2 / 3]))
             for f in FEATURES if f != "short_session"}
    buckets = pd.DataFrame(index=train_feats.index)
    for f in FEATURES:
        x = train_feats[f]
        if f == "short_session":
            buckets[f] = x
        else:
            lo, hi = edges[f]
            buckets[f] = np.where(x.isna(), np.nan, np.where(x <= lo, 0, np.where(x <= hi, 1, 2)))
    gate = an.choose_gate(_train(base, train_start, train_end).reindex(buckets.index),
                          buckets, FEATURES)
    session_rule = _best(ctx.session_rule_series[fam], train_start, train_end)
    suspension = _best(ctx.suspension_series[fam], train_start, train_end)
    vol_options = {None: base} | {k: view.series(r) for k, r in ctx.vol_ids.get(fam, {}).items()}
    vol_stop = _best(vol_options, train_start, train_end)
    return FamilyFit(fam, base_id, selected, gate, edges, session_rule, suspension, vol_stop,
                     ctx.vol_ids.get(fam, {}).get(vol_stop))


PROCEDURES = {
    "baseline": "Baseline (default parameters)",
    "selected": "Plateau selection on the training window",
    "gated": "Regime gate (one actionable feature, terciles)",
    "session_rule": "Session loss limit / consecutive losses",
    "suspension": "Strategy suspension on trailing paper P&L",
    "vol_stop": "Volatility-scaled stop and target",
}


def family_series(ctx: Context, fit: FamilyFit) -> dict[str, pd.Series]:
    view = ctx.view
    base = view.series(fit.baseline)
    return {
        "baseline": base,
        "selected": view.series(fit.selected),
        "gated": gate_series(base, ctx.features, fit.gate, fit.edges),
        "session_rule": ctx.session_rule_series[fit.family][fit.session_rule],
        "suspension": ctx.suspension_series[fit.family][fit.suspension],
        "vol_stop": base if fit.vol_stop_id is None else view.series(fit.vol_stop_id),
    }


ENSEMBLES = {
    "ens_equal": "Equal weight, 7 baselines",
    "ens_inverse_vol": "Inverse volatility (training), 7 baselines",
    "ens_selected": "Equal weight, per-window selections",
    "ens_positive": "Equal weight, baselines with positive training Sharpe",
    "ens_trend_reversion": "Half trend sleeve, half mean-reversion sleeve",
}


def ensemble_weights(ctx: Context, fits: dict[str, FamilyFit], train_start, train_end
                     ) -> dict[str, dict[str, float]]:
    """Normalized weights (sum 1: one contract-equivalent) per ensemble, fitted on training."""
    base = {f: ctx.baselines[f] for f in STRATEGY_ORDER}
    n = len(base)
    train = an.window(ctx.view.net[list(base.values())], train_start, train_end)
    positive = [r for r in base.values() if an.sharpe(train[r]) > 0]
    selected = [fits[f].selected for f in STRATEGY_ORDER if fits[f].selected]
    out = {
        "ens_equal": {r: 1 / n for r in base.values()},
        "ens_inverse_vol": an.inverse_vol_weights(train),
        "ens_selected": {r: 1 / len(selected) for r in selected} if selected else {},
        "ens_positive": {r: 1 / len(positive) for r in positive} if positive else {},
        "ens_trend_reversion": {base[f]: 0.5 / len(TREND) for f in TREND}
        | {base[f]: 0.5 / len(REVERSION) for f in REVERSION},
    }
    return out


def weighted(view: StoreView, weights: dict[str, float]) -> pd.Series:
    if not weights:
        return pd.Series(0.0, index=view.net.index)
    cols = list(weights)
    return view.net[cols].mul(pd.Series(weights)).sum(axis=1)


@dataclass
class FoldOutput:
    fold: an.Fold
    fits: dict[str, FamilyFit]
    weights: dict[str, dict[str, float]]
    series: dict[str, pd.Series]  # "<family>|<procedure>" or "<ensemble>" -> test series


def fit_all(ctx: Context, train_start, train_end):
    fits = {f: fit_family(ctx, f, train_start, train_end) for f in STRATEGY_ORDER}
    return fits, ensemble_weights(ctx, fits, train_start, train_end)


def all_series(ctx: Context, fits, weights) -> dict[str, pd.Series]:
    out = {}
    for fam, fit in fits.items():
        for proc, s in family_series(ctx, fit).items():
            out[f"{fam}|{proc}"] = s
    for name, w in weights.items():
        out[name] = weighted(ctx.view, w)
    return out


def walk_forward(ctx: Context, folds: list[an.Fold]) -> list[FoldOutput]:
    outputs = []
    for fold in folds:
        fits, weights = fit_all(ctx, fold.train_start, fold.train_end)
        series = {k: an.window(s, fold.start, fold.end)
                  for k, s in all_series(ctx, fits, weights).items()}
        outputs.append(FoldOutput(fold, fits, weights, series))
    return outputs


def joined(outputs: list[FoldOutput]) -> dict[str, pd.Series]:
    keys = outputs[0].series.keys()
    return {k: pd.concat([o.series[k] for o in outputs]) for k in keys}


def reference_of(key: str) -> str | None:
    """The comparison series of a procedure: its family's baseline; ensembles vs equal weight;
    baselines and equal weight vs nothing (zero)."""
    if "|" in key:
        fam, proc = key.split("|")
        return None if proc == "baseline" else f"{fam}|baseline"
    return None if key == "ens_equal" else "ens_equal"


def evaluate(series: dict[str, pd.Series], outputs: list[FoldOutput] | None = None,
             reps: int = 2000, blocks=(None, 5, 21)) -> pd.DataFrame:
    """One row per procedure: per-month result, Sharpe, intervals, paired difference against
    its reference (several block lengths), after-tax figures (one continuous taxpayer)."""
    rows = []
    for key, s in series.items():
        ref = reference_of(key)
        st = an.series_stats(s)
        row = {"key": key, **st}
        ci = an.bootstrap_ci(s.to_numpy(), None, reps)
        row.update(ci_lo=ci["pnl_lo"], ci_hi=ci["pnl_hi"], sharpe_lo=ci["sharpe_lo"],
                   sharpe_hi=ci["sharpe_hi"], block=ci["block"])
        tax = an.after_tax_series(s)
        row["after_tax_per_month"] = tax["economic_net"] / st["months"]
        if ref is not None:
            r = series[ref]
            for b in blocks:
                d = an.bootstrap_ci(s.to_numpy(), b, reps, y=r.to_numpy())
                tag = "auto" if b is None else str(b)
                row[f"diff_{tag}"] = d["pnl_per_month"]
                row[f"diff_lo_{tag}"], row[f"diff_hi_{tag}"] = d["pnl_lo"], d["pnl_hi"]
                if b is None:
                    row["diff_sharpe"] = d["sharpe"]
                    row["diff_sharpe_lo"], row["diff_sharpe_hi"] = d["sharpe_lo"], d["sharpe_hi"]
                    row["p_diff_positive"] = d["p_positive"]
            at = an.paired_after_tax_bootstrap(s, r, reps)
            row.update(diff_after_tax=at["after_tax_diff_per_month"],
                       diff_after_tax_lo=at["lo"], diff_after_tax_hi=at["hi"])
        if outputs:
            per_fold = [o.series[key].sum() for o in outputs]
            row["folds_positive"] = int(sum(v > 0 for v in per_fold))
            row["folds"] = len(per_fold)
            if ref is not None:
                row["folds_better"] = int(sum(o.series[key].sum() > o.series[ref].sum() + 1e-9
                                              for o in outputs))
        rows.append(row)
    return pd.DataFrame(rows).set_index("key")


def fold_table(outputs: list[FoldOutput]) -> pd.DataFrame:
    """Per fold and procedure: net per month (R$)."""
    data = {o.fold.name: {k: s.sum() / (len(s) / an.SESSIONS_PER_MONTH)
                          for k, s in o.series.items()} for o in outputs}
    return pd.DataFrame(data)


# --------------------------------------------------------------------------- freeze


def fit_description(fit: FamilyFit, meta: pd.DataFrame) -> dict:
    def record(rid):
        if rid is None:
            return None
        row = meta[meta["run_id"] == rid]
        return {"run_id": rid, "slug": row["slug"].iloc[0],
                "experiment": json.loads(row["record"].iloc[0])}

    return {"baseline": record(fit.baseline), "selected": record(fit.selected),
            "gate": fit.gate, "tercile_edges": {k: list(v) for k, v in fit.edges.items()},
            "session_rule": {"daily_loss_limit": fit.session_rule[0],
                             "max_consecutive_losses": fit.session_rule[1]},
            "suspension_window": fit.suspension,
            "vol_stop": None if fit.vol_stop is None else {
                "stop_range_k": fit.vol_stop[0], "target_range_mult": fit.vol_stop[1],
                "run": record(fit.vol_stop_id)}}


def write_refinements(path: Path, fits, weights, meta, notes: dict) -> str:
    payload = {
        "frozen_at": pd.Timestamp.now().isoformat(timespec="seconds"),
        "fitted_on": {"start": str(DEV.start), "end": str(DEV.end)},
        "notes": notes,
        "families": {f: fit_description(fit, meta) for f, fit in fits.items()},
        "ensembles": weights,
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(payload, indent=1, default=str)
    path.write_text(text, encoding="utf-8")
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def committed_sha(path: Path, repo: Path) -> tuple[str | None, str | None]:
    """(sha256 of the file as committed at HEAD, the last commit touching it) or Nones."""
    rel = path.resolve().relative_to(repo.resolve()).as_posix()
    try:
        blob = subprocess.run(["git", "show", f"HEAD:{rel}"], cwd=repo, capture_output=True,
                              check=True).stdout
        commit = subprocess.run(["git", "log", "-1", "--format=%H %cI", "--", rel], cwd=repo,
                                capture_output=True, text=True, check=True).stdout.strip()
    except subprocess.CalledProcessError:
        return None, None
    return hashlib.sha256(blob.replace(b"\r\n", b"\n")).hexdigest(), commit


def check_freeze(path: Path, repo: Path) -> dict:
    """Refuse to continue unless the refinements file is committed unchanged."""
    if not path.exists():
        raise RuntimeError(f"{path} does not exist: run part 1 and commit it first")
    local = hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()
    committed, commit = committed_sha(path, repo)
    if committed is None:
        raise RuntimeError(f"{path.name} is not committed: commit it before the holdout")
    if committed != local:
        raise RuntimeError(f"{path.name} differs from the committed version")
    return {"sha256": local, "commit": commit}


def fit_from_description(desc: dict, family: str) -> FamilyFit:
    sel = desc["selected"]["run_id"] if desc["selected"] else None
    vs = desc["vol_stop"]
    rule = desc["session_rule"]
    gate = desc["gate"]
    return FamilyFit(family, desc["baseline"]["run_id"], sel, gate,
                     {k: tuple(v) for k, v in desc["tercile_edges"].items()},
                     (rule["daily_loss_limit"], rule["max_consecutive_losses"]),
                     desc["suspension_window"],
                     None if vs is None else (vs["stop_range_k"], vs["target_range_mult"]),
                     None if vs is None else vs["run"]["run_id"])


# --------------------------------------------------------------------------- engine runs


def engine_daily(exp: Experiment, data: pd.DataFrame, split: Split, off=None):
    """Direct engine run of ``exp`` on ``split`` (signals on all of ``data``), optionally with
    sessions in ``off`` held flat. Returns the BacktestResult."""
    from nexus_trade.backtest import run_backtest

    exp = exp.with_(start=str(split.start), end=str(split.end))
    signals = experiment_signals(exp, data)
    if off:
        signals = an.mask_sessions(signals, data, off)
    window = data[(data["session"] >= split.start) & (data["session"] <= split.end)]
    return run_backtest(window, signals.loc[window.index], exp.backtest_config())


def months_of(series: pd.Series) -> float:
    return len(series) / an.SESSIONS_PER_MONTH if len(series) else math.nan
