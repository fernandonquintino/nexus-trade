# Statistics: uncertainty, overfitting, stability, costs, concentration

Evidence label: **development in-sample (2022-2024)** unless stated. Unit: net P&L per session in R$ for one WIN contract, every session counted (zero without trades); per month = x 21 sessions; % of R$ 10,000. Intervals: 95% stationary block bootstrap (Politis-Romano), automatic mean block length (Politis-White), 2,000 resamples. Sharpe annualized with sqrt(252) (assumes independent days; the intervals do not).

## Individual configurations

| Configuration | Per month | 95% CI | % / month | Sharpe [95% CI] | HAC t | Lag-1 | Active days | Trades | Months needed | DSR (raw N) | DSR (eff. N) | FDR 10% |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `baseline SMA 5m` | -228 | [-549, 92] | -2.28% | -0.79 [-1.91, 0.33] | -1.42 | 0.04 | 749 | 4,040 | 163 | 0.00 | 0.00 | no |
| `baseline EMA 5m` | -291 | [-585, 5] | -2.91% | -1.06 [-2.14, 0.02] | -2.00 | -0.03 | 734 | 3,417 | 79 | 0.00 | 0.00 | no |
| `baseline Donchian 5m` | -127 | [-464, 213] | -1.27% | -0.42 [-1.53, 0.72] | -0.77 | -0.06 | 749 | 2,047 | 470 | 0.00 | 0.01 | no |
| `baseline Bollinger 5m` | -30 | [-239, 178] | -0.30% | -0.13 [-1.00, 0.75] | -0.26 | -0.06 | 747 | 2,860 | 5194 | 0.00 | 0.04 | no |
| `baseline RSI 5m` | -17 | [-188, 159] | -0.17% | -0.11 [-1.15, 1.05] | -0.20 | -0.06 | 683 | 1,149 | 7247 | 0.00 | 0.04 | no |
| `baseline ORB 5m` | -67 | [-113, -22] | -0.67% | -1.67 [-2.84, -0.54] | -2.75 | 0.03 | 744 | 744 | 36 | 0.00 | 0.00 | yes |
| `baseline Gap 5m` | -23 | [-57, 11] | -0.23% | -0.79 [-1.97, 0.38] | -1.38 | -0.00 | 388 | 388 | 151 | 0.00 | 0.00 | no |
| `baseline SMA 1m` | -903 | [-1,271, -519] | -9.03% | -2.75 [-3.93, -1.57] | -4.70 | -0.01 | 747 | 20,128 | 12 | 0.00 | 0.00 | yes |
| `baseline EMA 1m` | -1,083 | [-1,444, -731] | -10.83% | -3.30 [-4.44, -2.22] | -6.11 | -0.05 | 748 | 17,489 | 8 | 0.00 | 0.00 | yes |
| `baseline Donchian 1m` | -323 | [-628, -19] | -3.23% | -1.02 [-1.99, -0.06] | -2.06 | -0.06 | 748 | 8,406 | 80 | 0.00 | 0.00 | no |
| `baseline Bollinger 1m` | -311 | [-558, -57] | -3.11% | -1.30 [-2.31, -0.24] | -2.52 | -0.13 | 748 | 13,594 | 43 | 0.00 | 0.00 | yes |
| `baseline RSI 1m` | -61 | [-227, 116] | -0.61% | -0.37 [-1.35, 0.71] | -0.71 | -0.09 | 749 | 5,116 | 580 | 0.00 | 0.00 | no |
| `baseline ORB 1m` | -42 | [-87, 3] | -0.42% | -1.07 [-2.21, 0.08] | -1.81 | -0.03 | 716 | 716 | 78 | 0.00 | 0.00 | no |
| `baseline Gap 1m` | -70 | [-101, -39] | -0.70% | -2.50 [-3.62, -1.37] | -4.14 | -0.01 | 366 | 366 | 15 | 0.00 | 0.00 | yes |
| `frozen moving_average_sw_50_lw_200_rr 5m` | 101 | [-71, 261] | 1.01% | 0.69 [-0.49, 1.78] | 1.27 | -0.04 | 360 | 448 | 185 | 0.03 | 0.35 | no |
| `frozen rsi_w_21_lo_40_up_60_rr 5m` | 107 | [-122, 346] | 1.07% | 0.53 [-0.59, 1.76] | 0.93 | -0.00 | 746 | 1,810 | 334 | 0.02 | 0.26 | no |
| `frozen bollinger_w_50_k_2_rr 5m` | 53 | [-193, 316] | 0.53% | 0.22 [-0.79, 1.30] | 0.45 | -0.06 | 735 | 1,542 | 1743 | 0.00 | 0.12 | no |
| `frozen donchian_w_100_buf_20_rr 5m` | 38 | [-241, 310] | 0.38% | 0.15 [-0.96, 1.26] | 0.27 | 0.01 | 649 | 764 | 4172 | 0.00 | 0.10 | no |
| `frozen moving_average_sw_50_lw_200_rs 1m` | -81 | [-266, 88] | -0.81% | -0.53 [-1.72, 0.58] | -0.88 | -0.01 | 646 | 1,363 | 334 | 0.00 | 0.00 | no |
| `frozen orb_rm_5_buf_5_me_1_sl_150_tp_150 1m` | -15 | [-60, 30] | -0.15% | -0.38 [-1.51, 0.76] | -0.63 | 0.00 | 716 | 716 | 658 | 0.00 | 0.00 | no |
| `frozen opening_gap_mg_500_me_1_sl_150_tp_150 5m` | -9 | [-35, 16] | -0.09% | -0.40 [-1.60, 0.75] | -0.69 | -0.02 | 213 | 213 | 573 | 0.00 | 0.01 | no |
| `frozen ema_sw_20_lw_50_rs 5m` | -47 | [-163, 69] | -0.47% | -0.46 [-1.65, 0.64] | -0.80 | 0.00 | 380 | 590 | 456 | 0.00 | 0.01 | no |
| `frozen donchian_w_100_buf_20_rr 1m` | -109 | [-460, 225] | -1.09% | -0.35 [-1.51, 0.76] | -0.64 | -0.06 | 749 | 2,041 | 657 | 0.00 | 0.00 | no |
| `frozen rsi_w_21_lo_30_up_70_rr 1m` | -150 | [-332, 20] | -1.50% | -0.99 [-2.07, 0.14] | -1.80 | 0.00 | 728 | 2,205 | 96 | 0.00 | 0.00 | no |
| `frozen orb_rm_5_buf_0_me_1_sl_150_tp_150 5m` | -17 | [-64, 29] | -0.17% | -0.43 [-1.58, 0.72] | -0.76 | -0.02 | 744 | 744 | 483 | 0.00 | 0.01 | no |
| `frozen bollinger_w_50_k_3_rr 1m` | -118 | [-307, 84] | -1.18% | -0.67 [-1.70, 0.48] | -1.30 | -0.05 | 739 | 2,607 | 189 | 0.00 | 0.00 | no |
| `frozen ema_sw_20_lw_50_rr 1m` | -481 | [-834, -153] | -4.81% | -1.57 [-2.71, -0.50] | -2.83 | -0.04 | 749 | 7,573 | 35 | 0.00 | 0.00 | yes |
| `frozen opening_gap_mg_100_me_1_sl_150_tp_150 1m` | -74 | [-113, -33] | -0.74% | -2.06 [-3.15, -0.92] | -3.72 | -0.01 | 601 | 601 | 22 | 0.00 | 0.00 | yes |

