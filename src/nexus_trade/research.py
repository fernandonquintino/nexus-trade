"""Research runner: parameter grids, chronological splits and bounded experiments.

Typical use (see notebooks/04_strategy_research.ipynb)::

    data = load_study_data("WIN$N", "2021-12-01", "2026-12-16", "5m")
    splits = chronological_splits(data.data)
    dev = splits["development"]
    grid = run_grid(sma_experiments(timeframe="5m"), {"5m": data.data}, dev, study="win")
    grid.results  # one row per configuration: status, settings, metrics

Principles:

* One data load per symbol/timeframe; signals are computed on the full history (strategies are
  causal and checked for look-ahead), so indicators warm up across a split's start, while the
  backtest - positions, cash, daily counters - only runs inside the split: no trade or P&L
  crosses a split boundary.
* Every attempted configuration is recorded with a status: ``ok``, ``ok_no_trades`` (valid,
  zero trades), ``skipped`` (cannot trade in this data, with the reason), ``invalid`` (rejected
  parameters), ``failed`` (unexpected error, message kept) or ``duplicate``. The number of
  trials is part of the record: large searches find good-looking settings by chance.
* Grids are bounded presets, never the product of every parameter of every strategy. Risk exits
  and costs are a second stage, run only on configurations selected on development data.
* Two periods: development (every grid and the selection) and holdout (evaluated once, only
  from a frozen selection file written by ``freeze_selection``). No separate validation period:
  nothing is chosen after the selection is frozen, so a third period would add no protection
  and would halve the out-of-sample data.
* Periods differ in length: compare per-month and annualized figures (``pnl_per_month``,
  ``return_per_month``, ``annual_return``, ``trades_per_month``), not totals.
"""

import hashlib
import json
import time as _time
from collections.abc import Callable, Iterable
from dataclasses import asdict, dataclass, field, fields
from datetime import date, datetime
from itertools import product
from pathlib import Path

import numpy as np
import pandas as pd

from nexus_trade.backtest import run_backtest
from nexus_trade.data import PROJECT_ROOT, DataReport, check_coverage
from nexus_trade.experiment import (
    Experiment,
    _rolls,
    add_contract_column,
    load_experiment_data,
    safe_name,
)
from nexus_trade.market import CASH_EQUITY, WIN, Instrument
from nexus_trade.metrics import compact_metrics, daily_performance, summarize
from nexus_trade.strategies import get_spec, resolved_params, run_strategy
from nexus_trade.strategies.common import bar_minutes

DEFAULT_EXPERIMENT_DIR = PROJECT_ROOT / "outputs" / "experiments"
INSTRUMENTS: dict[str, Instrument] = {WIN.name: WIN, CASH_EQUITY.name: CASH_EQUITY}

# --------------------------------------------------------------------------- presets

SMA_QUICK_PAIRS = [(3, 9), (5, 13), (5, 20), (8, 17), (9, 21), (10, 30), (12, 26), (15, 45),
                   (20, 50), (20, 100), (50, 100), (50, 200)]
SMA_SHORT_WINDOWS = [3, 5, 8, 9, 10, 15, 20, 30, 50]
SMA_LONG_WINDOWS = [9, 13, 17, 21, 26, 30, 45, 50, 75, 100, 150, 200]
EMA_PAIRS = [(5, 13), (9, 21), (12, 26), (20, 50)]
DONCHIAN_WINDOWS = [10, 20, 30, 50, 100]
BREAKOUT_BUFFERS = [0.0, 5.0, 10.0, 20.0]
BOLLINGER_WINDOWS = [10, 20, 30, 50]
BOLLINGER_STDS = [1.5, 2.0, 2.5, 3.0]
RSI_WINDOWS = [7, 14, 21]
RSI_THRESHOLDS = [(20.0, 80.0), (30.0, 70.0), (40.0, 60.0)]
ORB_RANGES = [5, 10, 15, 30, 60]
GAP_MINIMUMS = [100.0, 200.0, 300.0, 500.0, 1000.0]
RISK_POINTS = [None, 50.0, 100.0, 150.0, 200.0, 300.0, 500.0]
HOLDING_MINUTES = [None, 15.0, 30.0, 60.0, 120.0]
SLIPPAGE_POINTS = [0.0, 5.0, 10.0, 20.0]

