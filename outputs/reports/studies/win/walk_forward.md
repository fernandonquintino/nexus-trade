# Walk-forward evaluation (development 2022-2024)

Evidence label: **walk-forward out-of-sample (joined test folds 2023H1-2024H2)**. Expanding training windows from 2022-01-01; test folds:

| Fold | Training | Test |
| --- | --- | --- |
| 2023H1 | 2022-01-01 -> 2022-12-31 | 2023-01-01 -> 2023-06-30 |
| 2023H2 | 2022-01-01 -> 2023-06-30 | 2023-07-01 -> 2023-12-31 |
| 2024H1 | 2022-01-01 -> 2023-12-31 | 2024-01-01 -> 2024-06-30 |
| 2024H2 | 2022-01-01 -> 2024-06-30 | 2024-07-01 -> 2024-12-31 |

Fitted on each training window only: the plateau selection (minimum activity 5.6 trades per month), tercile edges and the regime gate, session-rule and suspension thresholds, the volatility-stop choice, ensemble members and weights. Nothing selected on the whole development period (the frozen candidates of `selection.json`, the in-sample stop/target grids) enters any fold.

Each procedure is compared with its reference on the same sessions (paired stationary block bootstrap: the same resampled sessions for both series; automatic block length, and 5 and 21 sessions). Per-family procedures are compared with the family's baseline; ensembles with the equal-weight ensemble. After-tax: the joined series is one continuous taxpayer (losses carried across folds); the after-tax difference resamples calendar months and recomputes the tax on every path.

**47 procedures** were evaluated (researcher degrees of freedom: the families of rules, features and grids were designed after seeing development and aggregate 2025-2026 results; the rules were written down before any of these numbers was computed).

## All procedures

