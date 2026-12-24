"""One-call research pipeline: data -> strategy -> backtest -> taxes -> Markdown report.

    exp = Experiment.win("2026-06-01", "2026-12-16")        # WIN$N from the Clear MT5 terminal
    res = run_experiment(exp)
    path = write_report(res)  # outputs/reports/WIN_N_5m/moving_average_sw_9_lw_21_rs.md

Every number in the report comes from the same objects the notebooks use (``run_backtest``,
``summarize``, ``taxes``), so a report and a notebook run with the same settings agree.
"""

import json
import re
import subprocess
from dataclasses import dataclass, field, replace
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

from nexus_trade.backtest import BacktestConfig, BacktestResult, CostModel, run_backtest
from nexus_trade.data import (
    DEFAULT_CACHE_DIR,
    PROJECT_ROOT,
    DataReport,
    check_coverage,
    load_file,
    load_yahoo,
    parse_timeframe,
    prepare_data,
    resample_ohlcv,
)
from nexus_trade.market import (
    B3_DAY_TRADE_FEE_BPS,
    B3_WIN_EXCHANGE_FEE_PER_SIDE,
    CASH_EQUITY,
    CLEAR_BROKERAGE_FEE_PER_SIDE,
    DAY_TRADE_INCOME_TAX_RATE,
    DAY_TRADE_WITHHOLDING_RATE,
    STANDARD_LOT,
    TIMEZONE,
    WIN,
    WIN_CONTRACT_MULTIPLIER,
    WIN_DAY_TRADE_MARGIN_BRL_ASSUMED,
    WIN_TICK_SIZE,
    Instrument,
)
from nexus_trade.metrics import summarize
from nexus_trade.report_figures import save_report_figures
from nexus_trade.strategies import (
    check_no_lookahead,
    get_spec,
    resolved_params,
    run_strategy,
    strategy_slug,
)
from nexus_trade.taxes import (
    after_tax_equity,
    after_tax_summary,
    day_trade_taxes,
    monthly_evolution,
)

DEFAULT_REPORT_DIR = PROJECT_ROOT / "outputs" / "reports"
WIN_DEFAULT_SLIPPAGE_TICKS = 0.5  # half of the usual 1-tick spread (measured 2026-12-17)
# WIN session rules relative to the official close: 17:30 / 18:00 on today's 18:25 close, and
# 17:00 / 17:30 on the 17:55 close of the 2022-2023 US summers.
WIN_ENTRY_CUTOFF_BEFORE_CLOSE, WIN_FLATTEN_BEFORE_CLOSE = 55, 25
SMA_WIN_PARAMS = {"short_window": 9, "long_window": 21, "reset_each_session": True}
# Engine settings a strategy may define as its baseline (see StrategySpec.execution), with the
# abbreviations used in report file names.
RISK_FIELDS = {"max_entries_per_session": "me", "stop_loss_points": "sl",
               "take_profit_points": "tp", "max_holding_minutes": "mh",
               "daily_loss_limit": "dll", "max_consecutive_losses": "mcl",
               "stop_range_k": "srk", "target_range_mult": "trm"}
# Fields added after run ids were first frozen: left out of the run-id record while at these
# defaults, so earlier ids (e.g. a frozen selection) stay valid.
LATER_FIELD_DEFAULTS = {"daily_loss_limit": None, "max_consecutive_losses": None,
                        "enforce_margin": True, "taxes_in_cash": False,
                        "stop_range_k": None, "target_range_mult": None}