# Indicator modes for continuous futures series: run across sessions but restart at contract
# rolls ("continuous"), or restart every session ("session").
RESET_MODES = {"continuous": {"reset_each_session": False, "reset_on_roll": True},
               "session": {"reset_each_session": True, "reset_on_roll": False}}
INDICATOR_STRATEGIES = ("moving_average_crossover", "ema_crossover", "donchian_breakout",
                        "bollinger_reversion", "rsi_reversion")
# Fixed display order (and colour slot) of the strategies in comparisons.
STRATEGY_ORDER = ("moving_average_crossover", "ema_crossover", "donchian_breakout",
                  "bollinger_reversion", "rsi_reversion", "opening_range_breakout",
                  "opening_gap_reversal")


def sma_pairs() -> list[tuple[int, int]]:
    """The 87 valid (short, long) pairs of the full SMA grid."""
    return [(s, lw) for s, lw in product(SMA_SHORT_WINDOWS, SMA_LONG_WINDOWS) if s < lw]


def reset_params(mode: str, roll_reset: bool = True) -> dict:
    """Strategy reset parameters for a mode; ``roll_reset=False`` for series without rolls."""
    params = dict(RESET_MODES[mode])
    if not roll_reset:
        params["reset_on_roll"] = False
    return params


def crossover_grid(pairs: Iterable[tuple[int, int]], modes: Iterable[str] = ("continuous",
                   "session"), roll_reset: bool = True) -> list[dict]:
    return [{"short_window": s, "long_window": lw, **reset_params(m, roll_reset)}
            for (s, lw), m in product(pairs, modes)]


def sma_full_grid(roll_reset: bool = True) -> list[dict]:
    """87 pairs x 2 reset modes = 174 configurations."""
    return crossover_grid(sma_pairs(), roll_reset=roll_reset)


def sma_quick_grid(roll_reset: bool = True) -> list[dict]:
    """The 12 representative pairs x 2 reset modes = 24 configurations."""
    return crossover_grid(SMA_QUICK_PAIRS, roll_reset=roll_reset)


def strategy_presets(roll_reset: bool = True) -> dict[str, list[dict]]:
    """Bounded parameter presets per strategy (the SMA entry is the quick preset)."""
    continuous = reset_params("continuous", roll_reset)
    return {
        "moving_average_crossover": sma_quick_grid(roll_reset),
        "ema_crossover": crossover_grid(EMA_PAIRS, roll_reset=roll_reset),
        "donchian_breakout": [{"window": w, "breakout_buffer": b, **continuous}
                              for w, b in product(DONCHIAN_WINDOWS, BREAKOUT_BUFFERS)],
        "bollinger_reversion": [{"window": w, "num_std": k, **continuous}
                                for w, k in product(BOLLINGER_WINDOWS, BOLLINGER_STDS)],
        "rsi_reversion": [{"window": w, "lower": lo, "upper": up, **continuous}
                          for w, (lo, up) in product(RSI_WINDOWS, RSI_THRESHOLDS)],
        "opening_range_breakout": [{"range_minutes": r, "breakout_buffer": b}
                                   for r, b in product(ORB_RANGES, BREAKOUT_BUFFERS)],
        "opening_gap_reversal": [{"min_gap": g} for g in GAP_MINIMUMS],
    }


def baseline_params(roll_reset: bool = True) -> dict[str, dict]:
    """Each strategy's default parameters; indicator strategies run continuously across
    sessions and restart at contract rolls (``reset_on_roll``) when roll data exists."""
    continuous = reset_params("continuous", roll_reset)
    return {name: (dict(continuous) if name in INDICATOR_STRATEGIES else {})
            for name in STRATEGY_ORDER}


