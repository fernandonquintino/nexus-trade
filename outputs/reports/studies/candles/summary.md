# Candle momentum on WIN: backtest, grid search and holdout

**Result: no demonstrable edge.**
- **Your rule, with buys and sells:** lost R$ 738 in 2022-2024 and made R$ 1,134 in 2025-2026. The 95% interval of its holdout monthly result includes zero.
- **The grid winner (exponential averages):** led in 2022-2024 and then lost money in the holdout. The grid fitted noise.
- **Average type:** none was consistently better than the others.

One WIN contract, after R$ 1.50 of costs per trade, before tax unless stated. Development: 2022-01-01 to 2024-12-31. Holdout: 2025-01-01 to 2026-12-16 (the last cached session).

![Development and holdout](figures/dev_holdout.png)

## The rule

On 5-minute candles, at a candle's close:

| | Buy | Sell |
| --- | --- | --- |
| Last 3 candles of the session | positive (close above open) | negative (close below open) |
| Each of them closes | above its own 9-candle average | below its own 9-candle average |
| Trend | 50-candle average above the 200-candle one | 50-candle average below the 200-candle one |

The order fills at the next candle's open, between 10:00 and 11:00 inclusive, so the last signal candle is 10:55-11:00. Stop and target are both 400 points (R$ 80 per contract, 0.24% of the index at 168,000). Otherwise the trade closes at the end of the session. At most one entry per session.

Choices the rule left open, each tested as a setting:
- **Which candles must be beyond the 9 average:** all 3 (the main version) or only the last one.
- **What must be beyond it:** the close (main version) or the whole candle.
- **Averages:** they run across sessions and restart when the futures contract changes; SMA 200 on 5-minute candles covers about two sessions.
- **Both levels touched in the same candle:** the stop is assumed. This happened in 2 of your rule's 578 trades.

With a 1:1 stop and target, the rule breaks even after costs at a 50.9% win rate.

## Results

| | Your rule | Your rule, last candle only | Your rule, buys only | Grid winner |
| --- | ---: | ---: | ---: | ---: |
| Trades (development / holdout) | 343 / 235 | 460 / 299 | 163 / 120 | 148 / 114 |
| Win rate | 50% / 54% | 48% / 54% | 50% / 54% | 55% / 50% |
| **Development, net R$** | **-738** | **-1,755** | **-228** | **+1,221** |
| Per month [95% interval] | -21 [-105, 63] | -49 [-141, 43] | -6 [-63, 52] | +34 [-21, 90] |
| Sharpe | -0.29 | -0.59 | -0.13 | 0.73 |
| Maximum drawdown R$ | 2,003 | 3,309 | 841 | 585 |
| **Holdout, net R$** | **+1,134** | **+1,392** | **+685** | **-114** |
| Per month [95% interval] | +49 [-55, 150] | +60 [-55, 171] | +29 [-47, 103] | -5 [-78, 65] |
| After tax per month | +36 | +45 | +18 | -11 |
| Sharpe | 0.66 | 0.72 | 0.56 | -0.10 |
| Maximum drawdown R$ | 774 | 645 | 748 | 1,028 |

The grid winner uses exponential averages, 3 candles, fast average 9, trend 100/400, entries from 10:00 to 11:00, and the whole candle beyond the fast average.

**Buys and sells separately:**

| Net R$ (trades, win rate) | Development, buys | Development, sells | Holdout, buys | Holdout, sells |
| --- | ---: | ---: | ---: | ---: |
| Your rule | -226 (161, 50%) | -512 (182, 49%) | +685 (120, 54%) | +449 (115, 53%) |
| Grid winner | +1,701 (71, 65%) | -480 (77, 47%) | -144 (63, 49%) | +30 (51, 51%) |

Adding sells to your rule changed little. The difference from buying only is -14 per month [-74, 48] in development and +19 [-50, 89] in the holdout. The grid winner's development result came entirely from its buys, and those did not hold up.

| Net by year, R$ | 2022 | 2023 | 2024 | 2025 | 2026 (to 16 Dec) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Your rule | -48 | -702 | +13 | +924 | +210 |
| Your rule, buys only | -308 | +127 | -46 | +978 | -292 |
| Grid winner | +588 | +121 | +512 | +584 | -698 |
| Trend direction every day at 10:00 | +1,614 | -1,442 | -1,147 | -945 | -1,353 |

**Do the candles add anything to the trend?** As a benchmark, every session at 10:00 enter in the direction of the trend averages (buy if the 50 is above the 200, sell if below), with the same exits. It lost in both periods: -975 and -2,298 with SMA 50/200, and -816 and -1,875 with EMA 100/400.

| Comparison, R$ per month [95% interval] | Development | Holdout |
| --- | ---: | ---: |
| Your rule minus trend every day (SMA 50/200) | +7 [-119, 129] | +147 [2, 300] |
| Grid winner minus trend every day (EMA 100/400) | +57 [-56, 173] | +76 [-69, 221] |
| Grid winner minus your rule | +55 [-27, 133] | -54 [-154, 47] |