@dataclass(frozen=True)
class Experiment:
    """Everything needed to reproduce one backtest. Use ``Experiment.win`` / ``.stock``."""

    symbol: str
    start: str
    end: str
    instrument: Instrument = CASH_EQUITY
    source: str = "yahoo"  # "mt5", "yahoo" or "file"
    data_file: str | None = None
    timeframe: str = "5m"
    warmup_days: int = 4
    server_tz: str = TIMEZONE
    strategy: str = "moving_average_crossover"
    params: dict = field(default_factory=dict)
    initial_capital: float = 10_000.0
    capital_allocation: float = 0.95
    contracts: int | None = None
    lot_size: int | None = None
    # Stock-style costs
    fixed_per_order: float = 0.0
    proportional_bps: float = 0.0
    slippage_bps: float = 0.0
    # Futures-style costs (per contract and side)
    brokerage_per_side: float = 0.0
    exchange_fee_per_side: float = 0.0
    slippage_ticks_per_side: float = 0.0
    # Broker forced close ("zeragem compulsoria"), off by default
    forced_close_fee_per_unit: float = 0.0
    broker_close_time: str | None = None
    # Session rules: fixed clock times, or minutes before each session's official close
    # (the relative form wins when set; WIN uses it because its hours changed over the years).
    entry_cutoff: str = "16:30"
    flatten_time: str = "16:45"
    entry_cutoff_before_close: int | None = None
    flatten_before_close: int | None = None
    # Risk exits and entry limit (None = disabled); presets take the strategy's baseline values
    stop_loss_points: float | None = None
    take_profit_points: float | None = None
    max_holding_minutes: float | None = None
    max_entries_per_session: int | None = None
    daily_loss_limit: float | None = None  # BRL of realized loss per session; no new entries
    max_consecutive_losses: int | None = None  # losing trades in a row per session
    # Capital: False = research run (contracts trade whatever the equity; see capital metrics)
    enforce_margin: bool = True
    taxes_in_cash: bool = False  # executable after-tax runs: IRRF/DARF leave cash during the run
    # Volatility-scaled exits (research): stop = k x the average daily range (points) of the
    # 20 previous sessions, known at the open; target = mult x the stop (None: no target).
    stop_range_k: float | None = None
    target_range_mult: float | None = None
    # Taxes
    tax_rate: float = DAY_TRADE_INCOME_TAX_RATE
    withholding_rate: float = DAY_TRADE_WITHHOLDING_RATE

    def __post_init__(self):
        if self.source not in ("mt5", "yahoo", "file"):
            raise ValueError("source must be 'mt5', 'yahoo' or 'file'")
        if self.source == "file" and not self.data_file:
            raise ValueError("source='file' needs data_file")

    @staticmethod
    def strategy_defaults(strategy: str) -> dict:
        """The strategy's baseline engine settings (stop, target, entry limit...)."""
        execution = get_spec(strategy).execution
        return {k: v for k, v in execution.items() if k in RISK_FIELDS}

    @classmethod
    def win(cls, start, end, symbol: str = "WIN$N", **overrides) -> "Experiment":
        """WIN mini Ibovespa future from the Clear MT5 terminal, with the documented costs.

        ``strategy`` defaults to the SMA crossover 9/21 with session reset; any strategy's
        baseline risk settings (e.g. the ORB's 150-point stop and target) are applied unless
        overridden.
        """
        strategy = overrides.get("strategy", "moving_average_crossover")
        defaults = dict(
            symbol=symbol, start=start, end=end, instrument=WIN, source="mt5",
            strategy=strategy,
            params=dict(SMA_WIN_PARAMS) if strategy == "moving_average_crossover" else {},
            **cls.strategy_defaults(strategy),
            capital_allocation=1.0, contracts=1,
            brokerage_per_side=CLEAR_BROKERAGE_FEE_PER_SIDE,
            exchange_fee_per_side=B3_WIN_EXCHANGE_FEE_PER_SIDE,
            slippage_ticks_per_side=WIN_DEFAULT_SLIPPAGE_TICKS,
            entry_cutoff="17:30", flatten_time="18:00",
            entry_cutoff_before_close=WIN_ENTRY_CUTOFF_BEFORE_CLOSE,
            flatten_before_close=WIN_FLATTEN_BEFORE_CLOSE,
        )
        return cls(**{**defaults, **overrides})

    @classmethod
    def stock(cls, symbol: str, start, end, **overrides) -> "Experiment":
        """B3 cash equity (long-only, 100-share lots), with the documented costs."""
        strategy = overrides.get("strategy", "moving_average_crossover")
        defaults = dict(
            symbol=symbol, start=start, end=end, instrument=CASH_EQUITY, source="yahoo",
            strategy=strategy,
            params=({"short_window": 9, "long_window": 21}
                    if strategy == "moving_average_crossover" else {}),
            **cls.strategy_defaults(strategy),
            lot_size=STANDARD_LOT, proportional_bps=B3_DAY_TRADE_FEE_BPS, slippage_bps=2.0,
        )
        return cls(**{**defaults, **overrides})

    def with_(self, **changes) -> "Experiment":
        """A copy with some settings changed (e.g. ``exp.with_(slippage_ticks_per_side=1)``)."""
        return replace(self, **changes)

    @property
    def start_date(self):
        return pd.Timestamp(self.start).date()

    @property
    def end_date(self):
        return pd.Timestamp(self.end).date()

    @property
    def slippage_points(self) -> float:
        return self.instrument.ticks_to_points(self.slippage_ticks_per_side)

    def costs(self) -> CostModel:
        return CostModel(
            fixed_per_order=self.fixed_per_order,
            proportional_bps=self.proportional_bps,
            slippage_bps=self.slippage_bps,
            per_unit=self.brokerage_per_side + self.exchange_fee_per_side,
            slippage_points=self.slippage_points,
        )

    def backtest_config(self) -> BacktestConfig:
        return BacktestConfig(
            initial_capital=self.initial_capital, costs=self.costs(),
            capital_allocation=self.capital_allocation, lot_size=self.lot_size,
            start=self.start_date, end=self.end_date, entry_cutoff=self.entry_cutoff,
            flatten_time=self.flatten_time,
            entry_cutoff_before_close=self.entry_cutoff_before_close,
            flatten_before_close=self.flatten_before_close,
            instrument=self.instrument, contracts=self.contracts,
            forced_close_fee_per_unit=self.forced_close_fee_per_unit,
            broker_close_time=self.broker_close_time,
            stop_loss_points=self.stop_loss_points,
            take_profit_points=self.take_profit_points,
            max_holding_minutes=self.max_holding_minutes,
            max_entries_per_session=self.max_entries_per_session,
            daily_loss_limit=self.daily_loss_limit,
            max_consecutive_losses=self.max_consecutive_losses,
            enforce_margin=self.enforce_margin, taxes_in_cash=self.taxes_in_cash,
            entries_only_when_flat=bool(
                get_spec(self.strategy).execution.get("entries_only_when_flat", False)),
        )

    @property
    def slug(self) -> str:
        """Report file stem: strategy slug, then any engine risk settings
        (``orb_rm_15_buf_0_me_1_sl_150_tp_150``)."""
        parts = [strategy_slug(self.strategy, self.params)]
        for name, abbr in RISK_FIELDS.items():
            value = getattr(self, name)
            if value is not None:
                parts.append(f"{abbr}_{value:g}".replace(".", "p"))
        return "_".join(parts)