def experiments_for(base: Experiment, strategy: str,
                    param_sets: Iterable[dict]) -> list[Experiment]:
    """One experiment per parameter set, with the strategy's baseline risk settings."""
    risk = Experiment.strategy_defaults(strategy)
    cleared = {name: None for name in ("stop_loss_points", "take_profit_points",
                                       "max_holding_minutes", "max_entries_per_session")}
    return [base.with_(strategy=strategy, params=dict(p), **{**cleared, **risk})
            for p in param_sets]


def baseline_experiments(base: Experiment, roll_reset: bool = True) -> list[Experiment]:
    """The seven strategies with their default parameters and baseline exits."""
    return [e for name, params in baseline_params(roll_reset).items()
            for e in experiments_for(base, name, [params])]


def risk_grid(base: Experiment, stops=RISK_POINTS, targets=RISK_POINTS) -> list[Experiment]:
    """Stage 2: stop-loss x take-profit (points; None = off) on one selected configuration."""
    return [base.with_(stop_loss_points=s, take_profit_points=t)
            for s, t in product(stops, targets)]


def holding_grid(base: Experiment, minutes=HOLDING_MINUTES) -> list[Experiment]:
    return [base.with_(max_holding_minutes=m) for m in minutes]


def slippage_grid(base: Experiment, points=SLIPPAGE_POINTS) -> list[Experiment]:
    """Stage 2: slippage per execution in price points (converted to instrument ticks)."""
    return [base.with_(slippage_ticks_per_side=p / base.instrument.tick_size) for p in points]


# --------------------------------------------------------------------------- data and splits


@dataclass
class StudyData:
    data: pd.DataFrame
    report: DataReport
    rolls: pd.DataFrame | None
    notes: list[str]


def load_study_data(symbol: str, start, end, timeframe: str, instrument: Instrument = WIN,
                    source: str = "mt5") -> StudyData:
    """Load and validate bars once for a whole study, with the ``contract`` column."""
    exp = Experiment(symbol=symbol, start=str(start), end=str(end), instrument=instrument,
                     source=source, timeframe=timeframe, warmup_days=0)
    data, report = load_experiment_data(exp)
    notes: list[str] = []
    rolls = _rolls(exp, notes)
    data = add_contract_column(data, instrument, rolls)
    if instrument.is_margined and "contract" not in data.columns:
        notes.append("No roll metadata: strategies needing it (reset_on_roll, opening gap) "
                     "will refuse or skip; use roll_reset=False presets.")
    return StudyData(data, report, rolls, notes)


@dataclass(frozen=True)
class Split:
    name: str
    start: date
    end: date

    def __str__(self) -> str:
        return f"{self.name}: {self.start} -> {self.end}"


CALENDAR_SPLITS = (("development", "2022-01-01", "2024-12-31"),
                   ("holdout", "2025-01-01", "2026-12-31"))


def chronological_splits(data: pd.DataFrame, boundaries=CALENDAR_SPLITS,
                         proportions=(0.6, 0.4)) -> dict[str, Split]:
    """Development / holdout periods adapted to the sessions in ``data``.

    The calendar boundaries are used when the data covers each of them (development needs its
    first month); otherwise the sessions are split chronologically in ``proportions``. Never
    random.
    """
    sessions = pd.Index(sorted(set(data["session"])))
    first, last = sessions[0], sessions[-1]
    bounds = [(n, pd.Timestamp(a).date(), pd.Timestamp(b).date()) for n, a, b in boundaries]
    covered = (first <= bounds[0][1].replace(day=28) and last >= bounds[-1][1])
    if covered:
        return {n: Split(n, max(a, first), min(b, last)) for n, a, b in bounds}
    cuts = np.cumsum([0, *proportions])
    edges = (cuts / cuts[-1] * len(sessions)).round().astype(int)
    names = [n for n, _, _ in bounds]
    return {n: Split(n, sessions[edges[k]], sessions[edges[k + 1] - 1])
            for k, n in enumerate(names)}


