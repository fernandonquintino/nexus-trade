# What can be evaluated next

**First choice: a proper study of a CDI-based mix, then swing trading across many markets.** Both use free daily data that covers more than 20 years, and both can be judged sooner than another day-trade rule on WIN.

| # | Idea | What the first test said | Data | Work | Priority |
| --- | --- | --- | --- | --- | --- |
| 1 | [Mostly CDI, small diversified positions](#1-mostly-cdi-with-small-diversified-positions) | Slightly better than CDI since 2005, equal since 2022 | Free | Medium | **High** |
| 2 | [Frozen rules on WIN before 2022](#2-frozen-rules-on-older-win-data) | Not tested | To be found | Small | **High** |
| 3 | [Swing trading, 10 or more markets](#3-swing-trading-across-many-markets) | One market was not enough | Free | Large | **Medium** |
| 4 | [Gold](#4-gold) | Only tested inside the CDI mix | Free | Small to medium | **Medium** |
| 5 | [Machine learning for risk](#5-machine-learning-for-risk) | The day's range is partly predictable | Already here | Medium | **Medium** |
| 6 | [Machine learning for direction](#6-machine-learning-for-direction) | A coin flip | More markets or order data | Large | Low |
| 7 | [Pairs of similar assets](#7-pairs-of-similar-assets) | Costs take most of the gain | Partly here | Medium | Low |
| 8 | [Options](#8-options) | Not tested | Not available yet | Large | Low |
| 9 | [Order book and very fast trading](#9-order-book-and-very-fast-trading) | Not tested | Tick data | Very large | Not advised |

**Work:** small reuses the current code, medium adds one new part, large needs a new engine or new data.

## 1. Mostly CDI with small diversified positions

- **Question:** can small positions in stocks and gold add to CDI without a bad year?
- **What is known:** 70% CDI with 10% each in the Ibovespa, S&P 500 in reais and gold made 11.9% a year since 2005, against 10.8% for CDI. Its worst year was +5.9% and its worst fall 6.3%. The advantage was 1.2 points a year, with a range from -0.4 to 2.7. Since 2022 it only matched CDI.
- **What is missing:** real ETFs with their fees, income tax, and the cost of rebalancing.
- **How to test:** use LFTS11 or Tesouro Selic, BOVA11, IVVB11 and GOLD11, with fixed weights decided beforehand and rebalancing once or twice a year. For years before an ETF existed, use its index minus the fee.
- **Stop if:** after fees and tax it does not beat CDI over 20 years, or its worst year is negative.

## 2. Frozen rules on older WIN data

- **Question:** do SMA 50/200, the dollar gap and the candle rule work on years nobody here has looked at?
- **What is needed:** WIN and WDO minute candles from before 2022. See [data sources](data-sources.md).
- **How to test:** the three rules exactly as frozen, once, with no new settings.
- **Stop if:** a rule loses money there. It would leave the list, whatever it did later.
- **Why it matters:** it gives clean evidence now, instead of after years of waiting.

## 3. Swing trading across many markets

- **Question:** does following trends for weeks work when spread over many markets?
- **What is known:** holding the Ibovespa only when it was above its 100- to 250-day average did not reliably beat CDI (from -1.6 to +0.5 points a year). One market gives too few trades to tell.
- **Markets to include:** Ibovespa, S&P 500, dollar, euro, gold, oil, corn, coffee, cattle and interest rates, with bitcoin as an option. For most of them, what can really be bought in Brazil is a B3 future or an ETF.
- **How to test:** daily prices, one or two classic trend rules with round settings, the same risk in every market, and results compared with CDI.
- **Costs:** low, since there are few trades. Fees for holding overnight are in [trading costs](trading-costs.md). The overnight margin is far higher than for day trade.
- **What is missing:** an engine that holds positions overnight ([bottleneck 7](bottlenecks.md#7-the-engine-is-day-trade-only)).
- **Stop if:** the whole group does not beat CDI after costs in both halves of the history.

## 4. Gold

There are three different questions, and they should not be mixed:

| Question | Product | Data | View |
| --- | --- | --- | --- |
| Does gold make the CDI mix safer? | Gold ETF such as GOLD11 (0.55% a year) | Daily, free, 20 years | **Start here**, as part of idea 1 |
| Does a trend rule work on gold? | Gold future (GLD) or the ETF | Daily, free | Part of idea 3, never gold alone |
| Can gold be day traded? | GLD: 1 ounce, tick of US$ 0.25 | 1-minute world price, free; GLD's own minutes would come from the terminal | Low priority |

- **Cost of day trading GLD:** about 0.012% per round trip, close to the mini dollar and almost three times WIN, if the spread is one tick. That spread was not measured.
- **Two risks at once:** gold is priced in dollars, so in reais the result also depends on the exchange rate.
- **Before studying day trade:** check that GLD is available in Clear's terminal, how many years it has, and its spread and volume during the day.
- **Stop if:** the spread is usually more than two ticks, or there is less than two years of history.

## 5. Machine learning for risk

- **Question:** can a model predict how much the market will move, even without knowing the direction?
- **What is known:** yes, in part. The range of the last 20 days had a correlation of 0.44 with the next day's range in 2023-2024, and 0.23 in 2025-2026.
- **Use:** smaller positions and wider stops on days expected to be agitated. This does not create profit by itself. It makes the result steadier for a rule that already works.
- **How to test:** predict the day's range with a simple average first, then with a model, retraining only on past data. Keep the model only if it beats the average.
- **Stop if:** the falls do not get clearly smaller for the same return.

## 6. Machine learning for direction

- **Question:** can a model say whether WIN will rise or fall today?
- **What is known:** no, with the data used. Fourteen features known at 10:00 gave scores of 0.52 and 0.49, where 0.50 is a coin flip. One version made 300 a month in 2023-2024 and then lost 175 a month in 2025-2026.
- **Why it is hard:** five years give about 1,240 days, very few for a model with many inputs. It can memorise them.
- **What would change the answer:** many more examples, such as 50 stocks over 15 years with the question "which will do better than the others", or order-by-order data.
- **Combining the existing signals with a model** has the same problem: the signals have little to combine.
- **Stop if:** the score on unseen years stays below about 0.53, or the gain does not pay the costs.

## 7. Pairs of similar assets

- **Question:** can two similar assets be traded against each other when their prices drift apart?
- **What is known:** PETR4 against PETR3 gained about R$ 9 per trade on R$ 10,000 a side, after costs took two thirds. ITUB4 against BBDC4 had no profitable setting. The mini against the full index differs by one tick, less than the cost.
- **What is missing:** the cost of borrowing the share to sell it, and a test on years not yet seen.
- **Better form:** pairs held for days or weeks, so the fixed cost weighs less.
- **Stop if:** the average gain per trade is not at least twice the cost.

## 8. Options

- **Question:** can options limit the loss on extreme days, or earn a steady premium?
- **What is needed:** historical option prices with bid and ask, which the project does not have.
- **Warning:** selling options earns small amounts most months and can lose many months at once, as on 26 October 2026. A backtest without extreme days would look excellent and be wrong.
- **Suggestion:** consider only buying protection, and only once there is something worth protecting.

## 9. Order book and very fast trading

- **Why not:** it needs data on every order, servers next to the exchange and very low fees. The competition is professional. An individual with a normal connection starts behind.

## What not to repeat

| Idea | Why |
| --- | --- |
| More indicators, hours or settings on WIN | About 12,000 combinations tried; each new search makes a lucky winner more likely |
| 1-minute versions of the classic indicators | Every baseline lost to costs |
| Filters by type of market (trend, volatility, volume) | The best filter changed from one period to the next |
| Combining the seven classic strategies | They cancel each other out and add up the costs |
| SMA 50/200 day trading on stocks or the dollar | The dollar, four large stocks and BOVA11 all lost in the test period |
| SMA 50/200 on 10- to 60-minute candles | Weaker than on 5 minutes, and a loss on 60 |

## Before starting any of these

Write down four things: the exact rule, the period that will not be looked at, the comparison with CDI after tax, and the result that ends the study. The numbers quoted above come from the [comparison study](../outputs/reports/studies/comparison/summary.md) and the [wider search](../outputs/reports/studies/oil/comparison.md). Most are quick tests, not full studies.
