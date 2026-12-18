"""Brazilian income tax on day-trade results (individuals), after or during a backtest.

Rules modelled (IN RFB 1.585/2015, arts. 56 and 65; Clear's cost table):

* The monthly net day-trade result (after fees, brokerage and slippage) is taxed at 20%.
* Day-trade losses carry forward indefinitely and offset only future day-trade gains.
* 1% is withheld at source (IRRF) on each session's positive net day-trade result (per
  intermediary). It is deducted from the month's tax; a balance offsets later months' tax
  within the same calendar year (art. 65 par. 8). A balance left at the end of the year can
  only be refunded through the annual return (par. 9): it becomes a refund receivable and is
  never carried into the next year.
* A DARF below R$ 10.00 is not paid; the amount is added to the next DARF (Lei 9.430/1996,
  art. 68; not checked verbatim).
* Cash timing: IRRF leaves the account at the end of the profitable session; the DARF is paid
  on its due date, the last business day of the following month (approximated by the last
  session of that month in the data). Refunds are never counted as cash (cash view); the
  economic view counts the year-end refund when it accrues (an approximation).

Every use goes through one ``TaxAccount`` (post-hoc tables, portfolios and, with
``BacktestConfig.taxes_in_cash``, inside the engine), so all views follow the same rules.

Not modelled: the R$ 1.00 IRRF dispensation, day-trade results from other assets or brokers in
the same month, swing-trade results, and interest/fines. Results are an estimate, not tax advice.
"""

from dataclasses import dataclass, field

import pandas as pd

from nexus_trade.backtest import BacktestResult
from nexus_trade.market import (
    DARF_MINIMUM_BRL,
    DAY_TRADE_INCOME_TAX_RATE,
    DAY_TRADE_WITHHOLDING_RATE,
)
from nexus_trade.metrics import max_drawdown

TAX_COLUMNS = [
    "sessions", "trades", "net_pretax", "loss_carry_in", "taxable", "tax_due",
    "irrf_withheld", "irrf_credit_used", "irrf_credit_out", "irrf_refund", "darf_paid",
    "darf_due", "darf_deferred", "loss_carry_out", "tax_paid", "net_after_tax",
]


@dataclass
class TaxAccount:
    """Running day-trade tax state of one taxpayer (or one account taxed on its own).

    Drive it in time order: ``session_end`` after each session (returns the IRRF withheld),
    ``month_end`` after the month's last session (returns the month's row and schedules the
    DARF), ``pay_due`` at each session end (returns the DARF amounts now due, cash out).
    Balances start at zero unless given (a trader starting at the period's start).
    """

    rate: float = DAY_TRADE_INCOME_TAX_RATE
    withholding: float = DAY_TRADE_WITHHOLDING_RATE
    darf_minimum: float = DARF_MINIMUM_BRL
    loss_carry: float = 0.0
    irrf_credit: float = 0.0
    deferred: float = 0.0
    refund_receivable: float = 0.0
    scheduled: list = field(default_factory=list)  # [(due date, amount)]
    _month_net: float = 0.0
    _month_irrf: float = 0.0
    _month_sessions: int = 0

    def __post_init__(self):
        if not (0 <= self.rate < 1 and 0 <= self.withholding < 1 and self.darf_minimum >= 0):
            raise ValueError("invalid tax parameters")

    def session_end(self, net: float) -> float:
        irrf = self.withholding * max(net, 0.0)
        self._month_net += net
        self._month_irrf += irrf
        self._month_sessions += 1
        return irrf

    def month_end(self, month: pd.Period, due_date) -> dict:
        net, irrf = self._month_net, self._month_irrf
        loss_in = self.loss_carry
        if net > 0:
            offset = min(net, self.loss_carry)
            taxable = net - offset
            self.loss_carry -= offset
        else:
            taxable = 0.0
            self.loss_carry += -net
        tax_due = self.rate * taxable
        available = self.irrf_credit + irrf
        used = min(tax_due, available)
        self.irrf_credit = available - used
        payable = tax_due - used + self.deferred
        if payable < self.darf_minimum:
            darf, self.deferred = 0.0, payable
        else:
            darf, self.deferred = payable, 0.0
            self.scheduled.append((due_date, darf))
        refund = 0.0
        if month.month == 12:  # the credit does not cross the calendar year (art. 65 par. 9)
            refund, self.irrf_credit = self.irrf_credit, 0.0
            self.refund_receivable += refund
        row = {
            "sessions": self._month_sessions, "net_pretax": net, "loss_carry_in": loss_in,
            "taxable": taxable, "tax_due": tax_due, "irrf_withheld": irrf,
            "irrf_credit_used": used, "irrf_credit_out": self.irrf_credit, "irrf_refund": refund,
            "darf_paid": darf, "darf_due": due_date if darf else None,
            "darf_deferred": self.deferred, "loss_carry_out": self.loss_carry,
            "tax_paid": irrf + darf, "net_after_tax": net - irrf - darf,
        }
        self._month_net = self._month_irrf = 0.0
        self._month_sessions = 0
        return row

    def pay_due(self, day) -> float:
        due = [amount for when, amount in self.scheduled if when <= day]
        self.scheduled = [(when, amount) for when, amount in self.scheduled if when > day]
        return float(sum(due))