| Procedure | Per month | 95% CI | % / month | Sharpe [95% CI] | Max DD % of 10k | After tax / month | Diff vs reference [CI] | Diff CI, block 5 / 21 | After-tax diff [CI] | Folds > 0 | Folds better |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| SMA: baseline | -129 | [-482, 220] | -1.29% | -0.52 [-1.94, 0.88] | 69.0% | -157 | - | - | - | 2/4 | - |
| SMA: selected | 46 | [-132, 224] | 0.46% | 0.35 [-0.99, 1.75] | 16.6% | 26 | 175 [-194, 564] | [-175, 552] / [-197, 569] | 183 [-193, 602] | 2/4 | 3/4 |
| SMA: gated | -97 | [-302, 93] | -0.97% | -0.67 [-2.10, 0.66] | 61.4% | -124 | 32 [-251, 322] | [-250, 314] / [-267, 333] | 32 [-234, 339] | 2/4 | 2/4 |
| SMA: session rule | -93 | [-375, 195] | -0.93% | -0.45 [-1.89, 0.90] | 47.9% | -110 | 36 [-167, 244] | [-163, 240] / [-159, 240] | 47 [-137, 236] | 1/4 | 2/4 |
| SMA: suspension | 37 | [-192, 266] | 0.37% | 0.23 [-1.17, 1.65] | 22.4% | 13 | 166 [-101, 444] | [-89, 435] / [-80, 437] | 170 [-94, 463] | 2/4 | 3/4 |
| SMA: vol stop | -174 | [-484, 126] | -1.74% | -0.77 [-2.12, 0.57] | 69.3% | -196 | -45 [-182, 80] | [-174, 77] / [-155, 49] | -39 [-174, 92] | 2/4 | 1/4 |
| EMA: baseline | -232 | [-547, 83] | -2.32% | -0.97 [-2.28, 0.36] | 68.5% | -240 | - | - | - | 1/4 | - |
| EMA: selected | -0 | [-149, 159] | -0.00% | -0.00 [-1.44, 1.43] | 19.8% | -13 | 232 [-53, 520] | [-29, 493] / [-17, 483] | 226 [-10, 493] | 1/4 | 3/4 |
| EMA: gated | -127 | [-383, 141] | -1.27% | -0.65 [-1.97, 0.73] | 68.5% | -156 | 105 [-84, 289] | [-63, 277] / [-79, 319] | 83 [-60, 308] | 2/4 | 1/4 |
| EMA: session rule | -264 | [-526, 1] | -2.64% | -1.26 [-2.56, 0.00] | 74.1% | -269 | -32 [-193, 138] | [-190, 129] / [-180, 124] | -29 [-183, 146] | 1/4 | 2/4 |
| EMA: suspension | -2 | [-185, 170] | -0.02% | -0.02 [-1.36, 1.27] | 17.8% | -11 | 230 [-42, 497] | [-23, 495] / [-36, 498] | 229 [0, 492] | 1/4 | 3/4 |
| EMA: vol stop | -245 | [-554, 60] | -2.45% | -1.08 [-2.39, 0.27] | 69.4% | -251 | -13 [-131, 103] | [-134, 98] / [-115, 75] | -11 [-121, 90] | 1/4 | 1/4 |
| Donchian: baseline | -33 | [-412, 345] | -0.33% | -0.12 [-1.51, 1.30] | 59.8% | -49 | - | - | - | 2/4 | - |
| Donchian: selected | -63 | [-386, 246] | -0.63% | -0.27 [-1.68, 1.08] | 61.4% | -72 | -30 [-383, 316] | [-396, 322] / [-383, 292] | -23 [-332, 281] | 2/4 | 3/4 |
| Donchian: gated | 24 | [-196, 243] | 0.24% | 0.14 [-1.10, 1.35] | 47.6% | -3 | 57 [-223, 334] | [-231, 349] / [-201, 297] | 46 [-133, 256] | 3/4 | 2/4 |
| Donchian: session rule | -49 | [-385, 291] | -0.49% | -0.20 [-1.63, 1.18] | 57.7% | -59 | -16 [-166, 153] | [-167, 141] / [-180, 132] | -10 [-145, 111] | 1/4 | 3/4 |
| Donchian: suspension | -33 | [-412, 345] | -0.33% | -0.12 [-1.51, 1.30] | 59.8% | -49 | 0 [0, 0] | [0, 0] / [0, 0] | 0 [0, 0] | 2/4 | 0/4 |
| Donchian: vol stop | -118 | [-456, 222] | -1.18% | -0.48 [-1.90, 0.91] | 70.5% | -125 | -85 [-257, 74] | [-277, 93] / [-266, 66] | -76 [-240, 62] | 1/4 | 2/4 |
| Bollinger: baseline | 31 | [-250, 304] | 0.31% | 0.15 [-1.19, 1.47] | 19.9% | 20 | - | - | - | 3/4 | - |
| Bollinger: selected | 107 | [-190, 399] | 1.07% | 0.48 [-0.84, 1.81] | 23.0% | 82 | 77 [-142, 290] | [-126, 283] / [-85, 230] | 62 [-87, 211] | 3/4 | 3/4 |
| Bollinger: gated | 2 | [-201, 196] | 0.02% | 0.01 [-1.34, 1.41] | 22.4% | -14 | -29 [-216, 162] | [-205, 141] / [-212, 131] | -34 [-165, 116] | 2/4 | 2/4 |
| Bollinger: session rule | 32 | [-249, 314] | 0.32% | 0.16 [-1.22, 1.56] | 27.3% | 21 | 1 [-76, 85] | [-77, 85] / [-73, 82] | 1 [-69, 67] | 3/4 | 2/4 |
| Bollinger: suspension | -19 | [-288, 249] | -0.19% | -0.09 [-1.45, 1.27] | 22.4% | -19 | -49 [-134, 37] | [-137, 26] / [-129, 16] | -39 [-99, -6] | 2/4 | 0/4 |
| Bollinger: vol stop | -22 | [-295, 250] | -0.22% | -0.11 [-1.49, 1.26] | 29.0% | -23 | -53 [-133, 31] | [-140, 28] / [-154, 33] | -44 [-126, 23] | 2/4 | 2/4 |
| RSI: baseline | -25 | [-211, 156] | -0.25% | -0.17 [-1.43, 1.16] | 19.0% | -28 | - | - | - | 1/4 | - |
| RSI: selected | -12 | [-250, 191] | -0.12% | -0.08 [-1.48, 1.29] | 23.7% | -28 | 12 [-178, 194] | [-169, 191] / [-162, 186] | -0 [-174, 182] | 1/4 | 2/4 |
| RSI: gated | -18 | [-115, 77] | -0.18% | -0.25 [-1.55, 1.08] | 12.0% | -22 | 6 [-146, 178] | [-143, 181] / [-139, 148] | 6 [-101, 138] | 1/4 | 3/4 |
| RSI: session rule | -53 | [-238, 124] | -0.53% | -0.37 [-1.61, 0.92] | 25.2% | -55 | -28 [-60, 3] | [-61, 5] / [-61, 7] | -27 [-57, 3] | 1/4 | 1/4 |
| RSI: suspension | -25 | [-211, 156] | -0.25% | -0.17 [-1.43, 1.16] | 19.0% | -28 | 0 [0, 0] | [0, 0] / [0, 0] | 0 [0, 0] | 1/4 | 0/4 |
| RSI: vol stop | -20 | [-210, 159] | -0.20% | -0.14 [-1.41, 1.18] | 18.8% | -23 | 5 [-5, 16] | [-3, 15] / [-1, 13] | 5 [-2, 12] | 1/4 | 2/4 |
| ORB: baseline | -79 | [-136, -20] | -0.79% | -1.96 [-3.45, -0.49] | 19.6% | -79 | - | - | - | 1/4 | - |
| ORB: selected | -25 | [-80, 33] | -0.25% | -0.61 [-2.00, 0.82] | 9.3% | -25 | 54 [-3, 110] | [-5, 110] / [-8, 113] | 54 [3, 105] | 2/4 | 3/4 |
| ORB: gated | -79 | [-122, -35] | -0.79% | -2.43 [-3.77, -1.05] | 20.5% | -80 | -1 [-36, 33] | [-37, 34] / [-38, 35] | -1 [-40, 41] | 0/4 | 1/4 |
| ORB: session rule | -79 | [-136, -20] | -0.79% | -1.96 [-3.45, -0.49] | 19.6% | -79 | 0 [0, 0] | [0, 0] / [0, 0] | 0 [0, 0] | 1/4 | 0/4 |
| ORB: suspension | -20 | [-46, 6] | -0.20% | -1.08 [-2.52, 0.31] | 5.0% | -20 | 59 [8, 108] | [7, 110] / [3, 114] | 59 [0, 119] | 1/4 | 3/4 |
| ORB: vol stop | 13 | [-292, 321] | 0.13% | 0.06 [-1.36, 1.41] | 56.6% | -11 | 91 [-204, 389] | [-210, 401] / [-229, 494] | 68 [-239, 368] | 1/4 | 2/4 |
| Gap: baseline | -24 | [-62, 15] | -0.24% | -0.87 [-2.25, 0.56] | 10.4% | -24 | - | - | - | 2/4 | - |
| Gap: selected | -3 | [-29, 22] | -0.03% | -0.16 [-1.60, 1.21] | 3.4% | -4 | 21 [-8, 49] | [-9, 50] / [-12, 55] | 20 [-11, 52] | 2/4 | 2/4 |
| Gap: gated | -3 | [-11, 4] | -0.03% | -0.46 [-1.55, 0.67] | 0.8% | -3 | 21 [-17, 57] | [-15, 56] / [-19, 61] | 21 [-14, 61] | 0/4 | 2/4 |
| Gap: session rule | -24 | [-62, 15] | -0.24% | -0.87 [-2.25, 0.56] | 10.4% | -24 | 0 [0, 0] | [0, 0] / [0, 0] | 0 [0, 0] | 2/4 | 0/4 |
| Gap: suspension | 0 | [-22, 23] | 0.00% | 0.02 [-1.37, 1.42] | 3.2% | -1 | 24 [-6, 54] | [-4, 53] / [-4, 56] | 23 [-4, 55] | 2/4 | 3/4 |
| Gap: vol stop | 130 | [-61, 339] | 1.30% | 0.88 [-0.47, 2.08] | 24.6% | 96 | 153 [-35, 358] | [-50, 350] / [-45, 347] | 120 [-41, 282] | 2/4 | 2/4 |
| Equal weight, 7 baselines | -70 | [-160, 23] | -0.70% | -1.05 [-2.36, 0.35] | 23.8% | -74 | - | - | - | 1/4 | - |
| Inverse volatility (training), 7 baselines | -53 | [-88, -17] | -0.53% | -2.07 [-3.46, -0.68] | 13.0% | -53 | 17 [-48, 86] | [-45, 81] / [-63, 87] | 22 [-42, 80] | 0/4 | 2/4 |
| Equal weight, per-window selections | 7 | [-55, 67] | 0.07% | 0.16 [-1.20, 1.56] | 6.6% | 3 | 77 [-41, 193] | [-35, 185] / [-48, 195] | 78 [-31, 178] | 3/4 | 3/4 |
| Equal weight, baselines with positive training Sharpe | -23 | [-85, 28] | -0.23% | -0.33 [-1.05, 0.54] | 10.6% | -23 | 47 [-91, 180] | [-82, 171] / [-72, 160] | 51 [-64, 148] | 0/4 | 3/4 |
| Half trend sleeve, half mean-reversion sleeve | -62 | [-139, 18] | -0.62% | -1.11 [-2.50, 0.32] | 20.9% | -66 | 8 [-17, 32] | [-14, 30] / [-14, 29] | 9 [-11, 29] | 1/4 | 3/4 |