- **Deflated Sharpe (DSR)**: probability that the configuration's true per-day Sharpe exceeds the expected best of N unskilled trials, given its skewness, kurtosis and length. Trials are the development selection universe of the same bar size: 5m: raw N = 233, effective N = 7.9, spread of per-day Sharpe 0.0392; 1m: raw N = 251, effective N = 5.0, spread of per-day Sharpe 0.1083. Effective N is the participation ratio of the correlation eigenvalues (grid neighbours are nearly the same strategy). The spread across trials sets the bar: wide spreads (costs, very different trade frequencies) make the expected best-of-N high. A probability, not a pass mark.
- **HAC t**: daily mean over its Newey-West standard error; **FDR 10%**: Benjamini-Hochberg across the rows of this table (two-sided HAC p-values).
- **Months needed**: data needed to tell a mean like this from zero (5% two-sided, 80% power, lag-1 autocorrelation inflation). Compare with the 36 development months: most edges here are far too small to be confirmed by one more year.

### Block-length sensitivity (95% CI of the per-month result, 5m)

| Configuration | auto | auto block | 1 | 5 | 10 | 21 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `baseline SMA 5m` | -549 .. 92 | 1.6 | -554 .. 76 | -543 .. 91 | -539 .. 79 | -537 .. 82 |
| `baseline EMA 5m` | -585 .. 5 | 1.6 | -605 .. 20 | -579 .. -6 | -580 .. -31 | -571 .. -25 |
| `baseline Donchian 5m` | -464 .. 213 | 2.6 | -473 .. 218 | -443 .. 188 | -410 .. 175 | -395 .. 162 |
| `baseline Bollinger 5m` | -239 .. 178 | 9.9 | -312 .. 232 | -270 .. 190 | -244 .. 178 | -217 .. 151 |
| `baseline RSI 5m` | -188 .. 159 | 2.4 | -194 .. 160 | -174 .. 148 | -173 .. 132 | -165 .. 127 |
| `baseline ORB 5m` | -113 .. -22 | 1.4 | -112 .. -21 | -117 .. -18 | -117 .. -15 | -116 .. -17 |
| `baseline Gap 5m` | -57 .. 11 | 1.0 | -57 .. 11 | -56 .. 9 | -56 .. 9 | -57 .. 11 |
| `frozen moving_average_sw_50_lw_200_rr 5m` | -71 .. 261 | 1.8 | -64 .. 268 | -50 .. 254 | -55 .. 256 | -50 .. 254 |
| `frozen rsi_w_21_lo_40_up_60_rr 5m` | -122 .. 346 | 1.0 | -122 .. 346 | -103 .. 324 | -105 .. 328 | -102 .. 313 |
| `frozen bollinger_w_50_k_2_rr 5m` | -193 .. 316 | 2.5 | -218 .. 333 | -193 .. 290 | -160 .. 269 | -143 .. 248 |
| `frozen donchian_w_100_buf_20_rr 5m` | -241 .. 310 | 1.0 | -241 .. 310 | -242 .. 320 | -222 .. 300 | -214 .. 267 |
| `frozen opening_gap_mg_500_me_1_sl_150_tp_150 5m` | -35 .. 16 | 1.2 | -34 .. 16 | -33 .. 16 | -32 .. 15 | -31 .. 15 |
| `frozen ema_sw_20_lw_50_rs 5m` | -163 .. 69 | 1.0 | -163 .. 69 | -159 .. 65 | -158 .. 67 | -149 .. 53 |
| `frozen orb_rm_5_buf_0_me_1_sl_150_tp_150 5m` | -64 .. 29 | 1.0 | -65 .. 28 | -63 .. 28 | -64 .. 30 | -67 .. 33 |