def darf_due_dates(sessions) -> dict:
    """Month -> DARF due date: the last session of the following month present in
    ``sessions``, else that month's last business day."""
    days = pd.DatetimeIndex(pd.to_datetime(pd.Index(sessions)))
    months = days.to_period("M")
    last = pd.Series(days, index=months).groupby(level=0).max()
    out = {}
    for month in months.unique():
        nxt = month + 1
        out[month] = (last[nxt].date() if nxt in last.index
                      else pd.offsets.BMonthEnd().rollforward(nxt.to_timestamp()).date())
    return out


def taxes_from_daily(daily_net: pd.Series, trades_per_session: pd.Series | None = None,
                     account: TaxAccount | None = None, **params) -> pd.DataFrame:
    """Monthly tax table from a net result per session (index: session dates, every session
    of the period, zeros included). ``account`` carries balances in (default: zeros)."""
    account = account or TaxAccount(**params)
    daily = daily_net.astype(float)
    days = pd.DatetimeIndex(pd.to_datetime(pd.Index(daily.index)))
    months = days.to_period("M")
    due = darf_due_dates(daily.index)
    trades = (trades_per_session.reindex(daily.index, fill_value=0)
              if trades_per_session is not None else pd.Series(0, index=daily.index))
    rows = {}
    for month in months.unique():
        mask = months == month
        for net in daily[mask]:
            account.session_end(float(net))
        row = account.month_end(month, due[month])
        row["trades"] = int(trades[mask].sum())
        rows[month] = row
    table = pd.DataFrame.from_dict(rows, orient="index", columns=TAX_COLUMNS)
    table.index.name = "month"
    table.attrs.update(rate=account.rate, withholding=account.withholding,
                       darf_minimum=account.darf_minimum)
    return table


def session_results(result: BacktestResult) -> pd.Series:
    """Net day-trade result per session in the backtest period (0 for sessions without trades)."""
    sessions = pd.Index(result.portfolio["session"].unique(), name="session")
    by_session = result.trades.groupby("session")["net_pnl"].sum()
    return by_session.reindex(sessions, fill_value=0.0).astype(float)


def day_trade_taxes(
    result: BacktestResult,
    rate: float = DAY_TRADE_INCOME_TAX_RATE,
    withholding: float = DAY_TRADE_WITHHOLDING_RATE,
    darf_minimum: float = DARF_MINIMUM_BRL,
) -> pd.DataFrame:
    """Monthly tax table (index: month as ``Period``) following the module rules.

    ``tax_paid`` = IRRF withheld + the DARF generated for the month (paid on ``darf_due``);
    ``net_after_tax`` = ``net_pretax - tax_paid``; ``irrf_refund`` = the credit left at the
    end of December, refundable through the annual return (not cash in this module).
    """
    trades = result.trades.groupby("session").size()
    return taxes_from_daily(session_results(result), trades, rate=rate,
                            withholding=withholding, darf_minimum=darf_minimum)


def tax_cash_flows(daily_net: pd.Series, taxes: pd.DataFrame) -> pd.Series:
    """Cash out per session (IRRF that day + DARF paid that day), cash view (no refunds)."""
    withholding = taxes.attrs.get("withholding", DAY_TRADE_WITHHOLDING_RATE)
    flows = withholding * daily_net.astype(float).clip(lower=0)
    days = pd.Index(daily_net.index)
    for due, amount in zip(taxes["darf_due"], taxes["darf_paid"], strict=True):
        if amount and due is not None:
            on_or_after = days[days >= due]
            if len(on_or_after):  # due after the period: still owed at the end
                flows.loc[on_or_after[0]] += amount
    return flows


