"""B3 (Brasil, Bolsa, Balcão) market facts and instrument specs used by the framework.

Every value here is either *verified* (with source and access date) or explicitly
marked as an *assumption*. Exchange rules change: re-check the sources before
relying on these numbers for real trading.
"""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import date, datetime, time
from zoneinfo import ZoneInfo

TIMEZONE = "America/Sao_Paulo"
CURRENCY = "BRL"

# Standard round lot for most B3 cash equities, including PETR4 (verified: B3
# "Bora Investir" glossary, accessed 2026-12-08). Quantities of 1-99 trade in the
# separate fractional market under the "F" ticker suffix (e.g. PETR4F), which has
# its own order book; lot_size=1 only approximates trading there.
STANDARD_LOT = 100

# B3 cash-equity DAY-TRADE fees, lowest volume tier (monthly day-trade ADTV up to
# R$ 0.2 million): 0.00500% negotiation + 0.01800% CCP = 0.0230% of traded value,
# charged on each side; rates include PIS/COFINS and ISS. Higher tiers go down to
# 0.0115%. Non-day-trade rate: 0.0300%.
# Verified on the official B3 fee page (no effective date shown), accessed 2026-12-08:
# https://www.b3.com.br/pt_br/produtos-e-servicos/tarifas/listados-a-vista-e-derivativos/renda-variavel/tarifas-de-acoes-e-fundos-de-investimento/a-vista/
B3_DAY_TRADE_FEE_BPS = 2.3

# Clear Corretora brokerage for stocks: third-party 2026 reviews report R$ 0.00 for
# self-directed electronic orders (conditions apply). NOT verified: Clear's own cost
# page refused automated access (HTTP 403) on 2026-12-08. Treat as an assumption.
CLEAR_STOCK_BROKERAGE_BRL_UNVERIFIED = 0.0

_NEW_YORK = ZoneInfo("America/New_York")


def b3_session_hours(day: date) -> tuple[time, time]:
    """Regular session (opening auction to end of closing call) for B3 cash equities.

    B3 shifts the equities schedule when the United States enters/leaves daylight
    saving time:

    * US DST in effect  -> 10:00-17:00 (continuous trading to 16:55, closing call 16:55-17:00)
    * otherwise         -> 10:00-18:00 (continuous trading to 17:55, closing call 17:55-18:00)

    Verified for 2026: B3 hours page (10:00-17:55 + call to 18:00, accessed 2026-12-08),
    press coverage of the 2026-11-03 change, and Yahoo intraday data for Sep-Dec 2026.
    Earlier years had different schedules (e.g. after-market sessions, pandemic hours),
    and exceptional days (Ash Wednesday opens at 13:00, year-end) are not modelled.
    Pass your own function to ``prepare_data(schedule=...)`` if you need another rule.
    """
    noon_new_york = datetime.combine(day, time(12, 0), tzinfo=_NEW_YORK)
    if noon_new_york.dst():
        return time(10, 0), time(17, 0)
    return time(10, 0), time(18, 0)


def b3_win_session_hours(day: date) -> tuple[time, time]:
    """Regular session (opening auction to close) of the B3 mini Ibovespa future (WIN).

    * 2024 onwards: 09:00-18:25 all year. Verified for 2026: B3 circulars OC 005/2026-PRE
      (schedule from 2026-03-09) and OC 055/2026-VNC (from 2026-11-03), accessed 2026-12-17.
    * 2022-2023: 09:00-17:55 while US daylight saving time was in effect, otherwise 09:00-18:25.
      Derived from the bars of Clear's MT5 feed (WIN$N, 5m: last bar 17:50 in Q2-Q3, 18:20
      otherwise), not from B3 documents.

    Earlier years and exceptional days (Ash Wednesday, year-end) are not modelled.
    """
    noon_new_york = datetime.combine(day, time(12, 0), tzinfo=_NEW_YORK)
    if day.year <= 2023 and noon_new_york.dst():
        return time(9, 0), time(17, 55)
    return time(9, 0), time(18, 25)