A conclusion that changes sign across block lengths is fragile.

![forest plot](figures/stat_forest_5m.png)

## Overfitting of the selection procedure (PBO)

Probability of backtest overfitting by combinatorially symmetric cross-validation: development split into 16 blocks of about 47 sessions; in each of the 12,870 half/half splits the best in-sample Sharpe is located in the other half. PBO = share of splits where it ranks at or below the median. It describes the procedure (pick the best of a family), not any configuration; it assumes exchangeable blocks.

| Family | Bars | Configurations | PBO |
| --- | ---: | ---: | ---: |
| SMA | 5m | 156 | 0.40 |
| EMA | 5m | 8 | 0.53 |
| Donchian | 5m | 20 | 0.37 |
| Bollinger | 5m | 15 | 0.21 |
| RSI | 5m | 9 | 0.34 |
| ORB | 5m | 20 | 0.09 |
| Gap | 5m | 5 | 0.50 |
| all families | 5m | 233 | 0.44 |
| SMA | 1m | 174 | 0.02 |
| EMA | 1m | 8 | 0.00 |
| Donchian | 1m | 20 | 0.10 |
| Bollinger | 1m | 15 | 0.27 |
| RSI | 1m | 9 | 0.38 |
| ORB | 1m | 20 | 0.18 |
| Gap | 1m | 5 | 0.00 |
| all families | 1m | 251 | 0.12 |

![PBO histogram](figures/stat_pbo_5m.png)

## Parameter stability

Spearman rank correlation of the grid's yearly Sharpe between consecutive years (1 = the same configurations stay best, 0 = no relation):

