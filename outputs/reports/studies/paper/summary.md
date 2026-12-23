# Paper trading: three frozen strategies on new sessions

**No sessions recorded yet.** The first one that counts is the first after 2026-12-23.

One WIN contract each, after costs (R$ 1.50 per trade), before tax. Simulated, no real orders. For comparison, R$ 10,000 in CDI earned about R$ 127 a month in 2025-2026 ([comparison](../comparison/summary.md)).

| Strategy | Status | Trades | Win rate | Result, R$ | Expected range by now | Per month [95% interval] | Drawdown and limit |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| SMA 50/200 | Collecting, 0 of 252 sessions | 0 | - | +0 | - | - | 0 of 2,950 |
| Dollar gap | Collecting, 0 of 252 sessions | 0 | - | +0 | - | - | 0 of 2,310 |
| Candles 10:30-11:00 | Collecting, 0 of 252 sessions | 0 | - | +0 | - | - | 0 of 1,340 |
| All together |  | 0 | - | +0 | - | - | 0 |

![Progress](figures/progress.png)

## The rules, fixed on 2026-12-23

- **SMA 50/200:** 5-minute candles. Buy when the 50 average crosses above the 200, sell when it crosses below. No stop or target: hold until the opposite cross or 25 minutes before the close.
- **Dollar gap:** Once a day at 09:59. Buy when WIN is more than one typical error below the move implied by the dollar, sell when it is above. Stop and target are both 1% of the index.
- **Candles 10:30-11:00:** 5-minute candles, one entry a day between 10:30 and 11:00. Buy after 3 positive candles with the latest above the 9 average and the 50 average above the 200. Sell on the mirror image. Stop and target are both 400 points.

All positions close 25 minutes before the end of the session.

## When a strategy stops, and what a result means

- **Stop:** a strategy is dropped when it falls from its best point by its limit below. A strategy that repeats its past has a 10% chance of being dropped by mistake before the review. Later sessions are still recorded but no longer counted.
- **Review:** every strategy is judged after 252 sessions, about a year. Before that, a good or bad run is not a verdict.
- **No changes:** changing a rule, a setting or a limit means starting a new test from zero.

| Strategy | 2022 | 2023 | 2024 | 2025 | 2026 | Per month | Worst drawdown | Stop limit | Chance the limit catches a strategy with no edge | Months to prove it |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| SMA 50/200 | +2,530 | +1,940 | -850 | -90 | +2,089 | +95 | 3,028 | 2,950 | 21% | 277 |
| Dollar gap | +2,526 | +3,396 | +3,316 | +402 | +894 | +179 | 5,256 | 2,310 | 36% | 74 |
| Candles 10:30-11:00 | +701 | -1,035 | -210 | +1,738 | +454 | +28 | 1,970 | 1,340 | 18% | 553 |

Backtest in R$, 2022-01-01 to 2026-12-16. Settings were chosen with these years in view, so the past flatters the strategies.

**Surviving the year is not proof.** Most strategies with no edge would survive it too, and at their past pace even the best one needs years to be told apart from luck. What the year can do is catch a strategy that has clearly stopped working.

## How to update

Open and log in to MetaTrader 5, then run `python -m nexus_trade.paper`. Once a week is enough: missed days are filled in. A session is available from the next day.

## Limits

- **Fills are simulated** at the next candle's open plus 2.5 points. Real orders may do worse, above all around a halt.
- **Each strategy is tracked as if it had its own account.** In a single account, opposite WIN positions cancel out.
- Not investment advice.