# --------------------------------------------------------------------------- identity


def experiment_record(exp: Experiment) -> dict:
    """JSON-friendly description of an experiment (all settings, parameters resolved)."""
    record = {}
    for f in fields(exp):
        value = getattr(exp, f.name)
        if f.name == "instrument":
            value = value.name
        elif f.name == "params":
            value = resolved_params(exp.strategy, value)
        record[f.name] = value
    return record


def experiment_from_record(record: dict) -> Experiment:
    record = dict(record)
    record["instrument"] = INSTRUMENTS[record["instrument"]]
    return Experiment(**record)


def run_id(exp: Experiment, split: Split | None = None) -> str:
    """Deterministic id of a configuration on a split (same settings -> same id)."""
    payload = {"experiment": experiment_record(exp),
               "split": None if split is None else [split.name, str(split.start), str(split.end)]}
    text = json.dumps(payload, sort_keys=True, default=str)
    return hashlib.sha1(text.encode("utf-8")).hexdigest()[:12]


# --------------------------------------------------------------------------- runner


@dataclass
class GridResult:
    results: pd.DataFrame  # one row per attempted configuration
    split: Split
    study: str
    artifacts: dict[str, dict] = field(default_factory=dict)  # run_id -> daily/trades/signals
    path: Path | None = None

    @property
    def trials(self) -> int:
        return int((self.results["status"] != "duplicate").sum())

    def status_counts(self) -> pd.Series:
        return self.results["status"].value_counts()


def bars_before_cutoff(data: pd.DataFrame, exp: Experiment) -> pd.Series:
    """Per session: bars starting before the entry cutoff (where an entry can still fill)."""
    minute = np.asarray(data.index.hour * 60 + data.index.minute)
    if exp.entry_cutoff_before_close is not None:
        close = pd.DatetimeIndex(data["session_close"])
        cutoff = np.asarray(close.hour * 60 + close.minute) - exp.entry_cutoff_before_close
    else:
        hh, mm = map(int, exp.entry_cutoff.split(":"))
        cutoff = hh * 60 + mm
    return pd.Series(minute < cutoff, index=data.index).groupby(data["session"]).sum()


def feasibility(exp: Experiment, data: pd.DataFrame, params: dict) -> str:
    """'' if the configuration can trade in ``data``, else the reason it cannot."""
    spec = get_spec(exp.strategy)
    if spec.min_bars is None:
        return ""
    needed = spec.min_bars(params, bar_minutes(data))
    if needed is None:
        return ""
    available = int(bars_before_cutoff(data, exp).max())
    if needed + 1 > available:
        return (f"needs {needed} bars for its first signal plus 1 to fill before the entry "
                f"cutoff; sessions have at most {available}")
    return ""


def _flat_params(params: dict) -> dict:
    return {f"p_{k}": v for k, v in params.items()}


