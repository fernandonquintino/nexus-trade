# Stop criteria and risk rules

Sensitivity tables are **development in-sample (2022-2024)** for every threshold (never only the best point); the procedure rows are **walk-forward out-of-sample (joined test folds 2023H1-2024H2)** (threshold chosen on each training window by training Sharpe; ties keep the simpler rule).

Semantics (exact post hoc, verified against the engine below): a session rule refuses an entry once that session's realized net (trades exited at or before the entry's fill) is at or below -L, or after N losing trades in a row; later entries of the session are refused too, open positions run to their normal exit. Suspension, weekly and monthly limits disable whole sessions, decided before the session from earlier results (paper P&L for suspension).

### Session loss limit L (R$ per contract)

Cells: per month (R$) / Sharpe / max drawdown (R$).

| Family | none | 50 | 100 | 200 | 400 | 800 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| SMA | -228 / -0.79 / 8,421 | -50 / -0.25 / 3,703 | -130 / -0.57 / 4,724 | -107 / -0.41 / 6,408 | -220 / -0.78 / 8,412 | -212 / -0.75 / 7,852 |
| EMA | -291 / -1.06 / 11,486 | -148 / -0.80 / 6,542 | -146 / -0.68 / 6,452 | -194 / -0.78 / 9,168 | -292 / -1.08 / 11,772 | -292 / -1.06 / 11,529 |
| Donchian | -127 / -0.42 / 7,896 | -20 / -0.08 / 4,836 | -72 / -0.29 / 5,726 | -24 / -0.09 / 5,572 | -112 / -0.38 / 7,470 | -126 / -0.42 / 7,975 |
| Bollinger | -30 / -0.13 / 4,351 | 17 / 0.08 / 3,110 | -32 / -0.14 / 4,229 | -4 / -0.02 / 4,112 | -28 / -0.12 / 4,368 | -30 / -0.13 / 4,351 |
| RSI | -17 / -0.11 / 2,379 | -10 / -0.06 / 2,524 | -19 / -0.12 / 2,292 | -21 / -0.13 / 2,488 | -17 / -0.11 / 2,379 | -17 / -0.11 / 2,379 |
| ORB | -67 / -1.67 / 2,815 | -67 / -1.67 / 2,815 | -67 / -1.67 / 2,815 | -67 / -1.67 / 2,815 | -67 / -1.67 / 2,815 | -67 / -1.67 / 2,815 |
| Gap | -23 / -0.79 / 1,388 | -23 / -0.79 / 1,388 | -23 / -0.79 / 1,388 | -23 / -0.79 / 1,388 | -23 / -0.79 / 1,388 | -23 / -0.79 / 1,388 |

![session limit sensitivity](figures/risk_session_limit.png)

### Stop after N consecutive losing trades in a session

Cells: per month (R$) / Sharpe / max drawdown (R$).

| Family | none | 2 | 3 | 5 |
| --- | ---: | ---: | ---: | ---: |
| SMA | -228 / -0.79 / 8,421 | -58 / -0.25 / 3,464 | -130 / -0.50 / 5,114 | -191 / -0.67 / 7,637 |
| EMA | -291 / -1.06 / 11,486 | -129 / -0.61 / 6,924 | -195 / -0.81 / 9,925 | -255 / -0.96 / 11,052 |
| Donchian | -127 / -0.42 / 7,896 | -16 / -0.06 / 5,019 | -71 / -0.24 / 6,195 | -128 / -0.42 / 7,923 |
| Bollinger | -30 / -0.13 / 4,351 | -38 / -0.16 / 4,236 | -31 / -0.13 / 4,316 | -30 / -0.13 / 4,351 |
| RSI | -17 / -0.11 / 2,379 | -16 / -0.10 / 2,379 | -17 / -0.11 / 2,379 | -17 / -0.11 / 2,379 |
| ORB | -67 / -1.67 / 2,815 | -67 / -1.67 / 2,815 | -67 / -1.67 / 2,815 | -67 / -1.67 / 2,815 |
| Gap | -23 / -0.79 / 1,388 | -23 / -0.79 / 1,388 | -23 / -0.79 / 1,388 | -23 / -0.79 / 1,388 |

### Strategy suspension: trailing window (sessions), suspend below 0, resume above 0

Cells: per month (R$) / Sharpe / max drawdown (R$).

