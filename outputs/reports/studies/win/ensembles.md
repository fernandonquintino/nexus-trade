# Ensembles

Diagnostics: **development in-sample (2022-2024)**. Ensemble rows: **walk-forward out-of-sample (joined test folds 2023H1-2024H2)**, members and weights fitted on each training window.

Accounting: ensembles are separate books (one per member). Normalized ensembles have weights summing to one contract-equivalent: a research construct (fractional contracts), **not executable**, used for scale-free comparison (Sharpe, % per month). The executable version is one separately funded account per member (one contract each): see the capital and taxes page. In a single account B3 nets WIN positions, so separate books in one account are not executable; netting is not simulated (diagnostic only, below).

## Diversification diagnostics (5m baselines)

![correlation matrix](figures/ens_correlation.png)

Weekly correlation:

|  | SMA | EMA | Donchian | Bollinger | RSI | ORB | Gap |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| SMA | 1.00 | 0.61 | 0.28 | -0.59 | -0.34 | 0.10 | 0.08 |
| EMA | 0.61 | 1.00 | 0.43 | -0.54 | -0.39 | 0.17 | 0.07 |
| Donchian | 0.28 | 0.43 | 1.00 | -0.59 | -0.42 | -0.01 | -0.07 |
| Bollinger | -0.59 | -0.54 | -0.59 | 1.00 | 0.53 | -0.18 | -0.04 |
| RSI | -0.34 | -0.39 | -0.42 | 0.53 | 1.00 | -0.15 | -0.06 |
| ORB | 0.10 | 0.17 | -0.01 | -0.18 | -0.15 | 1.00 | 0.06 |
| Gap | 0.08 | 0.07 | -0.07 | -0.04 | -0.06 | 0.06 | 1.00 |

Co-loss: share of row member's worst-decile days on which the column member also lost:

|  | SMA | EMA | Donchian | Bollinger | RSI | ORB | Gap |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| SMA | 100% | 93% | 83% | 5% | 9% | 57% | 29% |
| EMA | 91% | 100% | 84% | 3% | 7% | 65% | 32% |
| Donchian | 80% | 87% | 100% | 7% | 11% | 49% | 29% |
| Bollinger | 17% | 12% | 5% | 100% | 73% | 43% | 27% |
| RSI | 21% | 20% | 9% | 95% | 100% | 43% | 23% |
| ORB | 51% | 53% | 53% | 44% | 33% | 100% | 27% |
| Gap | 51% | 48% | 48% | 47% | 32% | 53% | 100% |

Rolling 126-session mean pairwise correlation: min -0.07, median -0.04, max -0.02.

## Bar-level positions of the 7 baselines (separate books)

| Measure | Value |
| --- | ---: |
| Bars with no member in the market | 7.0% |
| Bars with members on opposite sides | 72.4% |
| Margin a netted account would save (in-market bars) | 56.8% |
| Executions a netted account would save | 19.4% |
| Lowest portfolio P&L at the bars' adverse extremes (R$) | -28,607 |
| Sum of the members' own lowest P&L (R$, a conservative bound) | -35,961 |

The portfolio's lowest point is not the sum of the members' lowest points: they occur at different times.

Taxes, one taxpayer vs one per member (economic, development): combined R$ 0, standalone R$ 378. Standalone taxation pays at least as much (losses cannot offset across taxpayers), so separate-account executable runs taxed on their own are conservative (over-reserve R$ 378).

## Ensembles, walk-forward

| Procedure | Per month | 95% CI | % / month | Sharpe [95% CI] | Max DD % of 10k | After tax / month | Diff vs reference [CI] | Diff CI, block 5 / 21 | After-tax diff [CI] | Folds > 0 | Folds better |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Equal weight, 7 baselines | -70 | [-160, 23] | -0.70% | -1.05 [-2.36, 0.35] | 23.8% | -74 | - | - | - | 1/4 | - |
| Inverse volatility (training), 7 baselines | -53 | [-88, -17] | -0.53% | -2.07 [-3.46, -0.68] | 13.0% | -53 | 17 [-48, 86] | [-45, 81] / [-63, 87] | 22 [-42, 80] | 0/4 | 2/4 |
| Equal weight, per-window selections | 7 | [-55, 67] | 0.07% | 0.16 [-1.20, 1.56] | 6.6% | 3 | 77 [-41, 193] | [-35, 185] / [-48, 195] | 78 [-31, 178] | 3/4 | 3/4 |
| Equal weight, baselines with positive training Sharpe | -23 | [-85, 28] | -0.23% | -0.33 [-1.05, 0.54] | 10.6% | -23 | 47 [-91, 180] | [-82, 171] / [-72, 160] | 51 [-64, 148] | 0/4 | 3/4 |
| Half trend sleeve, half mean-reversion sleeve | -62 | [-139, 18] | -0.62% | -1.11 [-2.50, 0.32] | 20.9% | -66 | 8 [-17, 32] | [-14, 30] / [-14, 29] | 9 [-11, 29] | 1/4 | 3/4 |

Members (weights) fitted on the whole development period, frozen for 2025 onwards:

| Ensemble | Members |
| --- | --- |
| Equal weight, 7 baselines | moving_average_sw_9_lw_21_rr 5m (0.14), ema_sw_9_lw_21_rr 5m (0.14), donchian_w_20_buf_0_rr 5m (0.14), bollinger_w_20_k_2_rr 5m (0.14), rsi_w_14_lo_30_up_70_rr 5m (0.14), orb_rm_15_buf_0_me_1_sl_150_tp_150 5m (0.14), opening_gap_mg_300_me_1_sl_150_tp_150 5m (0.14) |
| Inverse volatility (training), 7 baselines | moving_average_sw_9_lw_21_rr 5m (0.04), ema_sw_9_lw_21_rr 5m (0.05), donchian_w_20_buf_0_rr 5m (0.04), bollinger_w_20_k_2_rr 5m (0.05), rsi_w_14_lo_30_up_70_rr 5m (0.08), orb_rm_15_buf_0_me_1_sl_150_tp_150 5m (0.31), opening_gap_mg_300_me_1_sl_150_tp_150 5m (0.43) |
| Equal weight, per-window selections | moving_average_sw_50_lw_200_rr 5m (0.14), ema_sw_20_lw_50_rs 5m (0.14), donchian_w_100_buf_20_rr 5m (0.14), bollinger_w_50_k_1p5_rr 5m (0.14), rsi_w_21_lo_40_up_60_rr 5m (0.14), orb_rm_5_buf_0_me_1_sl_150_tp_150 5m (0.14), opening_gap_mg_500_me_1_sl_150_tp_150 5m (0.14) |
| Equal weight, baselines with positive training Sharpe | none |
| Half trend sleeve, half mean-reversion sleeve | moving_average_sw_9_lw_21_rr 5m (0.12), ema_sw_9_lw_21_rr 5m (0.12), donchian_w_20_buf_0_rr 5m (0.12), orb_rm_15_buf_0_me_1_sl_150_tp_150 5m (0.12), bollinger_w_20_k_2_rr 5m (0.17), rsi_w_14_lo_30_up_70_rr 5m (0.17), opening_gap_mg_300_me_1_sl_150_tp_150 5m (0.17) |
