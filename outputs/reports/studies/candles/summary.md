# Candle momentum on WIN: backtest, grid search and holdout

**Result: positive in the holdout, but not proven.** The original rule lost R$ 57 in 2022-2024 and made R$ 691 in 2025-2026, but the 95% interval of its holdout monthly result includes zero. A 288-combination grid with the stop and target fixed at 400 points found a winner that did no better than the original rule in the holdout (R$ 1 per month more, interval −85 to +92). Both did better than simply buying every day at the same time with the same exits, which lost in both periods.

One WIN contract, after R$ 1.50 of costs per trade, before tax unless stated. Development: 2022-01-01 to 2024-12-31. Holdout: 2025-01-01 to 2026-12-16 (the last cached session).

![Development and holdout](figures/dev_holdout.png)

## The rule

On 5-minute candles, buy at the next candle's open when all three conditions hold:

1. The last 3 candles of the session are positive (close above open).
2. Each of them closes above its own 9-candle average.
3. The 50-candle average is above the 200-candle average.

The entry must fill between 10:00 and 10:55, so the last signal candle is 10:50-10:55. Stop and target are both 400 points (R$ 80 per contract, 0.24% of the index at 168,000). Otherwise the trade closes at the end of the session. At most one entry per session.

Choices the rule left open:
- **"Above the 9 average":** the close is above it. The grid also tested the whole candle, with its low above the average.
- **Averages:** they run across sessions, so SMA 200 on 5-minute candles covers about two sessions. They restart when the futures contract changes, because the continuous series jumps then; this removes about two sessions after each roll for SMA 200.
- **Both levels touched in the same candle:** the stop is assumed. This happened in 2 of the 456 trades of the two main rules.

With a 1:1 stop and target, the rule breaks even after costs at a 50.9% win rate.

## Results

| | Your rule, development | Your rule, holdout | Grid winner, development | Grid winner, holdout |
| --- | ---: | ---: | ---: | ---: |
| Trades | 153 | 114 | 109 | 80 |
| Win rate | 51% | 54% | 53% | 56% |
| Net per trade (R$) | -0.37 | +6.06 | +3.89 | +9.06 |
| **Net total (R$)** | **-57** | **+691** | **+425** | **+725** |
| Net per month (R$) | -2 | +30 | +12 | +31 |
| 95% interval per month | [-58, 52] | [-46, 102] | [-34, 59] | [-30, 93] |
| After tax per month (R$) | -4 | +19 | +7 | +25 |
| Sharpe | -0.03 | 0.58 | 0.30 | 0.72 |
| Maximum drawdown (R$) | 1,004 | 666 | 997 | 503 |

| Net by year, R$ | 2022 | 2023 | 2024 | 2025 | 2026 (to 16 Dec) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Your rule | -547 | +534 | -44 | +982 | -290 |
| Grid winner | +610 | -248 | +62 | +356 | +370 |
| Buy every day at 10:00 | +1,442 | -328 | -1,363 | -398 | -1,766 |

**Does the candle pattern add anything?** As a benchmark, buy every session at 10:00 (or at 10:30, the winner's window) with the same 400-point exits.

| Comparison, R$ per month [95% interval] | Development | Holdout |
| --- | ---: | ---: |
| Benchmark: buy every day at 10:00 | -7 [-126, 107] | -93 [-228, 59] |
| Your rule minus buying every day at 10:00 | +5 [-118, 122] | +123 [-19, 268] |
| Grid winner minus buying every day at 10:30 | +99 [-22, 224] | +56 [-105, 208] |
| Grid winner minus your rule | +13 [-49, 74] | +1 [-85, 92] |

Both rules beat buying every day in the holdout, but every interval includes zero.

## Grid search

- **Searched, with the stop and target fixed at 400 points:**
  - 2, 3 or 4 candles;
  - fast average 5, 9, 13 or 21;
  - trend pair 20/100, 50/200 or 100/400;
  - one-hour windows starting at 09:30, 10:00, 10:30 or 11:00;
  - close or whole candle above the fast average.
- **Combinations:** 288. 208 made money on development, and 155 had at least 100 trades.
- **Selection rule:** the same as in the earlier studies. Highest median Sharpe over the combination and its neighbours one step away on each axis, with at least 100 trades. Saved in `selection.json` and committed before the holdout was read.
- **Winner:** 3 candles, fast average 13, trend 20/100, entries from 10:30 to 11:30, whole candle above the fast average. Its own development Sharpe is 0.30; its neighbours' median is 0.63.
- **Deflated Sharpe:** 0.07, so its development result is well within what the best of 288 tries would show by luck. The 288 combinations behave like about 12 independent ones.
- **Pattern:** the whole-candle version and the 10:30 window dominate the top 10.

## Walk-forward

Before each half-year, the selection rule was applied again to the earlier data only; the minimum of 100 trades was scaled to the training length.

| Half-year | Chosen | Chosen, net R$ | Your rule, net R$ | Buy at 10:00, net R$ |
| --- | --- | ---: | ---: | ---: |
| 2023H1 | 2 candles, 13, 20/100, 11:00, whole | +135 | +384 | -526 |
| 2023H2 | 2 candles, 21, 20/100, 11:00, whole | -466 | +151 | +198 |
| 2024H1 | 3 candles, 21, 50/200, 10:30, whole | +387 | +384 | -1,018 |
| 2024H2 | 2 candles, 21, 100/400, 10:30, whole | -22 | -428 | -346 |
| 2025H1 | 3 candles, 13, 20/100, 10:30, whole | +54 | +54 | -448 |
| 2025H2 | 3 candles, 21, 20/100, 10:30, whole | +646 | +928 | +50 |
| 2026H1 | 2 candles, 21, 100/400, 10:30, whole | +56 | +216 | -1,490 |
| 2026H2 | 2 candles, 21, 100/400, 10:30, whole | -185 | -507 | -277 |
| **Total** | | **+604** | **+1,182** | **-3,855** |

Re-tuning was positive in 5 of 8 half-years and made about half as much as keeping your rule unchanged. The chosen settings change often, which is another sign the grid mostly fits noise.

## Stop and target size (development only)

Same entries, stop and target moved together. This is for information only; nothing was selected on it.

| Points | Your rule, net R$ | Your rule, Sharpe | Grid winner, net R$ | Grid winner, Sharpe |
| ---: | ---: | ---: | ---: | ---: |
| 200 | -32 | -0.04 | -960 | -1.31 |
| 300 | +392 | 0.30 | -318 | -0.29 |
| 400 | -57 | -0.03 | +425 | 0.30 |
| 500 | +334 | 0.16 | +554 | 0.32 |
| 600 | +727 | 0.30 | +595 | 0.30 |
| 800 | -148 | -0.05 | +1,931 | 0.79 |

For your rule, the result jumps up and down from one size to the next, with no clear best size. For the winner, wider exits look better on development; that was not tested on the holdout.

## Limits

- **One leak to disclose:** while timing the code, before the winner was saved, one test run printed your rule's net result over 2022 to 2026 (+R$ 634), which includes the holdout. The selection rule is mechanical and was fixed in advance, so this did not affect the choice, but that one figure was seen early.
- **Small sample:** 80 to 114 trades in the holdout, 3 to 5 a month. At the holdout's average and volatility, telling the edge from zero (95% confidence, 80% power) would take about 190 months for the winner and 280 for your rule: 16 to 23 years.
- **Buys only:** a mirror sell rule exists (`both_sides`) but was not tested.
- **Only new sessions** after 2026-12-16 can confirm anything.

Reproduce with `notebooks/08_candle_momentum.ipynb`. It needs the local MT5 cache, which is not in the repository.
