# Trading costs

**For the same amount of money, B3's day-trade fees are about 31 times higher in stocks than in the mini index (WIN).** That is the main reason to day trade futures rather than stocks. It says nothing about whether a strategy makes money.

Fees are for the lowest volume tier, which is what an individual pays. Checked on 23 December 2026.

## Cost of one round trip

| Market | Position in the example | B3 fees, R$ | Fees, % of position | Spread, R$ | Total, R$ | Total, % |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| **WIN**, day trade | 33,600 | 0.50 | 0.0015% | 1.00 | **1.50** | **0.0045%** |
| WIN, held overnight | 33,600 | 0.78 | 0.0023% | 1.00 | 1.78 | 0.0053% |
| **Mini dollar (WDO)**, day trade | 57,700 | 2.26 | 0.0039% | 5.00 | **7.26** | **0.0126%** |
| WDO, held overnight | 57,700 | 2.70 | 0.0047% | 5.00 | 7.70 | 0.0133% |
| **Gold future (GLD)**, day trade | 20,600 | 1.12 | 0.0054% | 1.42 | **2.54** | **0.0123%** |
| GLD, held overnight | 20,600 | 2.22 | 0.0108% | 1.42 | 3.64 | 0.0176% |
| **Stock at R$ 39**, day trade | 10,000 | 4.60 | 0.0460% | 2.56 | **7.16** | **0.0716%** |
| Stock at R$ 39, swing trade | 10,000 | 6.00 | 0.0600% | 2.56 | 8.56 | 0.0856% |
| **ETF at R$ 161**, day trade | 10,000 | 4.60 | 0.0460% | 0.62 | **5.22** | **0.0522%** |
| ETF at R$ 161, swing trade | 10,000 | 6.00 | 0.0600% | 0.62 | 6.62 | 0.0662% |

- **Not included:** brokerage, income tax, and the yearly fee of an ETF.
- **Spread:** half a tick lost on entry and half on exit. It was measured only for WIN, on one day. For the other markets it is an assumption, and the real cost can be higher, above all in GLD and in less traded stocks.
- **Prices used:** WIN at 168,000 points, WDO at 5,770, gold at US$ 3,640 an ounce and the dollar at R$ 5.66.

## How far the price must move to pay for the trade

| Market | One contract or lot is worth | Break-even move |
| --- | --- | --- |
| WIN | R$ 0.20 per point | 7.5 points |
| WDO | R$ 10 per point | 0.73 point |
| GLD | 1 ounce, US$ 1 per US$ 1 of price | US$ 0.45 per ounce |
| Stock at R$ 39 | 100 shares, R$ 1 per cent | 2.8 cents |

**The number of trades matters more than the fee.** The two SMA versions pay the same R$ 1.50 per trade:

| Strategy | Trades a month | Cost a month | Average result a month, after costs |
| --- | ---: | ---: | ---: |
| SMA 9/21 | 110 | R$ 165 | -99 |
| SMA 50/200 | 12 | R$ 19 | +97 |

## Where the fees come from

| Market | Calculation, per side | Status |
| --- | --- | --- |
| WIN | R$ 1.97 x 0.2 = R$ 0.39; less 35% for day trade = R$ 0.25 | Derived from B3's tables |
| WDO | US$ 0.97 x R$ 5.5501 = R$ 5.38; x 0.25 = R$ 1.35; less 16% for day trade = R$ 1.13 | Derived; changes with the dollar every month |
| GLD | US$ 0.20 x R$ 5.5501 = R$ 1.11; less 50% for day trade = R$ 0.56 | Derived; changes with the dollar every month |
| Stocks and ETFs | 0.0230% of the value for day trade, 0.0300% otherwise | Verified on B3's page |

