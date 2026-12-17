"""Brazilian income tax on day-trade results (individuals), applied after a backtest.

Rules modelled (IN RFB 1.585/2015, arts. 54, 57 and 65; Clear's cost table):

* The monthly net day-trade result (after fees, brokerage and slippage) is taxed at 20%.
* Day-trade losses carry forward indefinitely and offset only future day-trade gains.
* 1% is withheld at source (IRRF) on each session's positive net day-trade result. It is a
  credit against the month's tax; any excess carries forward to later months.
* Tax below R$ 10.00 is not paid that month (no DARF); it carries to the next month.
* Cash timing (simplified): IRRF leaves the account at the end of the profitable session and the
  DARF at the end of the month. In reality the DARF is due on the last business day of the
  following month.

Not modelled: the R$ 1.00 IRRF dispensation, day-trade results from other assets or brokers in
the same month, swing-trade results, and interest/fines. Results are an estimate, not tax advice.
"""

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
    "irrf_withheld", "irrf_credit_used", "irrf_credit_out", "darf_paid", "darf_deferred",
    "loss_carry_out", "tax_paid", "net_after_tax",
]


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

    ``tax_paid`` = IRRF withheld + DARF paid in the month (cash out);
    ``net_after_tax`` = ``net_pretax - tax_paid``. Credits and liabilities left at the end are in
    the last row (``loss_carry_out``, ``irrf_credit_out``, ``darf_deferred``).
    """
    if not (0 <= rate < 1 and 0 <= withholding < 1 and darf_minimum >= 0):
        raise ValueError("invalid tax parameters")
    daily = session_results(result)
    months = pd.PeriodIndex(pd.to_datetime(daily.index), freq="M")
    trades_per_month = result.trades.groupby(
        pd.PeriodIndex(pd.to_datetime(result.trades["session"]), freq="M")).size()

    loss_carry = irrf_credit = deferred = 0.0
    rows = {}
    for month in months.unique():
        days = daily[months == month]
        net = float(days.sum())
        irrf = withholding * float(days.clip(lower=0).sum())
        loss_in = loss_carry
        if net > 0:
            offset = min(net, loss_carry)
            taxable = net - offset
            loss_carry -= offset
        else:
            taxable = 0.0
            loss_carry += -net
        tax_due = rate * taxable
        available = irrf_credit + irrf
        used = min(tax_due, available)
        irrf_credit = available - used
        payable = tax_due - used + deferred
        if payable < darf_minimum:
            darf_paid, deferred = 0.0, payable
        else:
            darf_paid, deferred = payable, 0.0
        tax_paid = irrf + darf_paid
        rows[month] = {
            "sessions": len(days), "trades": int(trades_per_month.get(month, 0)),
            "net_pretax": net, "loss_carry_in": loss_in, "taxable": taxable,
            "tax_due": tax_due, "irrf_withheld": irrf, "irrf_credit_used": used,
            "irrf_credit_out": irrf_credit, "darf_paid": darf_paid, "darf_deferred": deferred,
            "loss_carry_out": loss_carry, "tax_paid": tax_paid, "net_after_tax": net - tax_paid,
        }
    table = pd.DataFrame.from_dict(rows, orient="index", columns=TAX_COLUMNS)
    table.index.name = "month"
    table.attrs.update(rate=rate, withholding=withholding, darf_minimum=darf_minimum)
    return table


def after_tax_equity(result: BacktestResult, taxes: pd.DataFrame) -> pd.Series:
    """Bar-close equity minus taxes paid so far (IRRF at session end, DARF at month end)."""
    p = result.portfolio
    withholding = taxes.attrs.get("withholding", DAY_TRADE_WITHHOLDING_RATE)
    daily = session_results(result)
    outflow = pd.Series(0.0, index=p.index)
    last_bar_of_session = p.groupby("session").tail(1)
    irrf = withholding * daily.clip(lower=0)
    session_irrf = irrf.reindex(last_bar_of_session["session"]).to_numpy()
    outflow.loc[last_bar_of_session.index] += session_irrf
    month = pd.PeriodIndex(p.index.tz_localize(None), freq="M")
    last_bar_of_month = pd.Series(p.index, index=month).groupby(level=0).last()
    darf = taxes["darf_paid"].reindex(last_bar_of_month.index, fill_value=0.0)
    outflow.loc[last_bar_of_month.to_numpy()] += darf.to_numpy()
    return (p["equity"] - outflow.cumsum()).rename("equity_after_tax")


def after_tax_summary(result: BacktestResult, taxes: pd.DataFrame,
                      equity_after: pd.Series) -> pd.DataFrame:
    """Summary rows (section, metric, value, unit, note), like ``metrics.summarize``."""
    initial = result.config.initial_capital
    final = float(equity_after.iloc[-1])
    last = taxes.iloc[-1] if len(taxes) else pd.Series(0.0, index=TAX_COLUMNS)
    dd_brl, dd_pct = max_drawdown(equity_after, initial)
    rate, withholding = taxes.attrs.get("rate"), taxes.attrs.get("withholding")
    rows = [
        ("Income tax due", float(taxes["tax_due"].sum()), "BRL",
         f"{rate:.0%} of monthly taxable day-trade profit"),
        ("IRRF withheld", float(taxes["irrf_withheld"].sum()), "BRL",
         f"{withholding:.0%} of each profitable session's net result"),
        ("DARF paid", float(taxes["darf_paid"].sum()), "BRL", "tax due minus IRRF credit"),
        ("Total tax paid", float(taxes["tax_paid"].sum()), "BRL", "IRRF + DARF (cash out)"),
        ("Final capital after tax", final, "BRL", "cash basis"),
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