@dataclass
class ExperimentResult:
    experiment: Experiment
    data: pd.DataFrame
    data_report: DataReport
    coverage: list[str]
    rolls: pd.DataFrame | None
    signals: pd.DataFrame
    lookahead_checks: int
    result: BacktestResult
    summary: pd.DataFrame  # before tax
    taxes: pd.DataFrame  # monthly tax table
    equity_after_tax: pd.Series
    after_tax: pd.DataFrame  # after-tax summary rows
    monthly: pd.DataFrame  # monthly evolution
    notes: list[str] = field(default_factory=list)


def load_experiment_data(exp: Experiment) -> tuple[pd.DataFrame, DataReport]:
    """Raw bars from the configured source, validated against the instrument's schedule."""
    load_from = exp.start_date - timedelta(days=exp.warmup_days)
    if exp.source == "mt5":
        from nexus_trade.mt5 import load_mt5
        raw = load_mt5(exp.symbol, load_from, exp.end_date, timeframe=exp.timeframe,
                       server_tz=exp.server_tz, schedule=exp.instrument.schedule)
    elif exp.source == "yahoo":
        raw = load_yahoo(exp.symbol, load_from, exp.end_date, interval=exp.timeframe)
    else:
        raw = load_file(exp.data_file)
    data, report = prepare_data(raw, schedule=exp.instrument.schedule)
    if report.timeframe is not None and report.timeframe != parse_timeframe(exp.timeframe):
        data = resample_ohlcv(data, exp.timeframe)
        report.notes.append(f"Resampled {report.timeframe} bars to {exp.timeframe}.")
    data = data[(data["session"] >= load_from) & (data["session"] <= exp.end_date)]
    return data, report