def after_tax_equity(result: BacktestResult, taxes: pd.DataFrame) -> pd.Series:
    """Bar-close equity minus taxes paid so far, cash view: IRRF at the session's last bar,
    DARF at the last bar of its due session; refunds are not counted."""
    p = result.portfolio
    daily = session_results(result)
    flows = tax_cash_flows(daily, taxes)
    outflow = pd.Series(0.0, index=p.index)
    last_bar_of_session = p.groupby("session").tail(1)
    outflow.loc[last_bar_of_session.index] = (
        flows.reindex(last_bar_of_session["session"]).to_numpy())
    return (p["equity"] - outflow.cumsum()).rename("equity_after_tax")


def after_tax_summary(result: BacktestResult, taxes: pd.DataFrame,
                      equity_after: pd.Series) -> pd.DataFrame:
    """Summary rows (section, metric, value, unit, note), like ``metrics.summarize``."""
    initial = result.config.initial_capital
    final = float(equity_after.iloc[-1])
    last = taxes.iloc[-1] if len(taxes) else pd.Series(0.0, index=TAX_COLUMNS)
    dd_brl, dd_pct = max_drawdown(equity_after, initial)
    rate, withholding = taxes.attrs.get("rate"), taxes.attrs.get("withholding")
    paid_in_period = float(result.portfolio["equity"].iloc[-1]) - final
    owed_after = max(float(taxes["tax_paid"].sum()) - paid_in_period, 0.0)
    rows = [
        ("Income tax due", float(taxes["tax_due"].sum()), "BRL",
         f"{rate:.0%} of monthly taxable day-trade profit"),
        ("IRRF withheld", float(taxes["irrf_withheld"].sum()), "BRL",
         f"{withholding:.0%} of each profitable session's net result"),
        ("DARF paid", float(taxes["darf_paid"].sum()), "BRL", "tax due minus IRRF credit"),
        ("Total tax paid", float(taxes["tax_paid"].sum()), "BRL",
         "IRRF + DARF generated in the period (cash out on their dates)"),
        ("Final capital after tax", final, "BRL",
         "cash basis: DARF due after the period end and refunds not included"),
        ("DARF due after the period end", owed_after, "BRL",
         "generated in the last month, due the following month"),
        ("IRRF refund receivable", float(taxes["irrf_refund"].sum()), "BRL",
         "credit left at a year end: refundable via the annual return, not counted as cash"),
        ("Net P&L after tax", final - initial, "BRL", ""),
        ("Total return after tax", (final - initial) / initial, "pct", ""),
        ("Maximum drawdown after tax", dd_brl, "BRL", "peak-to-trough on after-tax equity"),
        ("Maximum drawdown after tax (%)", dd_pct, "pct", "relative to the running peak"),
        ("Loss carryforward left", float(last["loss_carry_out"]), "BRL",
         "offsets future day-trade gains"),
        ("IRRF credit left", float(last["irrf_credit_out"]), "BRL",
         "offsets future day-trade tax"),
        ("DARF deferred (owed)", float(last["darf_deferred"]), "BRL",
         "below the R$ 10 minimum, payable with a later DARF"),
    ]
    return pd.DataFrame([{"section": "After tax", "metric": m, "value": v, "unit": u, "note": n}
                         for m, v, u, n in rows])


def monthly_evolution(result: BacktestResult, taxes: pd.DataFrame,
                      equity_after: pd.Series) -> pd.DataFrame:
    """Month-by-month table: trading activity, costs, P&L before and after tax, equity."""
    t, p = result.trades, result.portfolio
    trade_month = pd.PeriodIndex(pd.to_datetime(t["session"]), freq="M")
    g = t.groupby(trade_month)
    bar_month = pd.PeriodIndex(p.index.tz_localize(None), freq="M")
    out = pd.DataFrame(index=taxes.index)
    out["trades"] = taxes["trades"]
    out["win_rate"] = (g["net_pnl"].apply(lambda x: (x > 0).mean())
                       .reindex(out.index).astype(float))
    out["gross_pnl"] = g["gross_pnl"].sum().reindex(out.index, fill_value=0.0)
    out["fees"] = g["fees"].sum().reindex(out.index, fill_value=0.0)
    out["slippage"] = g["slippage_cost"].sum().reindex(out.index, fill_value=0.0)
    out["net_pretax"] = taxes["net_pretax"]
    out["tax_paid"] = taxes["tax_paid"]
    out["net_after_tax"] = taxes["net_after_tax"]
    out["equity_end"] = p["equity"].groupby(bar_month).last().reindex(out.index)
    out["equity_end_after_tax"] = equity_after.groupby(bar_month).last().reindex(out.index)
    out["cum_return_after_tax"] = out["equity_end_after_tax"] / result.config.initial_capital - 1
    return out
