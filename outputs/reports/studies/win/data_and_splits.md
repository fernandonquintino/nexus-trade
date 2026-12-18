# Data and splits: how representative are the periods?

Market descriptors per year from the 5m WIN$N bars (continuous series, contract rolls marked; the opening gap is not defined on roll sessions). Development = 2022-2024, seen holdout = 2025-01-01 to 2026-12-16.

| Year | Sessions | Median day range | Trend days (>0.5) | Up days | Median abs gap (avg ranges) | 17:55 sessions | Mean index level | Volume (vs 2022) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2022 | 250 | 1.83% | 50% | 52% | 0.22 | 66% | 110,616 | 1.00 |
| 2023 | 248 | 1.51% | 51% | 54% | 0.16 | 66% | 115,300 | 0.92 |
| 2024 | 251 | 1.15% | 53% | 50% | 0.16 | 0% | 129,284 | 0.94 |
| 2025 | 250 | 1.28% | 44% | 54% | 0.14 | 0% | 139,502 | 0.85 |
| 2026 | 239 | 1.69% | 46% | 45% | 0.18 | 0% | 181,033 | 1.09 |

Development vs holdout distributions (two-sample Kolmogorov-Smirnov; sessions are not independent, so p-values are indicative only):

| Descriptor | Development median | Holdout median | KS statistic | p-value |
| --- | ---: | ---: | ---: | ---: |
| day range % of price | 0.0147 | 0.0147 | 0.027 | 0.98 |
| trend-day measure | 0.5233 | 0.4525 | 0.080 | 0.0438 |
| opening gap / average range | -0.0014 | 0.0106 | 0.059 | 0.264 |
| previous-day range expansion | 0.9435 | 0.9156 | 0.043 | 0.634 |
| 20-session average range % | 0.0155 | 0.0155 | 0.198 | 1.55e-10 |
| direction | 1.0000 | -1.0000 | 0.026 | 0.981 |

Signal frequency, trades per month per year (5m baselines, hypothetical):

| Year | SMA | EMA | Donchian | Bollinger | RSI | ORB | Gap |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2022 | 111.7 | 94.1 | 58.0 | 80.5 | 32.2 | 20.9 | 13.4 |
| 2023 | 108.3 | 93.4 | 57.9 | 81.0 | 33.6 | 20.8 | 10.5 |
| 2024 | 119.7 | 99.9 | 56.3 | 79.1 | 30.9 | 20.8 | 8.8 |
| 2025 | 110.2 | 93.8 | 57.2 | 79.8 | 32.1 | 20.7 | 8.6 |
| 2026 | 110.4 | 91.6 | 56.4 | 77.5 | 35.7 | 20.6 | 14.5 |

Structural differences that matter for interpretation:

- **Session length**: sessions closing at 17:55 (US daylight saving) are 44% of development (see the table: none from 2024 on in this data, per the session-hours rule) and absent from the holdout, so the entry cutoff and flattening (relative to the close) differ by 30 minutes.
- **Index level**: yearly means from 110,616 to 129,284 points in development vs 139,502 to 181,033 in the holdout: fixed-point stops, targets and slippage are relatively smaller later; the volatility-scaled exits address this.
- **Costs**: the 2.5-point slippage was measured on 2026 quotes and applied to every year.

The walk-forward folds (2023H1-2024H2, then 2025H1-2026H2) give eight half-year test periods instead of one split; they are the primary evidence.

![day range by year](figures/data_day_range.png)