def roll_cache_path(symbol: str, cache_dir: str | Path = DEFAULT_CACHE_DIR) -> Path:
    return Path(cache_dir) / "mt5" / f"rolls_{safe_name(symbol)}.json"


def _save_roll_cache(path: Path, start, end, table: pd.DataFrame) -> None:
    """Store detected rolls with the range they cover (merged with an overlapping cache)."""
    rows = table.assign(session=table["session"].astype(str)).to_dict("records")
    start, end = str(start), str(end)
    if path.exists():
        old = json.loads(path.read_text(encoding="utf-8"))
        if old["start"] <= end and start <= old["end"]:  # overlapping ranges: merge
            by_session = {r["session"]: r for r in old["rolls"] + rows}
            rows = [by_session[k] for k in sorted(by_session)]
            start, end = min(start, old["start"]), max(end, old["end"])
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"start": start, "end": end, "rolls": rows}, indent=1),
                    encoding="utf-8")


def _load_roll_cache(path: Path, start, end) -> pd.DataFrame | None:
    if not path.exists():
        return None
    cached = json.loads(path.read_text(encoding="utf-8"))
    if not (cached["start"] <= str(start) and str(end) <= cached["end"]):
        return None
    table = pd.DataFrame(cached["rolls"], columns=["session", "offset_before", "offset_after"])
    table["session"] = pd.to_datetime(table["session"]).dt.date
    table = table[(table["session"] >= start) & (table["session"] <= end)]
    return table.reset_index(drop=True)


def _rolls(exp: Experiment, notes: list[str]) -> pd.DataFrame | None:
    """Roll sessions of a continuous MT5 futures series (``WIN$N``), cached for offline use."""
    if not (exp.source == "mt5" and exp.instrument.is_margined and exp.symbol.endswith("$N")):
        return None
    from nexus_trade.mt5 import continuous_roll_sessions
    load_from = exp.start_date - timedelta(days=exp.warmup_days)
    path = roll_cache_path(exp.symbol)
    try:
        table = continuous_roll_sessions(load_from, exp.end_date, unadjusted=exp.symbol,
                                         additive=exp.symbol[:-1] + "D", server_tz=exp.server_tz)
    except Exception as exc:  # terminal offline: use the cache, else report it
        cached = _load_roll_cache(path, load_from, exp.end_date)
        if cached is not None:
            notes.append(f"Contract rolls read from the local cache ({path.name}); "
                         f"terminal unavailable: {exc}")
            return cached
        notes.append(f"Contract roll detection skipped: {exc}")
        return None
    _save_roll_cache(path, load_from, exp.end_date, table)
    return table