| Family | Bars | Configurations | 2022->2023 | 2023->2024 |
| --- | ---: | ---: | ---: | ---: |
| SMA | 5m | 156 | 0.04 | -0.31 |
| EMA | 5m | 8 | -0.36 | 0.19 |
| Donchian | 5m | 20 | -0.47 | -0.11 |
| Bollinger | 5m | 15 | 0.41 | 0.18 |
| RSI | 5m | 9 | 0.05 | -0.38 |
| ORB | 5m | 20 | 0.28 | -0.12 |
| Gap | 5m | 5 | 0.60 | -0.30 |
| SMA | 1m | 174 | 0.61 | 0.66 |
| EMA | 1m | 8 | 0.93 | 0.74 |
| Donchian | 1m | 20 | 0.25 | 0.55 |
| Bollinger | 1m | 15 | 0.25 | 0.32 |
| RSI | 1m | 9 | 0.87 | 0.43 |
| ORB | 1m | 20 | 0.44 | 0.68 |
| Gap | 1m | 5 | 0.60 | 0.30 |

Best SMA configuration of each year, and how it did in the other years:

| Bars | Year | Best | Sharpe | Same configuration, other years |
| --- | --- | --- | --- | ---: |
| 5m | 2022 | `moving_average_sw_15_lw_100_rs 5m` | 1.40 | 2023: -1.41, 2024: -0.77 |
| 5m | 2023 | `moving_average_sw_15_lw_26_rs 5m` | 2.80 | 2022: -0.82, 2024: -2.30 |
| 5m | 2024 | `moving_average_sw_50_lw_100_rs 5m` | 1.91 | 2022: -1.00, 2023: nan |
| 1m | 2022 | `moving_average_sw_15_lw_45_rs 1m` | 0.78 | 2023: -2.14, 2024: -1.98 |
| 1m | 2023 | `moving_average_sw_30_lw_200_rs 1m` | 2.26 | 2022: -0.73, 2024: -1.70 |
| 1m | 2024 | `moving_average_sw_50_lw_150_rr 1m` | -0.36 | 2022: -1.12, 2023: 0.09 |

Yearly Sharpe of the 5m baselines and 5m frozen candidates:

| Configuration | 2022 | 2023 | 2024 |
| --- | ---: | ---: | ---: |
| `moving_average_sw_9_lw_21_rr 5m` | -1.20 | 0.63 | -1.81 |
| `ema_sw_9_lw_21_rr 5m` | -1.21 | 0.31 | -2.36 |
| `donchian_w_20_buf_0_rr 5m` | -0.88 | -0.09 | -0.15 |
| `bollinger_w_20_k_2_rr 5m` | -0.53 | -0.05 | 0.36 |
| `rsi_w_14_lo_30_up_70_rr 5m` | -0.01 | -0.13 | -0.22 |
| `orb_rm_15_buf_0_me_1_sl_150_tp_150 5m` | -1.09 | -0.65 | -3.29 |
| `opening_gap_mg_300_me_1_sl_150_tp_150 5m` | -0.65 | -2.74 | 1.14 |
| `moving_average_sw_50_lw_200_rr 5m` | 1.20 | 1.26 | -0.54 |
| `rsi_w_21_lo_40_up_60_rr 5m` | 0.88 | 0.33 | 0.27 |
| `bollinger_w_50_k_2_rr 5m` | -0.04 | 0.21 | 0.62 |
| `donchian_w_100_buf_20_rr 5m` | 0.48 | -0.29 | 0.21 |
| `opening_gap_mg_500_me_1_sl_150_tp_150 5m` | -0.73 | -0.38 | 0.08 |
| `ema_sw_20_lw_50_rs 5m` | -0.05 | -0.13 | -2.06 |
| `orb_rm_5_buf_0_me_1_sl_150_tp_150 5m` | -0.07 | -0.77 | -0.45 |

## Degradation over time

Rolling 6-month (126 sessions) mean daily P&L, as R$ per month, 5m baselines:

![rolling P&L](figures/stat_rolling_5m.png)

## Cost robustness

Breakeven slippage: the slippage per execution and contract that brings the net result to zero, in points (and ticks of 5 points), against the assumed 2.5 points (0.5 tick). Exact for market-order strategies; approximate (flagged) when stops or targets are set from slipped fills.