@dataclass(frozen=True)
class Instrument:
    """What the engine needs to know about a traded instrument.

    multiplier:   BRL per 1.0 of price per unit (1 for shares; 0.20 per index point for WIN).
    lot_size:     order quantities are multiples of this (100 shares; 1 contract).
    tick_size:    minimum price increment (informational; fills are not rounded to it).
    allow_short:  whether the engine may open short positions.
    margin_per_unit: BRL of margin per unit for margin-traded instruments (futures). ``None``
                  means the full value is paid in cash (cash equities, no leverage).
    schedule:     official session hours per day, used by ``prepare_data``.
    """

    name: str
    multiplier: float = 1.0
    lot_size: int = STANDARD_LOT
    tick_size: float = 0.01
    allow_short: bool = False
    margin_per_unit: float | None = None
    schedule: Callable[[date], tuple[time, time]] = b3_session_hours

    def __post_init__(self):
        if self.multiplier <= 0 or self.tick_size <= 0:
            raise ValueError("multiplier and tick_size must be positive")
        if not isinstance(self.lot_size, int) or self.lot_size < 1:
            raise ValueError("lot_size must be a positive integer")
        if self.margin_per_unit is not None and self.margin_per_unit <= 0:
            raise ValueError("margin_per_unit must be positive (or None for cash payment)")
        if self.allow_short and self.margin_per_unit is None:
            raise ValueError("short selling is only modelled for margin-traded instruments")

    @property
    def is_margined(self) -> bool:
        return self.margin_per_unit is not None

    def ticks_to_points(self, ticks: float) -> float:
        """Price distance of ``ticks`` minimum increments (e.g. 0.5 tick of WIN = 2.5 points)."""
        if ticks < 0:
            raise ValueError("ticks must be non-negative")
        return ticks * self.tick_size


# B3 cash equity: 100-share lots, paid in full, long-only.
CASH_EQUITY = Instrument(name="B3 cash equity")

# Mini Ibovespa future (WIN). Point value R$ 0.20 and tick of 5 points (= R$ 1.00 per
# contract): verified on the B3 product page and in Clear's MT5 symbol spec (WING27:
# tick size 5, tick value R$ 1.00), accessed 2026-12-17. Lot: 1 contract.
WIN_CONTRACT_MULTIPLIER = 0.20
WIN_TICK_SIZE = 5.0

# Day-trade margin per WIN contract: an ASSUMPTION. Clear's minicontract e-book lists R$ 100
# (undated); a B3 article cites R$ 155; B3's product page illustrates 0.5% of notional for day
# trade. Brokers set their own values and change them. Check your broker before relying on it.
WIN_DAY_TRADE_MARGIN_BRL_ASSUMED = 155.0

# B3 fees for a WIN day trade, lowest volume tiers (ADV 1-50, day-trade ADV 1-5):
# tarifa unica R$ 1.97 x contract factor 0.2 = R$ 0.39, minus the 35% day-trade reduction
# = R$ 0.25 per contract per side (emolumentos R$ 0.09 + registro R$ 0.16). Inputs verified on
# the B3 fee page for Ibovespa futures; the order of the steps follows B3's "regras de calculo"
# page, whose formulas are images, so the result is derived, not quoted. Accessed 2026-12-17.
# The settlement fee (R$ 0.30) applies only to positions held to expiry, never to day trades.
B3_WIN_EXCHANGE_FEE_PER_SIDE = 0.25
B3_WIN_EXCHANGE_FEE_ROUND_TRIP = 2 * B3_WIN_EXCHANGE_FEE_PER_SIDE  # R$ 0.50, matches Clear's table

# Clear brokerage on mini contracts: R$ 0.00 per side according to Clear's cost table as
# provided by the user (2026-12-17); third-party sources agree. Clear's pages refuse automated
# access, so it was not read at the source.
CLEAR_BROKERAGE_FEE_PER_SIDE = 0.0

# Clear "zeragem compulsoria": R$ 20.00 per contract plus taxes (taxes not modelled) when Clear
# force-closes an open day trade near the end of the session. Clear's cost table as provided by
# the user (2026-12-17). Clear's cut-off time is not modelled by default; see
# BacktestConfig.broker_close_time.
CLEAR_FORCED_CLOSE_FEE_PER_CONTRACT = 20.0

# Day-trade income tax for individuals (Brazil): 20% of the monthly net day-trade result, with
# 1% withheld at source (IRRF) on positive daily results and credited against the tax due.
# Source: IN RFB 1.585/2015 (arts. 54, 57 and 65), and Clear's cost table as provided by the user.
DAY_TRADE_INCOME_TAX_RATE = 0.20
DAY_TRADE_WITHHOLDING_RATE = 0.01
DARF_MINIMUM_BRL = 10.0  # tax below R$ 10 is carried to the next month (no DARF issued)

WIN = Instrument(
    name="WIN (mini Ibovespa future)",
    multiplier=WIN_CONTRACT_MULTIPLIER,
    lot_size=1,
    tick_size=WIN_TICK_SIZE,
    allow_short=True,
    margin_per_unit=WIN_DAY_TRADE_MARGIN_BRL_ASSUMED,
    schedule=b3_win_session_hours,
)
