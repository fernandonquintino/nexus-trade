# Bottlenecks and how to solve them

**The main limit is not the code. It is that the gains found are small and the clean data is used up.** More searching on the same five years cannot fix that. New years, new markets and a safer base can.

| # | Bottleneck | Best next step | Cost |
| --- | --- | --- | --- |
| 1 | [No untouched data left](#1-no-untouched-data-left) | Get WIN and WDO from before 2022 | Free to check; quote needed |
| 2 | [Small gains take years to prove](#2-small-gains-take-years-to-prove) | Trade more independent markets | Free data, new code |
| 3 | [Too many combinations tried](#3-too-many-combinations-tried) | Stop searching on WIN; write rules first | None |
| 4 | [Cash is hard to beat](#4-cash-is-hard-to-beat) | Study a mix based on CDI | Free data, new code |
| 5 | [Real costs are not measured](#5-real-costs-are-not-measured) | Record bid and ask at signal times | Free |
| 6 | [Stops do not cap the loss](#6-stops-do-not-cap-the-loss) | Smaller positions, tests with extreme days | None |
| 7 | [The engine is day trade only](#7-the-engine-is-day-trade-only) | Add overnight positions and several markets | Development work |
| 8 | [Data comes from one Windows program](#8-data-comes-from-one-windows-program) | Update weekly, keep a backup | None |
| 9 | [Some data has known flaws](#9-some-data-has-known-flaws) | Unadjusted stocks, contract dates for Brent | Free to US$ 299 |
| 10 | [Little capital and tax on gains](#10-little-capital-and-tax-on-gains) | Size by risk, not by margin | None |
| 11 | [No order execution](#11-no-order-execution) | Leave it for last | None now |

## 1. No untouched data left

- **Problem:** there are five years of minute data. The settings were chosen on 2022-2024, and 2025-2026 has been looked at many times. A good result there no longer proves much.
- **Solutions:**
  - **Older data (best).** WIN and WDO before 2022 were never seen here. The three frozen rules could be tested once on them, unchanged. See [data sources](data-sources.md).
  - **Wait.** The [paper-trading page](../outputs/reports/studies/paper/summary.md) records new sessions. It is free and clean, but slow: one year gives 252 sessions.
- **Rule for the older data:** write down which rules will be tested before opening the file, then run each one once. Otherwise it wears out like the rest.

## 2. Small gains take years to prove

- **Problem:** the results swing far more than they gain. At their past pace, the time needed to tell each rule from luck is:

| Rule | Months of data needed |
| --- | ---: |
| Dollar gap | 74 |
| SMA 50/200 | 277 |
| Candles, 10:30-11:00 | 553 |

- **Solutions:**
  - **More independent markets.** Ten markets that move separately, each with the same small advantage, would prove it in about a tenth of the time. Real markets move partly together, so expect less.
  - **Fewer, better reasons.** A rule with a clear cause, such as a price that must converge, needs less proof than a pattern found by search.
- **What does not help:** more minute data for the same days. Going from 5-minute to 1-minute candles adds candles, not new days.

## 3. Too many combinations tried

- **Problem:** about 12,000 combinations were tried. With that many, some look good by chance. Eight of 11 winners made money on the years they were chosen from, and three did afterwards.
- **Solutions:**
  - Stop adding settings, hours and indicators on WIN.
  - Before each study, write the rule, the period, and the result that would end it.
  - Prefer a few round settings over the best of a grid.
  - Keep counting attempts, as the studies already do.

## 4. Cash is hard to beat

- **Problem:** R$ 10,000 in CDI earned about R$ 127 a month in 2025-2026. The best single strategy made R$ 104, with much more risk and work.
- **Solutions:**
  - Compare every result with CDI, not with zero.
  - Start from CDI and add small positions. A quick test since 2005 gave 11.9% a year against 10.8% for CDI, but only matched it after 2022. See [ideas](ideas.md#1-mostly-cdi-with-small-diversified-positions).
  - Ask the broker whether Tesouro Selic or a CDB can be used as margin. Then the money earns interest while it backs the trades.

## 5. Real costs are not measured

- **Problem:** the cost per trade includes an estimate of 2.5 points lost on each order, taken from one day of WIN quotes. Fast moves, openings and halts cost more. No real order was ever compared with the simulation.
- **Solutions:**
  - **Free:** record the bid and ask from MetaTrader at each signal time and compare them with the simulated price. This only reads data.
  - **Later:** a small number of real one-contract trades, only after a rule survives the paper test. Fees are about R$ 0.50 each, but the trades can lose much more.
- **Who is most affected:** rules that trade often or use small targets. SMA 50/200 could absorb about 25 points per order in the development years.

Fees by market are in [trading costs](trading-costs.md).

## 6. Stops do not cap the loss

- **Problem:** on 26 October 2026 WIN opened about 15% lower, halted, and reopened 10,425 points below that. A trade with a stop of R$ 30 lost R$ 2,087. One contract held over the weekend would have lost R$ 8,290.
- **Solutions:**
  - Size the position for an extreme day, not for the stop.
  - Keep money in the account well above the margin.
  - Always keep the extreme days in the tests.
  - For positions held overnight, study options, which have a known maximum loss. They need new data and cost money every month.

## 7. The engine is day trade only

- **Problem:** the backtester closes everything each day and holds one market at a time. Swing trading, gold held for weeks and CDI mixes cannot be tested properly. Earlier results on these were quick approximations.
- **What is needed:**
  - positions held overnight, with daily settlement for futures;
  - contract changes, dividends and the interest earned on idle cash;
  - several markets sharing one account, with opposite positions netted;
  - the 15% tax rules next to the day-trade ones.
- **Suggestion:** a separate, simple daily engine. Most swing questions need only daily prices, and the current engine stays as it is.

## 8. Data comes from one Windows program

- **Problem:** WIN data needs MetaTrader open and logged in on this computer. The server keeps about five years, so old days may disappear from it. Without regular updates, there could be gaps that cannot be filled.
- **Solutions:**
  - Run the weekly update, `python -m nexus_trade.paper`.
  - Keep a private backup of `data/historical/`. It cannot go to the public repository.
  - Download the other markets again from time to time, not only WIN and WDO.

## 9. Some data has known flaws

| Flaw | Effect | Solution |
| --- | --- | --- |
| Clear's stock prices are adjusted for dividends | Old prices are not the ones traded, which distorts costs and lot sizes | Correct them with B3's free daily file (COTAHIST) |
| Brent has no contract-change dates | Some oil "moves" are only a change of contract | Exchange data with contract dates (Databento or FirstRate) |
| Brent prices are missing in part of 2023 | 52 sessions were not traded | Same |
| Continuous WIN series changes contract every two months | Averages would jump | Already solved: averages restart on those dates |

## 10. Little capital and tax on gains

- **Problem:** the smallest day-trade margin is R$ 155 per WIN contract, but some rules needed more than R$ 8,000 to survive their worst period. Tax takes 20% of the net gain of each month, and losses only reduce future tax.
- **Solutions:**
  - Decide the capital from the worst historical fall, with a safety margin, not from the broker's minimum.
  - With R$ 10,000, trade one contract. The simplest way to lower the risk is not to add contracts.
  - Always read the "after tax" column. In the test period, tax took about a third of the SMA 50/200 result.

## 11. No order execution

- **Problem:** the project only reads market data. It cannot send orders.
- **Suggestion:** keep it that way until a rule passes the one-year paper review. Automation does not improve a rule without an advantage, and it adds new risks such as connection failures and duplicated orders.