| Family | none | 10 | 20 | 60 |
| --- | ---: | ---: | ---: | ---: |
| SMA | -228 / -0.79 / 8,421 | -93 / -0.46 / 4,650 | -45 / -0.23 / 2,870 | -144 / -0.73 / 5,224 |
| EMA | -291 / -1.06 / 11,486 | -214 / -1.22 / 8,492 | -179 / -1.05 / 7,246 | -47 / -0.31 / 4,262 |
| Donchian | -127 / -0.42 / 7,896 | -262 / -1.29 / 10,788 | -156 / -0.77 / 7,110 | -101 / -0.57 / 5,022 |
| Bollinger | -30 / -0.13 / 4,351 | -66 / -0.39 / 5,246 | -109 / -0.67 / 6,286 | -116 / -0.73 / 5,774 |
| RSI | -17 / -0.11 / 2,379 | -77 / -0.72 / 3,887 | -70 / -0.62 / 3,234 | -76 / -0.67 / 3,275 |
| ORB | -67 / -1.67 / 2,815 | -6 / -0.28 / 728 | -7 / -0.33 / 704 | -12 / -0.52 / 794 |
| Gap | -23 / -0.79 / 1,388 | -19 / -1.04 / 934 | -9 / -0.47 / 700 | 2 / 0.12 / 286 |

### Strategy suspension on paper drawdown D (R$) from the strategy's peak (resume when the trailing 20 sessions turn positive)

Cells: per month (R$) / Sharpe / max drawdown (R$).

| Family | none | 500 | 1000 | 2000 |
| --- | ---: | ---: | ---: | ---: |
| SMA | -228 / -0.79 / 8,421 | -63 / -0.41 / 3,026 | -109 / -0.65 / 4,683 | -135 / -0.74 / 5,262 |
| EMA | -291 / -1.06 / 11,486 | -133 / -1.00 / 5,014 | -145 / -0.99 / 5,508 | -121 / -0.75 / 5,362 |
| Donchian | -127 / -0.42 / 7,896 | -163 / -1.12 / 5,956 | -151 / -1.00 / 5,544 | -196 / -1.05 / 7,440 |
| Bollinger | -30 / -0.13 / 4,351 | -107 / -0.86 / 5,638 | -101 / -0.79 / 5,931 | -143 / -0.96 / 7,026 |
| RSI | -17 / -0.11 / 2,379 | -118 / -1.17 / 4,585 | -89 / -0.75 / 3,524 | -56 / -0.36 / 2,968 |
| ORB | -67 / -1.67 / 2,815 | 4 / 0.16 / 537 | -15 / -0.54 / 1,176 | -48 / -1.31 / 2,081 |
| Gap | -23 / -0.79 / 1,388 | -8 / -0.36 / 683 | -25 / -0.96 / 1,136 | -23 / -0.79 / 1,388 |

### Weekly loss limit (R$)

Cells: per month (R$) / Sharpe / max drawdown (R$).

| Family | none | 200 | 500 | 1000 |
| --- | ---: | ---: | ---: | ---: |
| SMA | -228 / -0.79 / 8,421 | -231 / -0.92 / 8,391 | -229 / -0.82 / 8,308 | -234 / -0.81 / 8,650 |
| EMA | -291 / -1.06 / 11,486 | -333 / -1.42 / 12,688 | -300 / -1.13 / 11,462 | -291 / -1.06 / 11,486 |
| Donchian | -127 / -0.42 / 7,896 | -91 / -0.35 / 7,056 | -128 / -0.44 / 7,525 | -148 / -0.49 / 8,625 |
| Bollinger | -30 / -0.13 / 4,351 | -138 / -0.66 / 6,551 | -71 / -0.31 / 5,419 | -30 / -0.13 / 4,351 |
| RSI | -17 / -0.11 / 2,379 | -35 / -0.23 / 2,892 | -27 / -0.17 / 2,612 | -17 / -0.11 / 2,379 |
| ORB | -67 / -1.67 / 2,815 | -67 / -1.67 / 2,815 | -67 / -1.67 / 2,815 | -67 / -1.67 / 2,815 |
| Gap | -23 / -0.79 / 1,388 | -23 / -0.79 / 1,388 | -23 / -0.79 / 1,388 | -23 / -0.79 / 1,388 |

### Monthly loss limit (R$)

Cells: per month (R$) / Sharpe / max drawdown (R$).