| Configuration | Breakeven (points) | Ticks | vs 2.5 assumed | Exits |
| --- | ---: | ---: | ---: | ---: |
| `baseline SMA 5m` | -0.0 | -0.01 | below | market |
| `baseline EMA 5m` | -2.6 | -0.52 | below | market |
| `baseline Donchian 5m` | -0.5 | -0.11 | below | market |
| `baseline Bollinger 5m` | 4.1 | 0.81 | above | market |
| `baseline RSI 5m` | 3.7 | 0.73 | above | market |
| `baseline ORB 5m` | -3.0 | -0.61 | below | stop/target (approx.) |
| `baseline Gap 5m` | -0.3 | -0.05 | below | stop/target (approx.) |
| `baseline SMA 1m` | 1.0 | 0.20 | below | market |
| `baseline EMA 1m` | -0.5 | -0.10 | below | market |
| `baseline Donchian 1m` | 1.6 | 0.31 | below | market |
| `baseline Bollinger 1m` | 3.0 | 0.59 | above | market |
| `baseline RSI 1m` | 3.9 | 0.79 | above | market |
| `baseline ORB 1m` | -0.3 | -0.05 | below | stop/target (approx.) |
| `baseline Gap 1m` | -12.1 | -2.42 | below | stop/target (approx.) |
| `frozen moving_average_sw_50_lw_200_rr 5m` | 25.2 | 5.04 | above | market |
| `frozen rsi_w_21_lo_40_up_60_rr 5m` | 10.2 | 2.05 | above | market |
| `frozen bollinger_w_50_k_2_rr 5m` | 8.1 | 1.61 | above | market |
| `frozen donchian_w_100_buf_20_rr 5m` | 9.4 | 1.88 | above | market |
| `frozen moving_average_sw_50_lw_200_rs 1m` | -0.3 | -0.06 | below | market |
| `frozen orb_rm_5_buf_5_me_1_sl_150_tp_150 1m` | 3.1 | 0.63 | above | stop/target (approx.) |
| `frozen opening_gap_mg_500_me_1_sl_150_tp_150 5m` | 1.4 | 0.29 | below | stop/target (approx.) |
| `frozen ema_sw_20_lw_50_rs 5m` | -2.0 | -0.41 | below | market |
| `frozen donchian_w_100_buf_20_rr 1m` | 0.2 | 0.05 | below | market |
| `frozen rsi_w_21_lo_30_up_70_rr 1m` | -1.0 | -0.21 | below | market |
| `frozen orb_rm_5_buf_0_me_1_sl_150_tp_150 5m` | 2.9 | 0.58 | above | stop/target (approx.) |
| `frozen bollinger_w_50_k_3_rr 1m` | 1.0 | 0.19 | below | market |
| `frozen ema_sw_20_lw_50_rr 1m` | -0.7 | -0.13 | below | market |
| `frozen opening_gap_mg_100_me_1_sl_150_tp_150 1m` | -6.0 | -1.20 | below | stop/target (approx.) |

## Concentration