def add_contract_column(data: pd.DataFrame, instrument: Instrument,
                        rolls: pd.DataFrame | None) -> pd.DataFrame:
    """Add ``contract``: 0, 1, 2... increasing at each roll session (constant 0 for cash
    equities, which do not roll). Without roll metadata a futures series gets no column, so
    strategies that need it refuse to guess."""
    if not instrument.is_margined:
        return data.assign(contract=0)
    if rolls is None:
        return data
    roll_days = pd.to_datetime(pd.Series(sorted(rolls["session"]), dtype=object)).to_numpy()
    days = pd.to_datetime(pd.Series(data["session"].to_numpy(), dtype=object)).to_numpy()
    return data.assign(contract=np.searchsorted(roll_days, days, side="right"))


def run_experiment(exp: Experiment, data: pd.DataFrame | None = None,
                   data_report: DataReport | None = None, rolls: pd.DataFrame | None = None,
                   ) -> ExperimentResult:
    """Load (unless ``data`` is given), run the strategy and backtest, and compute taxes.

    Contract rolls are looked up (MT5 ``$N`` series) unless ``rolls`` is given or ``data``
    already has a ``contract`` column.
    """
    notes: list[str] = []
    if data is None:
        data, data_report = load_experiment_data(exp)
    coverage = check_coverage(data, exp.start_date, exp.end_date)
    if rolls is None and "contract" not in data.columns:
        rolls = _rolls(exp, notes)
    if "contract" not in data.columns:
        data = add_contract_column(data, exp.instrument, rolls)
    signals = run_strategy(exp.strategy, data, exp.params)
    checks = check_no_lookahead(exp.strategy, data, exp.params)
    result = run_backtest(data, signals, exp.backtest_config())
    taxes = day_trade_taxes(result, rate=exp.tax_rate, withholding=exp.withholding_rate)
    equity_after = after_tax_equity(result, taxes)
    return ExperimentResult(
        experiment=exp, data=data, data_report=data_report, coverage=coverage, rolls=rolls,
        signals=signals, lookahead_checks=checks, result=result, summary=summarize(result),
        taxes=taxes, equity_after_tax=equity_after,
        after_tax=after_tax_summary(result, taxes, equity_after),
        monthly=monthly_evolution(result, taxes, equity_after), notes=notes,
    )


# --------------------------------------------------------------------------- report


def safe_name(text: str) -> str:
    """File-system friendly name: letters, digits, '-' and '.' kept; others become '_'."""
    return re.sub(r"[^A-Za-z0-9.-]+", "_", text).strip("_")


def report_path(exp: Experiment, root: str | Path = DEFAULT_REPORT_DIR) -> Path:
    return Path(root) / f"{safe_name(exp.symbol)}_{exp.timeframe}" / f"{exp.slug}.md"


def _git_version() -> str:
    try:
        commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=PROJECT_ROOT,
                                capture_output=True, text=True, check=True).stdout.strip()
        dirty = subprocess.run(["git", "status", "--porcelain", "--", "src"], cwd=PROJECT_ROOT,
                               capture_output=True, text=True, check=True).stdout.strip()
        return commit + (" (with uncommitted changes in src/)" if dirty else "")
    except (OSError, subprocess.CalledProcessError):
        return "unknown"


def _fmt(value, unit: str = "") -> str:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return "n/a"
    if isinstance(value, float) and value == float("inf"):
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


def _table(header: list[str], rows: list[list], align: str | None = None) -> str:
    align = align or "l" + "r" * (len(header) - 1)
    rule = ["---:" if a == "r" else "---" for a in align]
    lines = ["| " + " | ".join(header) + " |", "| " + " | ".join(rule) + " |"]
    for row in rows:
        lines.append("| " + " | ".join(str(c).replace("|", "\\|") for c in row) + " |")
    return "\n".join(lines)


def _summary_table(summary: pd.DataFrame) -> str:
    rows = [[r.section, r.metric, _fmt(r.value, r.unit), r.note]
            for r in summary.itertuples()]
    return _table(["Section", "Metric", "Value", "Note"], rows, align="llrl")