def run_grid(experiments: Iterable[Experiment], data: dict[str, pd.DataFrame], split: Split,
             study: str = "study", keep: Callable[[Experiment], bool] | None = None,
             out_dir: str | Path | None = DEFAULT_EXPERIMENT_DIR, raise_errors: bool = False,
             progress: bool = True) -> GridResult:
    """Backtest each configuration on ``split``, with ``data[exp.timeframe]`` loaded once.

    ``keep(exp)``: keep daily results, trades and signals of matching runs in memory (and their
    daily/trades CSV in ``out_dir``). Results are written to
    ``<out_dir>/<study>/<split>/results.csv`` and ``runs.jsonl`` unless ``out_dir`` is None.
    """
    experiments = list(experiments)
    rows, artifacts, seen = [], {}, set()
    sliced: dict[str, pd.DataFrame] = {}
    iterator = experiments
    if progress:
        from tqdm.auto import tqdm
        iterator = tqdm(experiments, desc=f"{study} / {split.name}", unit="run")
    for exp in iterator:
        exp = exp.with_(start=str(split.start), end=str(split.end))
        rid = run_id(exp, split)
        row = {"run_id": rid, "study": study, "split": split.name, "split_start": split.start,
               "split_end": split.end, "strategy": exp.strategy, "slug": None,
               "symbol": exp.symbol, "timeframe": exp.timeframe,
               "slippage_points": exp.slippage_points, "stop_loss_points": exp.stop_loss_points,
               "take_profit_points": exp.take_profit_points,
               "max_holding_minutes": exp.max_holding_minutes,
               "max_entries_per_session": exp.max_entries_per_session,
               "status": "", "reason": "", "seconds": 0.0}
        started = _time.perf_counter()
        try:
            params = resolved_params(exp.strategy, exp.params)
            row.update(_flat_params(params), slug=exp.slug)
            if rid in seen:
                row.update(status="duplicate", reason="same configuration already run")
                rows.append(row)
                continue
            seen.add(rid)
            full = data[exp.timeframe]
            if exp.timeframe not in sliced:
                in_split = (full["session"] >= split.start) & (full["session"] <= split.end)
                sliced[exp.timeframe] = full[in_split]
            window = sliced[exp.timeframe]
            reason = feasibility(exp, window, params)
            if reason:
                row.update(status="skipped", reason=reason)
                rows.append(row)
                continue
            try:
                signals = run_strategy(exp.strategy, full, exp.params)
            except (ValueError, TypeError) as exc:
                row.update(status="invalid", reason=str(exc))
                rows.append(row)
                continue
            signals = signals.loc[window.index]
            result = run_backtest(window, signals, exp.backtest_config())
            summary = summarize(result)
            row.update(compact_metrics(result, summary))
            row["status"] = "ok" if len(result.trades) else "ok_no_trades"
            if keep is not None and keep(exp):
                artifacts[rid] = {"experiment": exp, "result": result, "signals": signals,
                                  "summary": summary, "daily": daily_performance(result)}
        except Exception as exc:  # recorded, counted and reported - never silently dropped
            if raise_errors:
                raise
            row.update(status="failed", reason=f"{type(exc).__name__}: {exc}")
        row["seconds"] = round(_time.perf_counter() - started, 3)
        rows.append(row)

    results = pd.DataFrame(rows)
    grid = GridResult(results, split, study, artifacts)
    counts = grid.status_counts().to_dict()
    print(f"{study} / {split}: {grid.trials} trials, status {counts}")
    failed = results[results["status"] == "failed"]
    for r in failed.itertuples():
        print(f"  FAILED {r.slug} {r.timeframe}: {r.reason}")
    if out_dir is not None:
        grid.path = save_grid(grid, out_dir)
    return grid


def save_grid(grid: GridResult, out_dir: str | Path = DEFAULT_EXPERIMENT_DIR) -> Path:
    """Write results.csv, runs.jsonl and kept runs' daily/trades CSVs (no market data)."""
    folder = Path(out_dir) / safe_name(grid.study) / grid.split.name
    folder.mkdir(parents=True, exist_ok=True)
    grid.results.to_csv(folder / "results.csv", index=False)
    with open(folder / "runs.jsonl", "w", encoding="utf-8") as fh:
        for row in grid.results.to_dict("records"):
            fh.write(json.dumps(row, default=str) + "\n")
    for rid, art in grid.artifacts.items():
        run_folder = folder / "runs" / rid
        run_folder.mkdir(parents=True, exist_ok=True)
        art["daily"].to_csv(run_folder / "daily.csv")
        art["result"].trades.to_csv(run_folder / "trades.csv", index=False)
        (run_folder / "experiment.json").write_text(
            json.dumps(experiment_record(art["experiment"]), indent=1, default=str),
            encoding="utf-8")
    return folder


# --------------------------------------------------------------------------- analysis