| Family | none | 500 | 1000 | 2000 |
| --- | ---: | ---: | ---: | ---: |
| SMA | -228 / -0.79 / 8,421 | 41 / 0.17 / 2,827 | -150 / -0.55 / 5,766 | -227 / -0.79 / 8,380 |
| EMA | -291 / -1.06 / 11,486 | -214 / -0.99 / 8,019 | -309 / -1.20 / 11,458 | -301 / -1.10 / 11,859 |
| Donchian | -127 / -0.42 / 7,896 | -166 / -0.66 / 7,366 | -179 / -0.61 / 9,422 | -127 / -0.42 / 7,896 |
| Bollinger | -30 / -0.13 / 4,351 | -179 / -0.94 / 7,576 | -71 / -0.31 / 5,643 | -30 / -0.13 / 4,351 |
| RSI | -17 / -0.11 / 2,379 | -19 / -0.13 / 2,027 | -47 / -0.30 / 2,379 | -17 / -0.11 / 2,379 |
| ORB | -67 / -1.67 / 2,815 | -67 / -1.67 / 2,815 | -67 / -1.67 / 2,815 | -67 / -1.67 / 2,815 |
| Gap | -23 / -0.79 / 1,388 | -23 / -0.79 / 1,388 | -23 / -0.79 / 1,388 | -23 / -0.79 / 1,388 |

### Portfolio session loss limit (7 baselines, one contract each, separate books; after the trigger no member enters again that session)

| Limit (R$) | Per month | Sharpe | Max DD |
| --- | ---: | ---: | ---: |
| none | -783 | -1.49 | 28,240 |
| 200 | -387 | -0.90 | 13,878 |
| 400 | -682 | -1.40 | 24,626 |
| 800 | -813 | -1.55 | 29,302 |
| 1,600 | -783 | -1.49 | 28,240 |

### Volatility-scaled stop and target (engine runs)

Stop = k x the average daily range of the previous 20 sessions (in points, rounded to the tick; known at the open); target = multiple of the stop or none. Cells: per month (R$) / Sharpe.

| Family | Baseline | k=0.25, t=1x | k=0.25, t=2x | k=0.25, t=none | k=0.5, t=1x | k=0.5, t=2x | k=0.5, t=none | k=1, t=1x | k=1, t=2x | k=1, t=none |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| SMA | -228 | -232 / -1.04 | -266 / -1.04 | -232 / -0.85 | -232 / -0.86 | -201 / -0.71 | -204 / -0.71 | -223 / -0.78 | -228 / -0.79 | -227 / -0.79 |
| EMA | -291 | -307 / -1.49 | -266 / -1.07 | -302 / -1.12 | -231 / -0.90 | -308 / -1.15 | -278 / -1.01 | -321 / -1.20 | -294 / -1.07 | -291 / -1.06 |
| Donchian | -127 | -255 / -1.00 | -215 / -0.80 | -215 / -0.76 | -88 / -0.30 | -115 / -0.39 | -98 / -0.33 | -147 / -0.49 | -128 / -0.42 | -127 / -0.42 |
| Bollinger | -30 | -37 / -0.19 | -76 / -0.38 | -65 / -0.32 | -8 / -0.04 | -6 / -0.03 | -8 / -0.03 | -14 / -0.06 | -16 / -0.07 | -16 / -0.07 |
| RSI | -17 | -118 / -0.83 | -99 / -0.67 | -99 / -0.67 | -29 / -0.19 | -30 / -0.19 | -30 / -0.19 | -8 / -0.05 | -8 / -0.05 | -8 / -0.05 |
| ORB | -67 | -85 / -0.68 | -76 / -0.45 | 5 / 0.02 | -100 / -0.46 | -36 / -0.14 | -26 / -0.10 | -51 / -0.18 | -45 / -0.16 | -45 / -0.16 |
| Gap | -23 | 44 / 0.46 | 96 / 0.73 | 206 / 1.15 | 118 / 0.70 | 155 / 0.77 | 206 / 0.97 | 184 / 0.85 | 241 / 1.05 | 239 / 1.04 |

## Walk-forward procedures

