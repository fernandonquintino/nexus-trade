# Candle momentum on WIN: backtest, grid search and holdout

**Result: no demonstrable edge.**
- **Your rule, with buys and sells:** lost R$ 1,755 in 2022-2024 and made R$ 1,392 in 2025-2026. The 95% interval of its holdout monthly result includes zero.
- **The grid winner (exponential averages):** led in 2022-2024 and then lost money in the holdout. The grid fitted noise.
- **Average type:** none was consistently better than the others.

One WIN contract, after R$ 1.50 of costs per trade, before tax unless stated. Development: 2022-01-01 to 2024-12-31. Holdout: 2025-01-01 to 2026-12-16 (the last cached session).

![Development and holdout](figures/dev_holdout.png)

## The rule

On 5-minute candles, at a candle's close, all three conditions must hold:

| | Buy | Sell |
| --- | --- | --- |
| 1. Last 3 candles of the session | positive (close above open) | negative (close below open) |
| 2. The most recent candle closes | above the 9-candle average | below the 9-candle average |
| 3. Trend | 50-candle average above the 200-candle one | 50-candle average below the 200-candle one |

The order fills at the next candle's open, between 10:00 and 11:00 inclusive, so the last signal candle is 10:55-11:00. Stop and target are both 400 points (R$ 80 per contract, 0.24% of the index at 168,000). Otherwise the trade closes at the end of the session. At most one entry per session.

Choices the rule left open, each tested as a setting:
- **What must be beyond the 9 average:** the close (main version) or the whole candle.
- **Averages:** they run across sessions and restart when the futures contract changes; SMA 200 on 5-minute candles covers about two sessions.
- **Both levels touched in the same candle:** the stop is assumed. This happened in 2 of your rule's 759 trades.

An earlier reading of the rule required all 3 candles to close beyond the 9 average. It stays in the tables as a comparison.

With a 1:1 stop and target, the rule breaks even after costs at a 50.9% win rate.

## Results

| | Your rule | All 3 candles beyond the 9 average | Your rule, buys only | Grid winner |
| --- | ---: | ---: | ---: | ---: |
| Trades (development / holdout) | 460 / 299 | 343 / 235 | 228 / 148 | 148 / 114 |
| Win rate | 48% / 54% | 50% / 54% | 50% / 55% | 55% / 50% |
| **Development, net R$** | **-1,755** | **-738** | **-543** | **+1,221** |
| Per month [95% interval] | -49 [-141, 43] | -21 [-105, 63] | -15 [-80, 49] | +34 [-21, 90] |
| Sharpe | -0.59 | -0.29 | -0.26 | 0.73 |
| Maximum drawdown R$ | 3,309 | 2,003 | 1,349 | 585 |
| **Holdout, net R$** | **+1,392** | **+1,134** | **+1,140** | **-114** |
| Per month [95% interval] | +60 [-55, 171] | +49 [-55, 150] | +49 [-37, 132] | -5 [-78, 65] |
| After tax per month | +45 | +36 | +34 | -11 |
| Sharpe | 0.72 | 0.66 | 0.84 | -0.10 |
| Maximum drawdown R$ | 645 | 774 | 702 | 1,028 |

The grid winner uses exponential averages, 3 candles, fast average 9, trend 100/400, entries from 10:00 to 11:00, and all 3 candles entirely beyond the fast average (the whole candle, not only the close).

Checking only the most recent candle gives more trades than checking all 3, and a wider swing between periods. The difference between the two readings is -29 per month [-89, 30] in development and +11 [-62, 80] in the holdout. Neither is reliably better.

**Buys and sells separately:**

| Net R$ (trades, win rate) | Development, buys | Development, sells | Holdout, buys | Holdout, sells |
| --- | ---: | ---: | ---: | ---: |
| Your rule | -460 (225, 50%) | -1,296 (235, 47%) | +1,061 (147, 55%) | +331 (152, 52%) |
| Grid winner | +1,701 (71, 65%) | -480 (77, 47%) | -144 (63, 49%) | +30 (51, 51%) |

Your rule's buys and sells sum to slightly different numbers than the buy-only column. Both sides compete for the single entry per session, so a sell can take a session in which the buy-only version would have bought later.

Adding sells changed little: the difference from buying only is -34 per month [-104, 34] in development and +11 [-73, 93] in the holdout. The grid winner's development result came entirely from its buys, and those did not hold up.

| Net by year, R$ | 2022 | 2023 | 2024 | 2025 | 2026 (to 16 Dec) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Your rule | -886 | -1,014 | +145 | +900 | +492 |
| All 3 candles beyond the 9 average | -48 | -702 | +13 | +924 | +210 |
| Your rule, buys only | -648 | -56 | +162 | +1,528 | -388 |
| Grid winner | +588 | +121 | +512 | +584 | -698 |
| Trend direction every day at 10:00 | +1,614 | -1,442 | -1,147 | -945 | -1,353 |

**Do the candles add anything to the trend?** As a benchmark, every session at 10:00 enter in the direction of the trend averages (buy if the 50 is above the 200, sell if below), with the same exits. It lost in both periods: -975 and -2,298 with SMA 50/200, and -816 and -1,875 with EMA 100/400.

