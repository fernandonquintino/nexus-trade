# Oil divergence on WIN: backtest, grid search and holdout

**Result: no demonstrable edge.** The original rule loses in both periods, even before costs. The grid winner is positive in both, but its intervals include zero, and most of its holdout gain goes away when days with a likely Brent contract change are removed.

Follow-up with a wider grid and other markets: [comparison](comparison.md).

Rule: at 09:59:00, delta = Brent 24h change − WIN change since the 09:00 open. Above +threshold buys, below −threshold sells, filled at the open of the 09:59 bar. One contract, 1-minute bars, at most one trade a day, R$ 1.50 of fees and slippage per trade, before tax unless stated.

![Development and holdout](figures/oil_dev_holdout.png)

| | Your rule, development | Your rule, holdout | Grid winner, development | Grid winner, holdout |
| --- | ---: | ---: | ---: | ---: |
| Threshold / stop (% of index) / gain:loss | 1.5 / 0.15 / 1.5 | same | 2.5 / 0.50 / 1.0 | same |
| Trades | 282 | 205 | 132 | 115 |
| Win rate | 37% | 37% | 55% | 53% |
| Net per trade (R$) | -4.04 | -3.70 | +7.11 | +11.45 |
| Net total (R$) | -1,140 | -759 | +939 | +1,317 |
| Net per month (R$) | -32 | -34 | +26 | +59 |
| 95% interval per month | [-71, 9] | [-112, 46] | [-43, 102] | [-90, 214] |
| After tax per month (R$) | -32 | -35 | +18 | +47 |
| Sharpe | -0.91 | -0.63 | 0.42 | 0.53 |
| Maximum drawdown (R$) | 1,323 | 1,088 | 931 | 1,477 |
| Net total without likely contract-change days (R$) | -907 | -900 | +1,617 | +276 |

## Decision time

The first version decided on the 10:00:00 price (the close of the 09:59 bar), ten seconds after the intended 09:59:50. This version uses 09:59:00. The same settings win; net totals:

| Decision | Your rule, development | Your rule, holdout | Grid winner, development | Grid winner, holdout |
| --- | ---: | ---: | ---: | ---: |
| 09:59:00 (this page) | -1,140 | -759 | +939 | +1,317 |
| 10:00:00 (first version, `selection_1000.json`) | -886 | -732 | +845 | +587 |

Moving the decision by one minute more than doubles the winner's holdout result, which shows how much of it is noise.

## How it was done

- **Development:** 2022-01-01 to 2024-12-31. **Holdout:** 2025-01-01 to 2026-11-13 (end of the Brent data). The winner was saved in `selection.json` before its holdout run. The holdout had already been seen once with the 10:00:00 version, so it is no longer a fully clean test.
- **Grid:** threshold 1.0/1.5/2.0/2.5, stop 0.10/0.15/0.20/0.30/0.50% of the index, gain:loss 1.0/1.5/2.0/3.0: 80 combinations, at least 100 trades. The winner has the best median Sharpe over itself and its grid neighbours.
- **Brent:** HistData.com BCO/USD, 1 minute, without contract-change dates. 52 sessions of 2023 have no price near the decision time and were not traded.
- **Contract-change check:** drops days on which Brent and WTI 24h changes differ by more than 1 point. WTI has no price at that time on 325 development and 371 holdout sessions, so some contract changes remain.

## Reading the result

- **68 of the 80 combinations lost money** in development. Deflated Sharpe 0.51 and probability of backtest overfitting 0.66: no better than a coin flip.
- **The winner is at the edge of the grid** (highest threshold, widest stop, lowest gain:loss).
- **It is unstable:** +1,181 in 2022, -154 in 2023, -89 in 2024, -287 in 2025, +1,603 in 2026.