def _status(value, reference, status: str) -> str:
    return status if value == reference else "user setting"


def _assumptions(exp: Experiment) -> list[list[str]]:
    inst = exp.instrument
    rows = [["Instrument", inst.name, "spec in `nexus_trade.market`"],
            ["Initial capital", _fmt(exp.initial_capital, "BRL"), "user setting"]]
    if inst.is_margined:
        rows += [
            ["Contract multiplier", f"R$ {inst.multiplier:.2f} per point",
             _status(inst.multiplier, WIN_CONTRACT_MULTIPLIER,
                     "verified: B3 product page, Clear MT5 spec")],
            ["Tick size", f"{inst.tick_size:g} points",
             _status(inst.tick_size, WIN_TICK_SIZE, "verified: B3 product page, Clear MT5 spec")],
            ["Contracts per trade", str(exp.contracts or inst.lot_size),
             "user setting (reduced if margin is insufficient)"],
            ["Day-trade margin per contract", _fmt(inst.margin_per_unit, "BRL"),
             _status(inst.margin_per_unit, WIN_DAY_TRADE_MARGIN_BRL_ASSUMED,
                     "assumption: R$ 100-155 quoted, broker-dependent")],
            ["Exchange fee per side", f"{_fmt(exp.exchange_fee_per_side, 'BRL')} per contract",
             _status(exp.exchange_fee_per_side, B3_WIN_EXCHANGE_FEE_PER_SIDE,
                     "derived from B3 fee rules; matches Clear's table (R$ 0.50 round trip)")],
            ["Brokerage per side", f"{_fmt(exp.brokerage_per_side, 'BRL')} per contract",
             _status(exp.brokerage_per_side, CLEAR_BROKERAGE_FEE_PER_SIDE,
                     "Clear cost table (user-provided)")],
            ["Slippage per side",
             f"{exp.slippage_ticks_per_side:g} tick = {exp.slippage_points:g} points",
             _status(exp.slippage_ticks_per_side, WIN_DEFAULT_SLIPPAGE_TICKS,
                     "estimated: WING27 spread was 1 tick in 95% of quotes (2026-12-17)")],
        ]
    else:
        rows += [
            ["Lot size", str(exp.lot_size or inst.lot_size),
             _status(exp.lot_size or inst.lot_size, STANDARD_LOT, "verified: B3 standard lot")],
            ["Capital allocation", _fmt(exp.capital_allocation, "pct"), "user setting"],
            ["Fixed cost per order", _fmt(exp.fixed_per_order, "BRL"),
             "unverified: Clear stock brokerage reported as zero"],
            ["Proportional fees", f"{exp.proportional_bps:g} bps per side",
             _status(exp.proportional_bps, B3_DAY_TRADE_FEE_BPS,
                     "verified: B3 cash-equity day-trade fee, lowest tier")],
            ["Slippage per side", f"{exp.slippage_bps:g} bps", "illustrative assumption"],
        ]
    forced = ("off" if not exp.backtest_config().broker_closes else
              f"R$ {exp.forced_close_fee_per_unit:,.2f} per unit, flatten at/after "
              f"{exp.broker_close_time}")
    rows += [
        ["Entry cutoff / forced flatten", _session_rule_text(exp), "user setting"],
        ["Broker forced close (zeragem)", forced, "Clear cost table: R$ 20.00 per contract"],
        ["Fills", "next bar open, slippage against the trade", "engine rule (no look-ahead)"],
        ["Entries", _entry_rules(exp), "strategy definition"],
        ["Stop loss / take profit", _risk_text(exp), "user setting or strategy baseline"],
        ["Maximum holding time", "off" if exp.max_holding_minutes is None
         else f"{exp.max_holding_minutes:g} minutes", "user setting"],
        ["Income tax", f"{exp.tax_rate:.0%} of monthly net day-trade profit, losses carried",
         "IN RFB 1.585/2015"],
        ["IRRF (withheld)", f"{exp.withholding_rate:.0%} of each profitable session, credited",
         "IN RFB 1.585/2015"],
    ]
    return rows