## Per fold (net per month, R$)

| Procedure | 2023H1 | 2023H2 | 2024H1 | 2024H2 |
| --- | ---: | ---: | ---: | ---: |
| SMA: baseline | 139 | 192 | -267 | -569 |
| SMA: selected | 63 | 265 | -109 | -34 |
| SMA: gated | 140 | 192 | -624 | -94 |
| SMA: session rule | -80 | 116 | -217 | -189 |
| SMA: suspension | 93 | 271 | -151 | -65 |
| SMA: vol stop | 72 | 27 | -291 | -495 |
| EMA: baseline | -400 | 556 | -377 | -695 |
| EMA: selected | -201 | 440 | -126 | -112 |
| EMA: gated | 43 | 556 | -377 | -714 |
| EMA: session rule | -478 | 270 | -359 | -483 |
| EMA: suspension | -215 | 382 | -177 | 0 |
| EMA: vol stop | -410 | 451 | -274 | -737 |
| Donchian: baseline | -185 | 130 | -432 | 345 |
| Donchian: selected | -376 | 157 | -411 | 369 |
| Donchian: gated | 46 | 130 | -332 | 246 |
| Donchian: session rule | -36 | -165 | -366 | 362 |
| Donchian: suspension | -185 | 130 | -432 | 345 |
| Donchian: vol stop | -95 | -318 | -439 | 369 |
| Bollinger: baseline | 124 | -145 | 87 | 57 |
| Bollinger: selected | 429 | -243 | 138 | 105 |
| Bollinger: gated | -17 | 109 | 115 | -195 |
| Bollinger: session rule | 139 | -104 | 42 | 50 |
| Bollinger: suspension | -75 | -145 | 87 | 57 |
| Bollinger: vol stop | -153 | -93 | 70 | 84 |
| RSI: baseline | 57 | -94 | -45 | -17 |
| RSI: selected | 271 | -147 | -7 | -163 |
| RSI: gated | 75 | -148 | 0 | 0 |
| RSI: session rule | 10 | -135 | -80 | -6 |
| RSI: suspension | 57 | -94 | -45 | -17 |
| RSI: vol stop | 57 | -94 | -42 | -0 |
| ORB: baseline | -72 | 20 | -134 | -127 |
| ORB: selected | -103 | 41 | 10 | -46 |
| ORB: gated | -49 | -6 | -134 | -127 |
| ORB: session rule | -72 | 20 | -134 | -127 |
| ORB: suspension | -39 | -2 | 0 | -37 |
| ORB: vol stop | -5 | -59 | -198 | 307 |
| Gap: baseline | -58 | -97 | 27 | 32 |
| Gap: selected | 11 | -26 | -9 | 11 |
| Gap: gated | -0 | -12 | 0 | 0 |
| Gap: session rule | -58 | -97 | 27 | 32 |
| Gap: suspension | -50 | 0 | 33 | 18 |
| Gap: vol stop | -63 | 189 | 406 | -11 |
| Equal weight, 7 baselines | -56 | 80 | -163 | -139 |
| Inverse volatility (training), 7 baselines | -57 | -13 | -76 | -66 |
| Equal weight, per-window selections | 13 | 70 | -73 | 19 |
| Equal weight, baselines with positive training Sharpe | 0 | -94 | 0 | 0 |
| Half trend sleeve, half mean-reversion sleeve | -44 | 56 | -140 | -119 |

