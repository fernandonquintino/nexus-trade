# Every strategy compared, new entry windows, and what to try next

**Result: none of the day-trade strategies is a reasonably safe profit yet.**
- **Entering between 10:30 and 11:00** gave your candle rule its best result: +2,192 in 2025-2026, but -544 in 2022-2024.
- **Only 3 of the 20 versions made money in both periods:** SMA 50/200, the dollar gap and the first oil grid winner. All three have intervals that include zero.
- **The CDI rate paid more than any of them.** R$ 10,000 left in CDI earned about R$ 127 a month in 2025-2026, before tax. The best single strategy made R$ 104, with far more risk.

One WIN contract, after costs (R$ 1.50 per trade) and before tax unless stated. Settings were chosen on 2022-2024. The test period is January 2025 to 13 November 2026, where the Brent data ends. It has been looked at many times, so it is no longer a clean test.

## Every strategy

![Every strategy](figures/all_strategies.png)

Sorted by the test period. "Winner" is the grid-search winner on 2022-2024.

| Strategy | Trades (2022-24 / test) | Win rate | 2022-2024, R$ | Test, R$ | Test per month [95% interval] | After tax per month | Test Sharpe | Test max. drawdown |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| SMA 9/21 (baseline) | 4,040 / 2,451 | 38% / 40% | -8,134 | +2,304 | +104 [-469, 637] | +68 | 0.28 | 4,938 |
| **SMA 50/200 (winner)** | 448 / 281 | 51% / 48% | +3,620 | +2,124 | +95 [-162, 385] | +65 | 0.50 | 2,646 |
| Candles, your rule | 460 / 286 | 48% / 54% | -1,755 | +1,485 | +67 [-48, 190] | +52 | 0.80 | 523 |
| **Dollar gap (winner)** | 201 / 139 | 60% / 55% | +9,238 | +1,420 | +64 [-207, 335] | +39 | 0.33 | 5,256 |
| **Oil, first grid winner** | 132 / 115 | 55% / 53% | +939 | +1,316 | +59 [-90, 214] | +47 | 0.53 | 1,477 |
| Donchian baseline | 2,047 / 1,261 | 41% / 43% | -4,542 | +1,190 | +53 [-544, 624] | +29 | 0.13 | 6,044 |
| Candles, grid winner | 148 / 112 | 55% / 49% | +1,221 | -273 | -12 [-88, 64] | -19 | -0.24 | 1,028 |
| Oil, your rule | 282 / 205 | 37% / 37% | -1,140 | -758 | -34 [-112, 46] | -35 | -0.63 | 1,088 |
| Oil, wider grid winner | 269 / 204 | 74% / 64% | +1,888 | -891 | -40 [-134, 54] | -40 | -0.63 | 2,244 |
| Opening range winner | 744 / 461 | 50% / 47% | -622 | -1,284 | -58 [-115, 1] | -60 | -1.44 | 1,726 |
| RSI winner | 1,810 / 1,067 | 69% / 67% | +3,800 | -1,336 | -60 [-432, 298] | -61 | -0.23 | 5,369 |
| Bollinger winner | 1,542 / 936 | 63% / 63% | +1,891 | -1,386 | -62 [-528, 376] | -70 | -0.19 | 7,886 |
| Opening range baseline | 744 / 459 | 46% / 46% | -2,391 | -1,526 | -69 [-126, -14] | -69 | -1.72 | 1,734 |
| EMA 9/21 (baseline) | 3,417 / 2,055 | 31% / 33% | -10,362 | -2,360 | -106 [-604, 400] | -111 | -0.30 | 4,524 |
| RSI baseline | 1,149 / 752 | 64% / 62% | -610 | -2,679 | -120 [-536, 263] | -120 | -0.45 | 7,348 |
| EMA 20/50 (winner) | 590 / 386 | 40% / 37% | -1,659 | -2,819 | -127 [-309, 58] | -127 | -0.99 | 3,218 |
| Donchian winner | 764 / 492 | 49% / 44% | +1,350 | -3,579 | -161 [-640, 332] | -170 | -0.43 | 6,669 |
| Opening gap winner | 213 / 154 | 49% / 31% | -304 | -3,978 | -179 [-383, -62] | -179 | -1.38 | 3,978 |
| Opening gap baseline | 388 / 251 | 48% / 36% | -815 | -4,472 | -201 [-408, -77] | -202 | -1.54 | 4,599 |
| Bollinger baseline | 2,860 / 1,750 | 64% / 61% | -1,072 | -12,140 | -546 [-1,026, -85] | -546 | -1.68 | 13,598 |

Bold: positive in both periods. The dollar strategy never had a separate baseline.