def _session_rule_text(exp: Experiment) -> str:
    if exp.flatten_before_close is None:
        return f"{exp.entry_cutoff} / {exp.flatten_time}"
    return (f"{exp.entry_cutoff_before_close} / {exp.flatten_before_close} minutes before each "
            "session's official close (e.g. 17:30 / 18:00 on an 18:25 close)")


def _entry_rules(exp: Experiment) -> str:
    flat = get_spec(exp.strategy).execution.get("entries_only_when_flat", False)
    rules = ["only while flat" if flat else "reversals allowed"]
    if exp.max_entries_per_session is not None:
        rules.append(f"at most {exp.max_entries_per_session} filled per session")
    return "; ".join(rules)


def _risk_text(exp: Experiment) -> str:
    if exp.stop_loss_points is None and exp.take_profit_points is None:
        return "off"
    def level(v):
        return "off" if v is None else f"{v:g} points"
    return (f"stop {level(exp.stop_loss_points)}, target {level(exp.take_profit_points)} from "
            "the entry fill, rounded to the tick away from it; stop first when both are inside "
            "one bar")


def _monthly_table(monthly: pd.DataFrame) -> str:
    rows = []
    for month, r in monthly.iterrows():
        rows.append([str(month), _fmt(r["trades"], "count"), _fmt(r["win_rate"], "pct"),
                     _fmt(r["gross_pnl"], "BRL"), _fmt(r["fees"], "BRL"),
                     _fmt(r["slippage"], "BRL"), _fmt(r["net_pretax"], "BRL"),
                     _fmt(r["tax_paid"], "BRL"), _fmt(r["net_after_tax"], "BRL"),
                     _fmt(r["equity_end"], "BRL"), _fmt(r["equity_end_after_tax"], "BRL"),
                     _fmt(r["cum_return_after_tax"], "pct")])
    return _table(["Month", "Trades", "Win rate", "Gross P&L", "Fees", "Slippage",
                   "Net before tax", "Tax paid", "Net after tax", "Equity (before tax)",
                   "Equity (after tax)", "Cum. return after tax"], rows)


def _tax_table(taxes: pd.DataFrame) -> str:
    cols = [("net_pretax", "Net result"), ("loss_carry_in", "Loss carried in"),
            ("taxable", "Taxable"), ("tax_due", "Tax due (20%)"),
            ("irrf_withheld", "IRRF withheld"), ("irrf_credit_used", "IRRF credit used"),
            ("darf_paid", "DARF paid"), ("darf_deferred", "DARF deferred"),
            ("loss_carry_out", "Loss carried out"), ("irrf_credit_out", "IRRF credit left")]
    rows = [[str(m)] + [_fmt(float(r[c]), "BRL") for c, _ in cols]
            for m, r in taxes.iterrows()]
    return _table(["Month"] + [label for _, label in cols], rows)