COMPARISON_COLUMNS = ["strategy", "slug", "timeframe", "slippage_points", "status", "trades",
                      "trades_per_month", "net_pnl", "total_return", "pnl_per_month",
                      "return_per_month", "annual_return",
                      "gross_pnl", "fees", "slippage", "sharpe", "sortino", "calmar",
                      "profit_factor", "win_rate", "payoff", "expectancy", "max_drawdown",
                      "profitable_months", "net_long", "net_short", "avg_duration_min"]


def comparison_table(results: pd.DataFrame, sort_by: str = "sharpe",
                     ascending: bool = False) -> pd.DataFrame:
    """Sortable comparison of runs; the sort metric is stated in ``attrs['sorted_by']``.

    Not ranked by return by default: Sharpe uses every session, including flat ones.
    """
    columns = [c for c in COMPARISON_COLUMNS if c in results.columns]
    table = results[columns].sort_values(sort_by, ascending=ascending, na_position="last")
    table.attrs["sorted_by"] = f"{sort_by} ({'ascending' if ascending else 'descending'})"
    return table.reset_index(drop=True)


PERIOD_METRICS = ["trades_per_month", "pnl_per_month", "return_per_month", "annual_return",
                  "sharpe", "profit_factor", "profitable_months", "max_drawdown_pct"]


def period_comparison(first: pd.DataFrame, second: pd.DataFrame,
                      names: tuple[str, str] = ("development", "holdout"),
                      metrics: list[str] = PERIOD_METRICS) -> pd.DataFrame:
    """Same configurations in two periods, side by side, on length-independent metrics.

    Rows are matched on strategy, slug, bar size and slippage, in the order of ``first``;
    columns are ``<metric>_<name>`` (e.g. ``return_per_month_holdout``). Totals (net P&L,
    trades) grow with the period's length and are left out on purpose.
    """
    key = ["strategy", "slug", "timeframe", "slippage_points"]
    a = first[key + metrics].rename(columns={m: f"{m}_{names[0]}" for m in metrics})
    b = second[key + ["status"] + metrics].rename(
        columns={m: f"{m}_{names[1]}" for m in metrics} | {"status": f"status_{names[1]}"})
    return a.merge(b, on=key, how="left", validate="one_to_one")


def heatmap_table(results: pd.DataFrame, value: str = "net_pnl",
                  rows: str = "p_short_window", cols: str = "p_long_window",
                  **filters) -> tuple[pd.DataFrame, pd.DataFrame]:
    """(values, status) pivots for a two-parameter heatmap. Cells of skipped / invalid /
    failed runs are NaN in ``values`` with their status in ``status``; untested pairs are
    absent from both (never interpolated)."""
    subset = results
    for column, wanted in filters.items():
        subset = subset[subset[column] == wanted]
    values = subset.pivot_table(index=rows, columns=cols, values=value, aggfunc="first",
                                dropna=False)
    status = subset.pivot_table(index=rows, columns=cols, values="status", aggfunc="first")
    values = values.reindex(index=status.index, columns=status.columns)
    values = values.where(status.isin(["ok", "ok_no_trades"]))
    return values, status


# Grid axes per strategy for the neighbour score (the two main tuning parameters).
SELECTION_AXES = {
    "moving_average_crossover": ("p_short_window", "p_long_window"),
    "ema_crossover": ("p_short_window", "p_long_window"),
    "donchian_breakout": ("p_window", "p_breakout_buffer"),
    "bollinger_reversion": ("p_window", "p_num_std"),
    "rsi_reversion": ("p_window", "p_lower"),
    "opening_range_breakout": ("p_range_minutes", "p_breakout_buffer"),
    "opening_gap_reversal": ("p_min_gap",),
}


@dataclass(frozen=True)
class SelectionRule:
    """Explicit, documented selection on development results.

    Eligible: status ``ok``, at least ``min_trades`` trades and ``min_profitable_months``.
    Score: the median of ``metric`` over the configuration and its grid neighbours (same
    strategy, bar size and other settings; one step away on each grid axis of the strategy,
    ``SELECTION_AXES``), which favours plateaus over isolated peaks. Top ``top`` per strategy
    and bar size.
    """

    metric: str = "sharpe"
    min_trades: int = 100
    min_profitable_months: float = 0.0
    top: int = 3