Your rule beat the daily trend trade in the holdout by an interval that just excludes zero, but not in development. Several versions have now been tested on the same holdout, so that one comparison is weak evidence.

## Average types

The grid ran each setting with simple (SMA), exponential (EMA) and linearly weighted (WMA) averages; the type applies to all three averages.

| Development, 432 combinations each | SMA | EMA | WMA |
| --- | ---: | ---: | ---: |
| Combinations that made money | 50% | 70% | 48% |
| Median net R$ | -2 | +353 | -46 |

| Net R$ (Sharpe), not selected on | Development | Holdout |
| --- | ---: | ---: |
| Your rule, SMA | -738 (-0.29) | +1,134 (0.66) |
| Your rule, EMA | +127 (0.05) | -77 (-0.04) |
| Your rule, WMA | -1,010 (-0.38) | +804 (0.46) |
| Grid winner's settings, SMA | +1,166 (0.64) | +200 (0.16) |
| Grid winner's settings, EMA (the winner) | +1,221 (0.73) | -114 (-0.10) |
| Grid winner's settings, WMA | +1,241 (0.80) | +874 (0.81) |

EMA led in development but not in the holdout, and the best type changes from one setting to the next. No average type is reliably better.

## Grid search

- **Searched, with the stop and target fixed at 400 points:**
  - SMA, EMA or WMA;
  - 2, 3 or 4 candles;
  - fast average 5, 9, 13 or 21;
  - trend pair 20/100, 50/200 or 100/400;
  - one-hour windows starting at 09:30, 10:00 or 10:30;
  - all candles or only the last beyond the fast average, by close or whole candle.
- **Combinations:** 1,296. 724 made money in development, and 1,221 had at least 100 trades.
- **Selection rule:** the same as in the earlier studies. Highest median Sharpe over the combination and its neighbours one step away on each numeric setting, with at least 100 trades. Saved in `selection_both.json` and committed (`fea8d2b`) before its holdout was read.
- **Development patterns:** "all candles, whole candle beyond the average" had the best median result (+469), and "last candle only, by close" the worst (-141).
- **Deflated Sharpe:** 0.17. The 1,296 combinations behave like about 10 independent ones.

## Walk-forward

Before each half-year, the selection rule was applied again to the earlier data only; the minimum of 100 trades was scaled to the training length.

| Half-year | Chosen | Chosen, net R$ | Your rule, net R$ | Trend every day, net R$ |
| --- | --- | ---: | ---: | ---: |
| 2023H1 | WMA, 2 candles, 5, 100/400, 10:30, last, whole | -1,088 | -179 | -842 |
| 2023H2 | SMA, 2 candles, 5, 20/100, 09:30, last, close | -911 | -523 | -601 |
| 2024H1 | SMA, 4 candles, 13, 20/100, 10:30, all, whole | +248 | +65 | +132 |
| 2024H2 | SMA, 4 candles, 21, 20/100, 10:30, all, whole | +131 | -52 | -1,278 |
| 2025H1 | EMA, 3 candles, 9, 100/400, 10:00, all, whole | +54 | +427 | -678 |
| 2025H2 | SMA, 4 candles, 21, 20/100, 10:30, all, whole | +238 | +496 | -266 |
| 2026H1 | SMA, 4 candles, 21, 100/400, 10:30, all, whole | -346 | +423 | -1,000 |
| 2026H2 | SMA, 4 candles, 21, 50/200, 10:30, all, whole | -26 | -213 | -352 |
| **Total** | | **-1,700** | **+444** | **-4,888** |

Re-tuning lost money: 4 of 8 half-years positive, -1,700 in total. Keeping your rule unchanged did better.

## First version (buys only)

The first version only bought, and entries had to fill by 10:55 (the last signal candle was 10:50-10:55). It was searched over 288 combinations, with the winner in `selection.json`:

| | Development | Holdout |
| --- | ---: | ---: |
| Your rule | -57 | +691 |
| Its grid winner (SMA, 3 candles, 13, 20/100, 10:30-11:30, whole candle) | +425 | +725 |

Its page and notebook are at commit `0383a25`. Allowing the 11:00 entry changed your buy-only rule to -228 and +685.

## Limits

- **The holdout is no longer clean.** The selling side, the average types and the 11:00 entry were added after the buy-only version's 2025-2026 results had been seen. During the first version, a timing run also printed your rule's 2022-2026 total before its winner was saved.
- **Small sample:** about 10 trades a month. At the holdout's average and volatility, telling your rule's edge from zero (95% confidence, 80% power) would take about 206 months, about 17 years.
- **Only new sessions** after 2026-12-16 can confirm anything.

Reproduce with `notebooks/08_candle_momentum.ipynb`. It needs the local MT5 cache, which is not in the repository.