**What the table says:**
- **Grid search does not carry over.** 8 of the 11 winners made money on the years they were chosen from, and 3 did in the test. Trading one contract of the latest winner from each of the ten families would have made +20,422 and then lost 12,004.
- **A high win rate is not an edge.** RSI won 67% of its test trades and still lost money.
- **Mean reversion did worst.** Bollinger, RSI and the opening gap all lost in the test.

### Equity curves

The next three charts use the same money scale. The dashed line separates the years used to choose settings from the test period.

![Your ideas and the dollar gap](figures/ideas.png)

![Trend indicators](figures/indicators_trend.png)

![Mean-reversion indicators](figures/indicators_reversion.png)

### Gains and losses per month

The curves above hide how much is won and given back inside a month. In these charts blue adds up the winning trades, red the losing ones, and the line joins the net results. All ten families are in the [strategies page](../../../../docs/strategies.md).

![Dollar gap, gains and losses per month](figures/gains_losses_dollar.png)

| Strategy | Positive months, 2022-24 | Positive months, test | Average gains, R$ | Average losses, R$ | Average net, R$ | Best month | Worst month |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| SMA 50/200 | 21 of 36 | 10 of 23 | +769 | -671 | +97 | +1,687 (Mar 2026) | -1,334 (Aug 2026) |
| Dollar gap | 26 of 36 | 14 of 23 | +650 | -469 | +181 | +1,920 (Mar 2026) | -1,726 (Oct 2026) |
| Oil, first grid winner | 16 of 36 | 12 of 23 | +302 | -264 | +38 | +1,108 (Mar 2022) | -576 (Jul 2026) |
| Candles, your rule | 9 of 36 | 11 of 23 | +502 | -507 | -5 | +714 (Apr 2024) | -493 (Oct 2023) |
| Candles 10:30-11:00, your rule | 17 of 36 | 14 of 23 | +364 | -335 | +29 | +550 (Mar 2026) | -510 (Jul 2024) |

- **The profit is a small difference between two large numbers.** SMA 50/200 won 769 a month and lost 671.
- **Averages cover all 59 months,** January 2022 to 13 November 2026; the last month is partial.
- **One month can decide a result.** The opening gap winner lost 2,278 in October 2026, more than half of its loss in the test.

## Candle rule: new entry windows

The request named 10:30 to 11:00 twice, so three other windows were run as candidates for the second one. Everything else in the rule is unchanged. This section runs to 16 December 2026, the last stored WIN session.

![Entry windows](figures/candle_windows.png)

| Entry window | Version | Trades (2022-24 / test) | Win rate | 2022-2024, R$ | Test, R$ | Test per month [95% interval] | Test Sharpe |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 10:00-11:00 (original) | your rule | 460 / 299 | 48% / 54% | -1,755 | +1,392 | +60 [-55, 171] | 0.72 |
| | grid winner | 148 / 114 | 55% / 50% | +1,221 | -114 | -5 [-78, 65] | -0.10 |
| **10:30-11:00** | **your rule** | 328 / 201 | 49% / 57% | **-544** | **+2,192** | +94 [-3, 189] | 1.39 |
| | grid winner | 172 / 108 | 53% / 51% | +624 | -3 | 0 [-64, 64] | 0.00 |
| 10:00-10:30 | your rule | 284 / 213 | 49% / 52% | -1,067 | +512 | +22 [-79, 116] | 0.31 |
| | grid winner | 158 / 115 | 55% / 43% | +1,182 | -1,484 | -64 [-136, 5] | -1.23 |
| 10:30-11:30 | your rule | 480 / 297 | 49% / 55% | -1,657 | +1,936 | +83 [-34, 199] | 1.01 |
| | grid winner | 127 / 97 | 62% / 55% | +2,126 | +628 | +27 [-35, 92] | 0.57 |
| 11:00-11:30 | your rule | 316 / 213 | 47% / 48% | -1,843 | -820 | -35 [-138, 70] | -0.50 |
| | grid winner | 450 / 301 | 53% / 50% | +1,587 | -534 | -23 [-139, 98] | -0.28 |

- **10:30-11:00 is the best window for your rule in both periods,** but the improvement over 10:00-11:00 is not measurable: +34 a month [-38, 107] in 2022-2024 and +34 [-63, 129] in the test.
- **Your rule lost money in 2022-2024 in every window.** 2025-2026 suited it; nothing yet says that will continue.
- **Your unchanged rule beat the grid winner in the test in 4 of the 5 windows.**
- **How the winners were chosen:** 432 combinations per window, on 2022-2024 only, saved in `selection_windows.json` before the 2025-2026 results of these windows were read.

## How far this is from a "reasonably safe profit"