def neighbour_score(results: pd.DataFrame, metric: str) -> pd.Series:
    """Median of ``metric`` over each row and its neighbours one grid step away."""
    scores = pd.Series(np.nan, index=results.index)
    params = [c for c in results.columns if c.startswith("p_")]
    fixed = ["strategy", "timeframe", "stop_loss_points", "take_profit_points",
             "max_holding_minutes", "slippage_points"]
    for strategy, rows in results.groupby("strategy"):
        axes = [a for a in SELECTION_AXES.get(strategy, ()) if a in rows.columns]
        other = fixed + [c for c in params if c not in axes and rows[c].notna().any()]
        key = rows[other].apply(lambda column: column.map(str)).agg("|".join, axis=1)
        for _, group in rows.groupby(key):
            levels = {a: {v: k for k, v in enumerate(sorted(group[a].dropna().unique()))}
                      for a in axes}
            pos = pd.DataFrame({a: group[a].map(levels[a]) for a in axes}, index=group.index)
            for idx in group.index:
                near = np.ones(len(group), dtype=bool)
                for a in axes:
                    near &= (pos[a] - pos.at[idx, a]).abs().to_numpy() <= 1
                scores[idx] = group.loc[near, metric].median()
    return scores


def select_candidates(results: pd.DataFrame, rule: SelectionRule = SelectionRule()
                      ) -> pd.DataFrame:
    results = results.reset_index(drop=True)
    eligible = results[(results["status"] == "ok") & (results["trades"] >= rule.min_trades)
                       & (results["profitable_months"] >= rule.min_profitable_months)].copy()
    if eligible.empty:
        return eligible
    ok = results[results["status"] == "ok"]
    eligible["score"] = neighbour_score(ok, rule.metric).reindex(eligible.index)
    eligible = eligible.sort_values("score", ascending=False)
    chosen = eligible.groupby(["strategy", "timeframe"], sort=False).head(rule.top)
    chosen.attrs["rule"] = asdict(rule)
    return chosen


def freeze_selection(candidates: pd.DataFrame, experiments: dict[str, Experiment],
                     path: str | Path, trials: int, note: str = "") -> Path:
    """Write the selected configurations (by run_id) before any holdout run."""
    payload = {
        "frozen_at": datetime.now().isoformat(timespec="seconds"),
        "rule": candidates.attrs.get("rule"),
        "trials_on_development": trials,
        "note": note,
        "selected": [{"run_id": rid, "development_score": float(candidates.loc[
            candidates["run_id"] == rid, "score"].iloc[0]),
            "experiment": experiment_record(experiments[rid])}
            for rid in candidates["run_id"]],
    }
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=1, default=str), encoding="utf-8")
    return path


def evaluate_frozen(path: str | Path, data: dict[str, pd.DataFrame], split: Split,
                    **kwargs) -> GridResult:
    """Run a frozen selection on a later period (the holdout): nothing is re-selected here."""
    path = Path(path)
    if split.name == "development":
        raise ValueError("frozen selections are evaluated on a later split (holdout), "
                         "never on development")
    if not path.exists():
        raise FileNotFoundError(f"no frozen selection at {path}: run freeze_selection first")
    frozen = json.loads(path.read_text(encoding="utf-8"))
    experiments = [experiment_from_record(s["experiment"]) for s in frozen["selected"]]
    return run_grid(experiments, data, split, **kwargs)


def experiments_by_id(experiments: Iterable[Experiment], split: Split) -> dict[str, Experiment]:
    """run_id -> experiment (with the split dates), to freeze selected runs."""
    out = {}
    for exp in experiments:
        exp = exp.with_(start=str(split.start), end=str(split.end))
        out[run_id(exp, split)] = exp
    return out


def coverage_lines(data: pd.DataFrame, split: Split) -> list[str]:
    return check_coverage(data, split.start, split.end)