| Procedure | Per month | 95% CI | % / month | Sharpe [95% CI] | Max DD % of 10k | After tax / month | Diff vs reference [CI] | Diff CI, block 5 / 21 | After-tax diff [CI] | Folds > 0 | Folds better |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| SMA: session rule | -93 | [-375, 195] | -0.93% | -0.45 [-1.89, 0.90] | 47.9% | -110 | 36 [-167, 244] | [-163, 240] / [-159, 240] | 47 [-137, 236] | 1/4 | 2/4 |
| SMA: suspension | 37 | [-192, 266] | 0.37% | 0.23 [-1.17, 1.65] | 22.4% | 13 | 166 [-101, 444] | [-89, 435] / [-80, 437] | 170 [-94, 463] | 2/4 | 3/4 |
| SMA: vol stop | -174 | [-484, 126] | -1.74% | -0.77 [-2.12, 0.57] | 69.3% | -196 | -45 [-182, 80] | [-174, 77] / [-155, 49] | -39 [-174, 92] | 2/4 | 1/4 |
| EMA: session rule | -264 | [-526, 1] | -2.64% | -1.26 [-2.56, 0.00] | 74.1% | -269 | -32 [-193, 138] | [-190, 129] / [-180, 124] | -29 [-183, 146] | 1/4 | 2/4 |
| EMA: suspension | -2 | [-185, 170] | -0.02% | -0.02 [-1.36, 1.27] | 17.8% | -11 | 230 [-42, 497] | [-23, 495] / [-36, 498] | 229 [0, 492] | 1/4 | 3/4 |
| EMA: vol stop | -245 | [-554, 60] | -2.45% | -1.08 [-2.39, 0.27] | 69.4% | -251 | -13 [-131, 103] | [-134, 98] / [-115, 75] | -11 [-121, 90] | 1/4 | 1/4 |
| Donchian: session rule | -49 | [-385, 291] | -0.49% | -0.20 [-1.63, 1.18] | 57.7% | -59 | -16 [-166, 153] | [-167, 141] / [-180, 132] | -10 [-145, 111] | 1/4 | 3/4 |
| Donchian: suspension | -33 | [-412, 345] | -0.33% | -0.12 [-1.51, 1.30] | 59.8% | -49 | 0 [0, 0] | [0, 0] / [0, 0] | 0 [0, 0] | 2/4 | 0/4 |
| Donchian: vol stop | -118 | [-456, 222] | -1.18% | -0.48 [-1.90, 0.91] | 70.5% | -125 | -85 [-257, 74] | [-277, 93] / [-266, 66] | -76 [-240, 62] | 1/4 | 2/4 |
| Bollinger: session rule | 32 | [-249, 314] | 0.32% | 0.16 [-1.22, 1.56] | 27.3% | 21 | 1 [-76, 85] | [-77, 85] / [-73, 82] | 1 [-69, 67] | 3/4 | 2/4 |
| Bollinger: suspension | -19 | [-288, 249] | -0.19% | -0.09 [-1.45, 1.27] | 22.4% | -19 | -49 [-134, 37] | [-137, 26] / [-129, 16] | -39 [-99, -6] | 2/4 | 0/4 |
| Bollinger: vol stop | -22 | [-295, 250] | -0.22% | -0.11 [-1.49, 1.26] | 29.0% | -23 | -53 [-133, 31] | [-140, 28] / [-154, 33] | -44 [-126, 23] | 2/4 | 2/4 |
| RSI: session rule | -53 | [-238, 124] | -0.53% | -0.37 [-1.61, 0.92] | 25.2% | -55 | -28 [-60, 3] | [-61, 5] / [-61, 7] | -27 [-57, 3] | 1/4 | 1/4 |
| RSI: suspension | -25 | [-211, 156] | -0.25% | -0.17 [-1.43, 1.16] | 19.0% | -28 | 0 [0, 0] | [0, 0] / [0, 0] | 0 [0, 0] | 1/4 | 0/4 |
| RSI: vol stop | -20 | [-210, 159] | -0.20% | -0.14 [-1.41, 1.18] | 18.8% | -23 | 5 [-5, 16] | [-3, 15] / [-1, 13] | 5 [-2, 12] | 1/4 | 2/4 |
| ORB: session rule | -79 | [-136, -20] | -0.79% | -1.96 [-3.45, -0.49] | 19.6% | -79 | 0 [0, 0] | [0, 0] / [0, 0] | 0 [0, 0] | 1/4 | 0/4 |
| ORB: suspension | -20 | [-46, 6] | -0.20% | -1.08 [-2.52, 0.31] | 5.0% | -20 | 59 [8, 108] | [7, 110] / [3, 114] | 59 [0, 119] | 1/4 | 3/4 |
| ORB: vol stop | 13 | [-292, 321] | 0.13% | 0.06 [-1.36, 1.41] | 56.6% | -11 | 91 [-204, 389] | [-210, 401] / [-229, 494] | 68 [-239, 368] | 1/4 | 2/4 |
| Gap: session rule | -24 | [-62, 15] | -0.24% | -0.87 [-2.25, 0.56] | 10.4% | -24 | 0 [0, 0] | [0, 0] / [0, 0] | 0 [0, 0] | 2/4 | 0/4 |
| Gap: suspension | 0 | [-22, 23] | 0.00% | 0.02 [-1.37, 1.42] | 3.2% | -1 | 24 [-6, 54] | [-4, 53] / [-4, 56] | 23 [-4, 55] | 2/4 | 3/4 |
| Gap: vol stop | 130 | [-61, 339] | 1.30% | 0.88 [-0.47, 2.08] | 24.6% | 96 | 153 [-35, 358] | [-50, 350] / [-45, 347] | 120 [-41, 282] | 2/4 | 2/4 |