def write_report(res: ExperimentResult, root: str | Path = DEFAULT_REPORT_DIR) -> Path:
    """Write ``<root>/<SYMBOL>_<timeframe>/<slug>.md`` and its PNG charts; return the path."""
    exp, result = res.experiment, res.result
    path = report_path(exp, root)
    figure_dir = path.parent / "figures" / exp.slug
    if figure_dir.exists():
        for old in figure_dir.glob("*.png"):
            old.unlink()
    figures = save_report_figures(result, res.signals, res.data, res.equity_after_tax,
                                  res.monthly, figure_dir)
    spec = get_spec(exp.strategy)
    params = resolved_params(exp.strategy, exp.params)
    sessions = result.sessions[result.sessions["in_period"]]
    pre = res.summary.set_index("metric")["value"]
    post = res.after_tax.set_index("metric")["value"]
    titles = {
        "equity": "Equity before and after tax", "drawdown": "Drawdown",
        "daily_pnl": "Net P&L per session", "monthly_pnl": "Net P&L per month",
        "gains_losses": "Gains and losses per month",
        "trade_pnl": "Distribution of trade results", "costs": "Cumulative costs",
        "worst_session": "Session of the largest losing trade",
    }
    md = [
        f"# {exp.slug}: {exp.symbol} {exp.timeframe}",
        "",
        _table(["", ""], [
            ["Instrument", f"{exp.symbol} ({exp.instrument.name})"],
            ["Data source", {"mt5": "MetaTrader 5 terminal (Clear)", "yahoo": "Yahoo Finance",
                             "file": f"file `{Path(exp.data_file).name}`" if exp.data_file
                             else "file"}[exp.source]],
            ["Timeframe", exp.timeframe],
            ["Period", f"{exp.start_date} to {exp.end_date}"],
            ["Sessions in the period", f"{len(sessions)} ({sessions.index[0]} to "
                                       f"{sessions.index[-1]})"],
            ["Strategy", f"`{exp.strategy}` (report `{exp.slug}`)"],
            ["Net P&L before tax", _fmt(pre["Net P&L (after execution costs)"], "BRL")],
            ["Net P&L after tax", _fmt(post["Net P&L after tax"], "BRL")],
            ["Generated", f"{datetime.now():%Y-%m-%d %H:%M} by `nexus_trade.write_report`, "
                          f"code {_git_version()}"],
        ], align="ll"),
        "",
        "## Strategy",
        "",
        spec.description,
        "",
        _table(["Parameter", "Value"], [[f"`{k}`", f"`{v}`"] for k, v in params.items()],
               align="ll"),
        "",
        "## Assumptions",
        "",
        _table(["Item", "Value", "Status / source"], _assumptions(exp), align="lll"),
        "",
        "## Data quality",
        "",
        "```text",
        res.data_report.summary() if res.data_report is not None else "(no data report)",
        "",
        *res.coverage,
        "```",
        "",
        f"Look-ahead check passed at {res.lookahead_checks} truncation points.",
        "",
    ]
    if res.rolls is not None:
        rolls = [[str(r.session), f"{r.offset_before:,.0f}", f"{r.offset_after:,.0f}",
                  f"{r.offset_before - r.offset_after:,.0f}"] for r in res.rolls.itertuples()]
        md += ["Contract rolls of the continuous series in the loaded window (positions are "
               "flat overnight, so no trade crosses a roll):", "",
               _table(["Session", "Offset before", "Offset after", "Price jump (points)"],
                      rolls) if rolls else "_none_", ""]
    md += [f"> {note}" for note in res.notes]
    md += [
        "## Results before tax",
        "",
        _summary_table(res.summary),
        "",
        "## Results after tax",
        "",
        "Day-trade income tax applied month by month to the results above. Cash timing is "
        "simplified: IRRF is deducted at the end of each profitable session and the DARF at the "
        "end of the month (it is actually due on the last business day of the next month).",
        "",
        _summary_table(res.after_tax),
        "",
        "### Monthly tax computation",
        "",
        _tax_table(res.taxes),
        "",
        "## Monthly evolution",
        "",
        _monthly_table(res.monthly),
        "",
        "## Charts",
        "",
    ]
    for name, file in figures.items():
        rel = file.relative_to(path.parent).as_posix()
        md += [f"### {titles.get(name, name)}", "", f"![{titles.get(name, name)}]({rel})", ""]
    md += [
        "## Notes",
        "",
        "- Simulated on OHLC bars: fills at the next bar's open, no order book or partial fills.",
        "- Taxes are an estimate for an individual with no other day-trade results that month; "
        "not tax advice.",
        "- Price data is not included in this report (provider terms); rerun with "
        "`run_experiment` to reproduce it locally.",
        "",
    ]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(md), encoding="utf-8")
    return path