- **Sources:** [B3 fee document, version 4.8](https://www.b3.com.br/data/files/B7/30/EB/F8/6C221A103BBB511AAC094EA8/Tarifacao_V4.8_PT.pdf) for futures, and the [stock and ETF fee page](https://www.b3.com.br/pt_br/produtos-e-servicos/tarifas/listados-a-vista-e-derivativos/renda-variavel/tarifas-de-acoes-e-fundos-de-investimento/a-vista/).
- **Dollar rate:** B3 converts with the official rate (PTAX) of the last day of the previous month. The example uses 30 November 2026.
- **Contract sizes:** [WDO](https://www.b3.com.br/pt_br/produtos-e-servicos/negociacao/moedas/futuro-mini-de-taxa-de-cambio-de-reais-por-dolar-comercial.htm) is US$ 10,000 with a tick of 0.5 point (R$ 5). [GLD](https://b3.com.br/pt_br/produtos-e-servicos/negociacao/commodities/ficha-do-produto-8AA8D0CC9DBDCB54019DC0DEE53751E3.htm) is 1 ounce with a tick of US$ 0.25.
- **Holding to expiry** adds a settlement fee per contract: R$ 0.30 for WIN, US$ 0.12 for WDO, US$ 0.50 for GLD.

**Correction to an earlier screen.** The quick test of day trading the dollar assumed R$ 6.50 per round trip. The table gives about R$ 7.26. That test already lost money, so its conclusion stands.

## Broker costs

Clear's pages refuse automated access, so confirm these with the broker.

| Item | Value | Status |
| --- | --- | --- |
| Brokerage on mini contracts and stocks | R$ 0 | Unconfirmed: Clear's cost table for minis, third-party reviews for stocks; conditions may apply |
| Brokerage on GLD | Not found | Ask the broker |
| Position closed by the broker at the end of the day | R$ 20 per contract plus taxes | From Clear's cost table; avoided by closing earlier |
| Smallest day-trade margin, from 2 February 2026 | WIN R$ 155, WDO R$ 140, GLD R$ 135 per contract | [InfoMoney](https://www.infomoney.com.br/?p=3190452), quoting B3; the broker may ask for more |
| Margin to hold overnight | Much higher than for day trade | Ask the broker |

**Margin is not the money at risk.** R$ 155 controls a position of about R$ 33,600. A 1% move in WIN is R$ 336, more than twice the margin.

## Income tax for individuals

| Operation | Rate | Monthly exemption | Withheld at source |
| --- | --- | --- | --- |
| Day trade, any market | 20% of the month's net gain | None | 1% of the day's gain |
| Stocks, swing trade | 15% | Sales up to R$ 20,000 a month | 0.005% of the sale |
| Futures held overnight | 15% | None mentioned by the source; confirm | 0.005% |
| Stock and gold ETFs, not day trade | 15% | Not for stock-index ETFs; confirm for gold | 0.005%; confirm for ETFs |
| CDI and government bond ETFs | 15% to 25%, by the average term of the portfolio | None | Taxed at source |
| Fixed income (CDB, Tesouro Selic) | 22.5% falling to 15% with time held | None | Taxed at source |

- **Losses** offset only gains of the same type: day trade with day trade, the rest with the rest.
- **Payment** is due by the last business day of the following month.
- **Rules in force in 2026:** the proposal to change these rates (MP 1303/2025) lapsed in October 2025.
- **Sources:** [B3 on the lapsed proposal](https://borainvestir.b3.com.br/?p=59887), [stock and day-trade tax](https://www.infomoney.com.br/guias/declarar-acoes-imposto-de-renda-ir/), [futures](https://investimentos.com.br/artigos/como-declarar-mercado-futuro-no-imposto-de-renda-2026/), [exemptions](https://www.contabeis.com.br/noticias/75509/ir-na-bolsa-veja-quais-operacoes-sao-isentas-do-imposto/) and [bond ETFs](https://investoetf.com/etf/lfts11/).

These come mostly from guides, not from the law itself. Confirm with an accountant before filing.

## Yearly fees of some ETFs

| ETF | Follows | Yearly fee |
| --- | --- | ---: |
| BOVA11 | Ibovespa | 0.10% |
| LFTS11 | Government bonds that track the CDI | 0.19% |
| IVVB11 | S&P 500, in reais | 0.23% |
| GOLD11 | Gold | 0.55% |

Sources: [ETFs Brasil, BOVA11 and GOLD11](https://www.etfsbrasil.com.br/comparador/bova11/gold11), [BOVA11 and IVVB11](https://www.etfsbrasil.com.br/comparador/bova11/ivvb11), [Investo](https://investoetf.com/etf/lfts11/). Confirm in each fund's own document.
