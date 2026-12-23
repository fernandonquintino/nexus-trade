# Wider search, best strategies compared, and similar strategies

**Result:** the wider oil grid found a better-looking rule that then lost money in the holdout. Replacing oil with the dollar gives the only divergence rule that was positive in every year from 2022 to 2026, but its holdout is far weaker than its development result and does not beat SMA 50/200. Neither is proven.

One WIN contract, after R$ 1.50 of costs per trade, before tax unless stated. Development: 2022-2024. Holdout: 2025-01-01 to 2026-11-13.

![Best strategies compared](figures/comparison.png)

## The best strategies side by side

| | SMA 50/200 (earlier best) | Dollar gap (new best) | Oil, new grid winner | Oil, previous grid winner |
| --- | ---: | ---: | ---: | ---: |
| **Development, total R$** | +3,620 | +9,238 | +1,888 | +939 |
| Per month [95% interval] | 102 [-71, 261] | 259 [115, 398] | 53 [8, 95] | 26 [-43, 102] |
| Sharpe | 0.69 | 2.09 | 1.42 | 0.42 |
| **Holdout, total R$** | +2,124 | +1,420 | -891 | +1,317 |
| Per month [95% interval] | 95 [-162, 385] | 64 [-207, 335] | -40 [-134, 54] | 59 [-90, 214] |
| After tax per month | 65 | 39 | -40 | 47 |
| Sharpe | 0.50 | 0.33 | -0.63 | 0.53 |
| Maximum drawdown R$ | 2,647 | 5,256 | 2,245 | 1,477 |
| Trades (development / holdout) | 448 / 281 | 201 / 139 | 269 / 204 | 132 / 115 |

| Net by year, R$ | 2022 | 2023 | 2024 | 2025 | 2026 (to 13 Nov) |
| --- | ---: | ---: | ---: | ---: | ---: |
| SMA 50/200 | +2,530 | +1,940 | -850 | -90 | +2,214 |
| Dollar gap | +2,526 | +3,396 | +3,316 | +402 | +1,017 |
| Oil, new grid winner | +1,292 | +343 | +253 | -1,124 | +233 |

In the holdout, dollar gap minus SMA 50/200 is -32 per month [-493, 392]: no measurable difference. Their daily results are negatively correlated (-0.21). One contract of each made +3,543 in the holdout, 159 per month [-170, 517], with a drawdown of 3,712.

## Wider oil grid

- **Searched:** 3 ways to measure the delta, 6 decision times (09:30 to 14:00), thresholds 1.0 to 4.0, stops 0.15% to 1.5%, gain:loss 0.5 to 3.0. Of 4,536 combinations, 2,448 had at least 100 development trades; 16% of those made money.
- **Winner:** decide at 09:30, Brent 24h change against WIN's change since the previous close, threshold 1.5, loss 0.30%, gain 0.15% of the index. It won 74% of development trades and 64% in the holdout; it needs about 67% before costs.
- **Later is worse:** the typical result falls steadily from 09:30 to 14:00.

## The same idea with other markets

Each test estimates how far WIN should have moved, given the other market and the last 60 sessions, and trades WIN towards that value. The decision is at a fixed time, with the same stops and targets as above, and the winner of each group was frozen in `selection_wide.json` before its holdout run.

| Reference | Development R$ | Holdout R$ | Walk-forward 2023-2026, R$ | Half-years positive |
| --- | ---: | ---: | ---: | ---: |
| **Dollar (WDO)** | +9,238 | +1,420 | +2,942 | 6 of 8 |
| S&P 500 + dollar + Brent | +4,818 | -57 | +868 | 5 of 8 |
| S&P 500 + dollar | +3,208 | -2,135 | -1,434 | 3 of 8 |
| S&P 500 (B3 micro future) | +2,500 | -1,532 | -733 | 3 of 8 |
| Brent, sensitivity-adjusted | +2,232 | -736 | -469 | 2 of 8 |
| Petrobras, Vale, Itau, Bradesco | +617 | -381 | -944 | 2 of 8 |
| Oil divergence (first idea) | +1,888 | -891 | -856 | 3 of 8 |

Walk-forward: settings are chosen again before every half-year from earlier data only.

## The dollar rule

At 09:59:00, the dollar's move since the previous close gives an expected WIN move. If WIN is more than one typical error below it, buy; above it, sell. Loss and gain are both 1% of the index (1,680 points, R$ 336 at 168,000); otherwise close at the end of the day.

For:
- Every development result is positive for decisions between 09:45 and 10:15, and 10 of those 12 times are also positive in the holdout.
- Other regression windows (40, 90, 120 sessions) are positive in both periods. The opposite side loses in both.

Against:
- The monthly result fell by three quarters in the holdout, and the 95% interval includes zero.
- Without its five best days the holdout is -518. From November 2025 to March 2026 it lost 5,256.
- Entering ten minutes late turns the holdout into -2,345.
- The dollar may add little: on the same days, simply trading against WIN's own overnight move made +8,844 and +3,070.
- It is the best of seven groups, picked after thousands of combinations (Deflated Sharpe 0.87 within its group).

## Pairs with two legs

| Pair | Finding |
| --- | --- |
| WIN against IND (same index, mini and full) | The gap is typically 5 points, one tick; crossing both spreads costs more. Only for very fast traders. |
| PETR4 against PETR3 | Development only: 16 of 32 combinations positive. Best with at least 60 trades: +R$ 9 per trade on R$ 10,000 a side. Costs take about two thirds of the gain. |
| ITUB4 against BBDC4 | Development only: 0 of 32 combinations positive. |

Stock costs assumed: B3's 0.023% per side plus half a cent of spread; no short-selling cost. The pairs' holdout was not opened.

## Limits

- The 2025-2026 period has now been used several times, so it is no longer a clean test. Only new sessions can confirm anything.
- Except for the two-leg pairs, these are directional trades on WIN, not hedged arbitrage.
- The wide search used a fast evaluator that matched 80 stored engine runs exactly. The two new winners were also run in the engine, with identical daily results.
