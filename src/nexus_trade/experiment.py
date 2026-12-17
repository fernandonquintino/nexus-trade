"""One-call research pipeline: data -> strategy -> backtest -> taxes -> Markdown report.

    exp = Experiment.win("2026-06-01", "2026-12-16")        # WIN$N from the Clear MT5 terminal
    res = run_experiment(exp)
    path = write_report(res)  # outputs/reports/WIN_N_5m/moving_average_sw_9_lw_21_rs.md

Every number in the report comes from the same objects the notebooks use (``run_backtest``,
``summarize``, ``taxes``), so a report and a notebook run with the same settings agree.
"""

import re
import subprocess
from dataclasses import dataclass, field, replace
from datetime import datetime, timedelta
from pathlib import Path

import pandas as pd

from nexus_trade.backtest import BacktestConfig, BacktestResult, CostModel, run_backtest
from nexus_trade.data import (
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
    # Session rules
    entry_cutoff: str = "16:30"
    flatten_time: str = "16:45"
    # Taxes
    tax_rate: float = DAY_TRADE_INCOME_TAX_RATE
    withholding_rate: float = DAY_TRADE_WITHHOLDING_RATE

    def __post_init__(self):
        if self.source not in ("mt5", "yahoo", "file"):
            raise ValueError("source must be 'mt5', 'yahoo' or 'file'")
        if self.source == "file" and not self.data_file:
            raise ValueError("source='file' needs data_file")

    @classmethod
    def win(cls, start, end, symbol: str = "WIN$N", **overrides) -> "Experiment":
        """WIN mini Ibovespa future from the Clear MT5 terminal, with the documented costs."""
        defaults = dict(
            symbol=symbol, start=start, end=end, instrument=WIN, source="mt5",
            params={"short_window": 9, "long_window": 21, "reset_each_session": True},
            capital_allocation=1.0, contracts=1,
            brokerage_per_side=CLEAR_BROKERAGE_FEE_PER_SIDE,
            exchange_fee_per_side=B3_WIN_EXCHANGE_FEE_PER_SIDE,
            slippage_ticks_per_side=WIN_DEFAULT_SLIPPAGE_TICKS,
            entry_cutoff="17:30", flatten_time="18:00",
        )
        return cls(**{**defaults, **overrides})

    @classmethod
    def stock(cls, symbol: str, start, end, **overrides) -> "Experiment":
        """B3 cash equity (long-only, 100-share lots), with the documented costs."""
        defaults = dict(
            symbol=symbol, start=start, end=end, instrument=CASH_EQUITY, source="yahoo",
            params={"short_window": 9, "long_window": 21},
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
            flatten_time=self.flatten_time, instrument=self.instrument, contracts=self.contracts,
            forced_close_fee_per_unit=self.forced_close_fee_per_unit,
            broker_close_time=self.broker_close_time,
        )

    @property
    def slug(self) -> str:
        return strategy_slug(self.strategy, self.params)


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


def _rolls(exp: Experiment, notes: list[str]) -> pd.DataFrame | None:
    if not (exp.source == "mt5" and exp.instrument.is_margined and exp.symbol.endswith("$N")):
        return None
    from nexus_trade.mt5 import continuous_roll_sessions
    try:
        load_from = exp.start_date - timedelta(days=exp.warmup_days)
        return continuous_roll_sessions(load_from, exp.end_date, unadjusted=exp.symbol,
                                        additive=exp.symbol[:-1] + "D", server_tz=exp.server_tz)
    except Exception as exc:  # terminal offline: report it, the backtest itself still runs
        notes.append(f"Contract roll detection skipped: {exc}")
        return None


def run_experiment(exp: Experiment, data: pd.DataFrame | None = None,
                   data_report: DataReport | None = None) -> ExperimentResult:
    """Load (unless ``data`` is given), run the strategy and backtest, and compute taxes."""
    notes: list[str] = []
    if data is None:
        data, data_report = load_experiment_data(exp)
    coverage = check_coverage(data, exp.start_date, exp.end_date)
    rolls = _rolls(exp, notes)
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
        ["Entry cutoff / forced flatten", f"{exp.entry_cutoff} / {exp.flatten_time}",
         "user setting"],
        ["Broker forced close (zeragem)", forced, "Clear cost table: R$ 20.00 per contract"],
        ["Fills", "next bar open, slippage against the trade", "engine rule (no look-ahead)"],
        ["Income tax", f"{exp.tax_rate:.0%} of monthly net day-trade profit, losses carried",
         "IN RFB 1.585/2015"],
        ["IRRF (withheld)", f"{exp.withholding_rate:.0%} of each profitable session, credited",
         "IN RFB 1.585/2015"],
    ]
    return rows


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