## Fits per fold (selection)

| Family | 2023H1 | 2023H2 | 2024H1 | 2024H2 | Full development (frozen) |
| --- | --- | --- | --- | --- | --- |
| SMA | `moving_average_sw_50_lw_200_rr 5m` | `moving_average_sw_50_lw_200_rr 5m` | `moving_average_sw_50_lw_200_rr 5m` | `moving_average_sw_50_lw_200_rr 5m` | `moving_average_sw_50_lw_200_rr 5m` |
| EMA | `ema_sw_20_lw_50_rs 5m` | `ema_sw_9_lw_21_rs 5m` | `ema_sw_20_lw_50_rs 5m` | `ema_sw_20_lw_50_rs 5m` | `ema_sw_20_lw_50_rs 5m` |
| Donchian | `donchian_w_100_buf_10_rr 5m` | `donchian_w_100_buf_5_rr 5m` | `donchian_w_100_buf_5_rr 5m` | `donchian_w_100_buf_0_rr 5m` | `donchian_w_100_buf_20_rr 5m` |
| Bollinger | `bollinger_w_50_k_1p5_rr 5m` | `bollinger_w_50_k_1p5_rr 5m` | `bollinger_w_50_k_1p5_rr 5m` | `bollinger_w_50_k_1p5_rr 5m` | `bollinger_w_50_k_1p5_rr 5m` |
| RSI | `rsi_w_21_lo_40_up_60_rr 5m` | `rsi_w_21_lo_40_up_60_rr 5m` | `rsi_w_21_lo_30_up_70_rr 5m` | `rsi_w_21_lo_30_up_70_rr 5m` | `rsi_w_21_lo_40_up_60_rr 5m` |
| ORB | `orb_rm_5_buf_0_me_1_sl_150_tp_150 5m` | `orb_rm_5_buf_0_me_1_sl_150_tp_150 5m` | `orb_rm_5_buf_0_me_1_sl_150_tp_150 5m` | `orb_rm_5_buf_0_me_1_sl_150_tp_150 5m` | `orb_rm_5_buf_0_me_1_sl_150_tp_150 5m` |
| Gap | `opening_gap_mg_500_me_1_sl_150_tp_150 5m` | `opening_gap_mg_500_me_1_sl_150_tp_150 5m` | `opening_gap_mg_500_me_1_sl_150_tp_150 5m` | `opening_gap_mg_500_me_1_sl_150_tp_150 5m` | `opening_gap_mg_500_me_1_sl_150_tp_150 5m` |

![ensembles walk-forward](figures/wf_ensembles.png)

![baselines walk-forward](figures/wf_baselines.png)