Choices per fold:

| Family | Rule | 2023H1 | 2023H2 | 2024H1 | 2024H2 | Full development |
| --- | --- | --- | --- | --- | --- | --- |
| SMA | session | L=50 | L=200 | L=200 | L=50 | L=50 |
| SMA | suspension | 20 | 20 | 20 | 20 | 20 |
| SMA | vol stop | k=0.25, t=none | k=0.25, t=2x | k=0.25, t=1x | k=0.5, t=none | k=0.5, t=2x |
| EMA | session | L=200 | N=2 | L=200 | L=100 | N=2 |
| EMA | suspension | 60 | 60 | 60 | 60 | 60 |
| EMA | vol stop | k=0.5, t=none | k=0.5, t=1x | k=0.5, t=1x | k=0.5, t=1x | k=0.5, t=1x |
| Donchian | session | L=200 | L=50 | L=200 | L=200 | N=2 |
| Donchian | suspension | none | none | none | none | none |
| Donchian | vol stop | k=0.25, t=1x | k=0.25, t=1x | k=0.5, t=none | k=0.5, t=none | k=0.5, t=1x |
| Bollinger | session | L=50 | L=50 | L=50 | L=50 | L=50 |
| Bollinger | suspension | 10 | none | none | none | none |
| Bollinger | vol stop | k=0.25, t=none | k=1, t=1x | k=1, t=1x | k=1, t=1x | k=0.5, t=2x |
| RSI | session | L=50 | L=50 | L=50 | L=50 | L=50 |
| RSI | suspension | none | none | none | none | none |
| RSI | vol stop | none | none | k=1, t=1x | k=1, t=1x | k=1, t=1x |
| ORB | session | none | none | none | none | none |
| ORB | suspension | 60 | 60 | 10 | 10 | 10 |
| ORB | vol stop | k=1, t=1x | k=0.5, t=1x | k=0.25, t=none | k=0.25, t=none | k=0.25, t=none |
| Gap | session | none | none | none | none | none |
| Gap | suspension | 10 | 60 | 60 | 60 | 60 |
| Gap | vol stop | k=0.25, t=none | k=0.25, t=none | k=0.25, t=none | k=0.25, t=none | k=0.25, t=none |

## Engine verification of the post-hoc rules

Each rule applied post hoc to the stored unconstrained run vs a direct engine run with the rule (session rules: `daily_loss_limit` / `max_consecutive_losses`; gates and suspensions: signals held flat on the disabled sessions), development period:

| Configuration | Rule | Sessions | Max abs daily diff (R$) | Equal within R$ 0.01 |
| --- | ---: | ---: | ---: | ---: |
| `moving_average_sw_9_lw_21_rr 5m` | L=100 | 749 | 0.000000 | yes |
| `moving_average_sw_9_lw_21_rr 5m` | N=2 | 749 | 0.000000 | yes |
| `bollinger_w_20_k_2_rr 5m` | L=100 | 749 | 0.000000 | yes |
| `bollinger_w_20_k_2_rr 5m` | N=2 | 749 | 0.000000 | yes |
| `orb_rm_15_buf_0_me_1_sl_150_tp_150 5m` | L=100 | 749 | 0.000000 | yes |
| `orb_rm_15_buf_0_me_1_sl_150_tp_150 5m` | N=2 | 749 | 0.000000 | yes |
| `moving_average_sw_9_lw_21_rr 5m` | gate vol20: mid | 749 | 0.000000 | yes |
| `moving_average_sw_9_lw_21_rr 5m` | suspension 20 sessions | 749 | 0.000000 | yes |

The portfolio loss limit is not engine-verified (it would need a joint multi-account engine); it uses the same trade-filter code that is verified above for one account.