| Comparison, R$ per month [95% interval] | Development | Holdout |
| --- | ---: | ---: |
| Your rule minus trend every day (SMA 50/200) | -22 [-141, 106] | +158 [10, 308] |
| Grid winner minus trend every day (EMA 100/400) | +57 [-56, 173] | +76 [-69, 221] |
| Grid winner minus your rule | +83 [-9, 173] | -65 [-175, 56] |

Your rule beat the daily trend trade in the holdout by an interval that just excludes zero, but not in development. Several versions have now been tested on the same holdout, so that one comparison is weak evidence.

## Average types

The grid ran each setting with simple (SMA), exponential (EMA) and linearly weighted (WMA) averages; the type applies to all three averages.

| Development, 432 combinations each | SMA | EMA | WMA |
| --- | ---: | ---: | ---: |
| Combinations that made money | 50% | 70% | 48% |
| Median net R$ | -2 | +353 | -46 |

| Net R$ (Sharpe), not selected on | Development | Holdout |
| --- | ---: | ---: |
| Your rule, SMA | -1,755 (-0.59) | +1,392 (0.72) |
| Your rule, EMA | -1,464 (-0.50) | -459 (-0.24) |
| Your rule, WMA | -1,604 (-0.54) | +100 (0.05) |
| Grid winner's settings, SMA | +1,166 (0.64) | +200 (0.16) |
| Grid winner's settings, EMA (the winner) | +1,221 (0.73) | -114 (-0.10) |
| Grid winner's settings, WMA | +1,241 (0.80) | +874 (0.81) |

EMA led across the grid in development but not in the holdout, and the best type changes from one setting to the next. No average type is reliably better.

## Grid search

- **Searched, with the stop and target fixed at 400 points:**
  - SMA, EMA or WMA;
  - 2, 3 or 4 candles;
  - fast average 5, 9, 13 or 21;
  - trend pair 20/100, 50/200 or 100/400;
  - one-hour windows starting at 09:30, 10:00 or 10:30;
  - only the most recent candle or all candles beyond the fast average, by close or whole candle.
- **Combinations:** 1,296. 724 made money in development, and 1,221 had at least 100 trades.
- **Selection rule:** the same as in the earlier studies. Highest median Sharpe over the combination and its neighbours one step away on each numeric setting, with at least 100 trades. Saved in `selection_both.json` and committed (`fea8d2b`) before its holdout was read. Your clarification of the rule does not change the grid or its winner.
- **Development patterns:** "all candles, whole candle beyond the average" had the best median result (+469). "Most recent candle only, by close", your rule's form, had the worst (-141).
- **Deflated Sharpe:** 0.17. The 1,296 combinations behave like about 10 independent ones.

## Walk-forward

Before each half-year, the selection rule was applied again to the earlier data only; the minimum of 100 trades was scaled to the training length.

| Half-year | Chosen | Chosen, net R$ | Your rule, net R$ | Trend every day, net R$ |
| --- | --- | ---: | ---: | ---: |
| 2023H1 | WMA, 2 candles, 5, 100/400, 10:30, last, whole | -1,088 | +83 | -842 |
| 2023H2 | SMA, 2 candles, 5, 20/100, 09:30, last, close | -911 | -1,098 | -601 |
| 2024H1 | SMA, 4 candles, 13, 20/100, 10:30, all, whole | +248 | +84 | +132 |
| 2024H2 | SMA, 4 candles, 21, 20/100, 10:30, all, whole | +131 | +62 | -1,278 |
| 2025H1 | EMA, 3 candles, 9, 100/400, 10:00, all, whole | +54 | +498 | -678 |
| 2025H2 | SMA, 4 candles, 21, 20/100, 10:30, all, whole | +238 | +401 | -266 |
| 2026H1 | SMA, 4 candles, 21, 100/400, 10:30, all, whole | -346 | +646 | -1,000 |
| 2026H2 | SMA, 4 candles, 21, 50/200, 10:30, all, whole | -26 | -154 | -352 |
| **Total** | | **-1,700** | **+522** | **-4,888** |

Re-tuning lost money: 4 of 8 half-years positive, -1,700 in total. Keeping your rule unchanged did better: 6 of 8 half-years positive, +522 in total, though 2025-2026 is in that total.

## First version (buys only)

The first version only bought, required all 3 candles above the 9 average, and entries had to fill by 10:55 (the last signal candle was 10:50-10:55). It was searched over 288 combinations, with the winner in `selection.json`:

| | Development | Holdout |
| --- | ---: | ---: |
| Your rule as then read | -57 | +691 |
| Its grid winner (SMA, 3 candles, 13, 20/100, 10:30-11:30, whole candle) | +425 | +725 |

Its page and notebook are at commit `0383a25`.

## Limits

- **The holdout is no longer clean.**
  - The selling side, the average types and the 11:00 entry were added after the buy-only version's 2025-2026 results had been seen.
  - The most-recent-candle reading became the main rule after both readings' holdout results had been shown. The choice followed your clarification, not the numbers.
  - During the first version, a timing run also printed your rule's 2022-2026 total before its winner was saved.
- **Small sample:** about 13 trades a month. At the holdout's average and volatility, telling your rule's edge from zero (95% confidence, 80% power) would take about 166 months, about 14 years.
- **Only new sessions** after 2026-12-16 can confirm anything.

Reproduce with `notebooks/08_candle_momentum.ipynb`. It needs the local MT5 cache, which is not in the repository.