| Configuration | Net | w/o top 1% days | w/o top 5% days | w/o top 1% trades | w/o top 5% trades | Profit factor | Per trade |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `baseline SMA 5m` | -8,134 | -12,945 | -25,008 | -24,442 | -60,043 | 0.94 | -2.01 |
| `baseline EMA 5m` | -10,362 | -15,110 | -25,996 | -26,753 | -59,545 | 0.91 | -3.03 |
| `baseline Donchian 5m` | -4,542 | -9,706 | -22,590 | -16,193 | -42,823 | 0.96 | -2.22 |
| `baseline Bollinger 5m` | -1,072 | -4,752 | -14,462 | -6,524 | -19,724 | 0.99 | -0.37 |
| `baseline RSI 5m` | -610 | -2,826 | -7,884 | -2,752 | -8,232 | 0.98 | -0.53 |
| `baseline ORB 5m` | -2,391 | -2,627 | -3,512 | -2,627 | -3,512 | 0.81 | -3.21 |
| `baseline Gap 5m` | -815 | -933 | -1,405 | -933 | -1,405 | 0.87 | -2.10 |
| `baseline SMA 1m` | -32,202 | -38,104 | -51,334 | -80,416 | -167,544 | 0.89 | -1.60 |
| `baseline EMA 1m` | -38,620 | -44,049 | -56,837 | -87,074 | -172,969 | 0.86 | -2.21 |
| `baseline Donchian 1m` | -11,520 | -17,226 | -31,107 | -40,310 | -99,986 | 0.94 | -1.37 |
| `baseline Bollinger 1m` | -11,083 | -14,883 | -24,178 | -23,529 | -51,725 | 0.94 | -0.82 |
| `baseline RSI 1m` | -2,190 | -4,537 | -10,836 | -7,382 | -18,990 | 0.97 | -0.43 |
| `baseline ORB 1m` | -1,509 | -1,745 | -2,571 | -1,745 | -2,571 | 0.87 | -2.11 |
| `baseline Gap 1m` | -2,501 | -2,619 | -3,062 | -2,619 | -3,062 | 0.64 | -6.83 |
| `frozen moving_average_sw_50_lw_200_rr 5m` | 3,620 | 1,716 | -3,015 | 1,340 | -4,494 | 1.16 | 8.08 |
| `frozen rsi_w_21_lo_40_up_60_rr 5m` | 3,800 | 668 | -6,794 | 666 | -7,194 | 1.07 | 2.10 |
| `frozen bollinger_w_50_k_2_rr 5m` | 1,891 | -2,378 | -11,458 | -2,514 | -12,714 | 1.03 | 1.23 |
| `frozen donchian_w_100_buf_20_rr 5m` | 1,350 | -2,432 | -12,364 | -2,962 | -14,576 | 1.02 | 1.77 |
| `frozen moving_average_sw_50_lw_200_rs 1m` | -2,884 | -6,054 | -12,242 | -8,154 | -18,980 | 0.93 | -2.12 |
| `frozen orb_rm_5_buf_5_me_1_sl_150_tp_150 1m` | -533 | -769 | -1,595 | -769 | -1,595 | 0.95 | -0.74 |
| `frozen opening_gap_mg_500_me_1_sl_150_tp_150 5m` | -304 | -393 | -629 | -393 | -629 | 0.91 | -1.43 |
| `frozen ema_sw_20_lw_50_rs 5m` | -1,659 | -3,710 | -6,770 | -4,589 | -9,202 | 0.91 | -2.81 |
| `frozen donchian_w_100_buf_20_rr 1m` | -3,880 | -8,968 | -21,668 | -15,904 | -43,748 | 0.96 | -1.90 |
| `frozen rsi_w_21_lo_30_up_70_rr 1m` | -5,332 | -7,162 | -12,443 | -8,055 | -14,652 | 0.89 | -2.42 |
| `frozen orb_rm_5_buf_0_me_1_sl_150_tp_150 5m` | -622 | -858 | -1,743 | -858 | -1,743 | 0.95 | -0.84 |
| `frozen bollinger_w_50_k_3_rr 1m` | -4,202 | -6,734 | -12,808 | -8,258 | -17,998 | 0.94 | -1.61 |
| `frozen ema_sw_20_lw_50_rr 1m` | -17,138 | -22,698 | -35,089 | -46,082 | -102,746 | 0.90 | -2.26 |
| `frozen opening_gap_mg_100_me_1_sl_150_tp_150 1m` | -2,644 | -2,851 | -3,559 | -2,851 | -3,559 | 0.75 | -4.40 |

### Net P&L by entry hour (5m baselines, R$ total)

| Hour | SMA | EMA | Donchian | Bollinger | RSI | ORB | Gap |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 9 | -1,833 | -3,430 | 100 | 1,708 | 3,306 | -1,205 | -815 |
| 10 | -1,192 | -922 | 1,395 | -4,294 | 260 | -956 | 0 |
| 11 | -3,112 | -2,262 | -855 | 1,288 | -2,810 | -166 | 0 |
| 12 | -134 | 8 | -1,538 | 85 | 524 | -63 | 0 |
| 13 | -90 | 58 | -304 | 774 | 126 | 0 | 0 |
| 14 | -574 | -1,561 | -1,480 | -542 | -299 | 30 | 0 |
| 15 | -772 | -2,066 | -1,632 | 1,503 | -248 | 0 | 0 |
| 16 | 334 | 536 | -516 | -1,200 | -1,253 | -32 | 0 |
| 17 | -762 | -722 | 286 | -392 | -214 | 0 | 0 |