- **The bar is high.** CDI paid 14.3% in 2025. R$ 10,000 earned about R$ 127 a month from January 2025 to November 2026, with no trading. Trading profit can come on top of that only if the broker accepts interest-paying collateral.
- **The best combination is SMA 50/200 plus the dollar gap.** They tend to win on different days (correlation -0.24). In the test, one contract of each made 159 a month [-170, 517], or 112 after tax, with a drawdown of 3,712. The pair was put together after seeing these results.
- **A stop does not cap the loss.** On 26 October 2026 WIN opened locked about 15% below Friday's close, halted, and reopened 10,425 points lower. A trade with a 150-point stop (R$ 30) lost R$ 2,087. One contract held over that weekend would have lost R$ 6,205 at the open and R$ 8,290 at the reopening.
- **Waiting for proof takes years.** At the test period's pace, separating the result from luck needs about 40 months for your rule at 10:30-11:00, 394 for SMA 50/200 and 924 for the dollar gap. The 40 is optimistic, because that window was the best of five.

## What to try next

Each idea was given a quick test on data already available. These are screens with simplified rules, not full studies.

| Idea | Quick test | Verdict |
| --- | --- | --- |
| **Mostly CDI, with small diversified positions** (longer than swing) | 70% CDI and 10% each in the Ibovespa, S&P 500 in reais and gold: 11.9% a year since 2005 against 10.8% for CDI. Worst year +5.9%, worst drawdown 6.3%, ahead of CDI in 14 of 22 years. Extra return 1.2 points a year [-0.4, 2.7]; since 2022 it only matched CDI (13.1% against 13.0%). | **First choice for safety** |
| **Follow the three survivors on new data only** | SMA 50/200, the dollar gap and your rule at 10:30-11:00, unchanged and on paper. | **First choice for day trading** |
| **Machine learning for risk, not direction** | The day's range is partly predictable from the last 20 days (correlation 0.44 in 2023-24, 0.23 in 2025-26). That can set the stop and position size. | Worth a study |
| **Swing trading across many assets** | Holding the Ibovespa only above its 100 to 250-day average did not reliably beat CDI (-1.6 to +0.5 points a year). One market is too few. | Only with several markets |
| Machine learning for direction | 14 features known at 10:00 (dollar, S&P, interest rates, Brent, volatility, gap). Accuracy score (AUC) 0.52 and 0.49, where 0.50 is a coin flip. | Not with this data |
| Slower candles | SMA 50/200 on 10, 15 and 30-minute candles was slightly positive in both periods, but far weaker than 5 minutes in 2022-2024. On 60 minutes it lost in the test. | Low priority |
| Another market, day trading | SMA 50/200 unchanged on 5-minute candles: the dollar future, PETR4, VALE3, ITUB4, BBDC4 and BOVA11 all lost in the test, and only PETR4 gained in 2022-2024. | No |
| Classifying the market (trend, range, volatility) | Already tested in the [WIN study](../win/regimes.md): the best filter changed from one period to the next. | No |
| More settings, hours or indicators on WIN | About 12,000 combinations tried so far. Each new search makes a lucky winner more likely. | Stop here |

**Why machine learning for direction is risky here:** taking only the confident trades, logistic regression made 300 a month [21, 564] in 2023-2024. The same method then lost 175 a month in 2025-2026.

### Suggested order

1. **Freeze the three survivors now** and record every new session on paper, with no changes. Write the stopping rule first, for example: stop a strategy when it loses more than its worst past drawdown.
2. **Study the CDI-based mix properly,** with real ETFs, fees, taxes and rebalancing. It is the only idea here that fits "reasonably safe", and it has 20 years of data instead of 5.
3. **Extend swing trading to 10 or more markets** (indexes, currencies, gold, interest rates), judged against CDI. Many independent bets give an answer sooner than more years of WIN.
4. **Use volatility forecasts to size positions** in whatever survives steps 1 to 3.

## Limits

- **The test period is worn out.** The windows, the pair and the list of survivors were all picked with 2025-2026 in view.
- **Swing and mix figures** use index levels, not products: no fund fees or income tax, 0.10% per switch, and no cost for keeping the fixed weights. The S&P 500 series leaves out dividends, which understates it.
- **Dollar future costs are assumed** (R$ 6.50 per round trip; B3's fee table gives about [R$ 7.26](../../../../docs/trading-costs.md), which would make the result worse). Stocks assume B3's 0.023% per side plus half a cent.
- **The slower-candle test is an approximation:** on 5 minutes it gives +4,042 and +1,459, against +3,620 in 2022-2024 from the full engine.
- Backtest results, not investment advice.

Reproduce with `notebooks/09_strategy_comparison.ipynb`. It needs the local market data and stored runs, which are not in the repository, and downloads public data from Yahoo and the central bank.
