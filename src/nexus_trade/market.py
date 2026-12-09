"""B3 (Brasil, Bolsa, Balcão) market facts used by the framework.

Every value here is either *verified* (with source and access date) or explicitly
marked as an *assumption*. Exchange rules change: re-check the sources before
relying on these numbers for real trading.
"""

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
