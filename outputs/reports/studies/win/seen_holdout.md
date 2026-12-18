# Seen holdout: 2025-01-01 to 2026-12-16

Evidence label: **seen holdout (2025-01-01 to 2026-12-16; not a clean test)**. The aggregate 2025-2026 results of the 7 baselines and of the 14 frozen candidates were viewed on 2026-12-18, before the refinements were designed. A positive result here is consistent with a refinement but is not independent confirmation. Only the original frozen selection had a clean holdout.

Refinements frozen in `refinements.json` (SHA-256 `719702e356c54c3c...`, commit da0e9a0130246a7e87086f77d91a858f078a94ba 2026-12-18T02:19:20-03:00) before this page was computed; this run checked that the file is committed unchanged.

## Frozen procedures: development (in-sample fit) vs seen holdout, per month

Hypothetical (unconstrained) results, one contract; each period taxed on its own from zero balances.

| Procedure (frozen) | Dev / month | Holdout / month | Holdout 95% CI | Dev % | Holdout % | Dev Sharpe | Holdout Sharpe | Dev after tax | Holdout after tax | Holdout diff vs reference [CI] |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| SMA: baseline | -228 | 66 | [-499, 607] | -2.28% | 0.66% | -0.79 | 0.17 | -228 | 32 | - |
| SMA: selected | 101 | 86 | [-175, 363] | 1.01% | 0.86% | 0.69 | 0.44 | 74 | 57 | 19 [-567, 644] |
| SMA: gated | 80 | -112 | [-463, 234] | 0.80% | -1.12% | 0.54 | -0.46 | 50 | -124 | -178 [-620, 262] |
| SMA: session rule | -50 | 244 | [-155, 633] | -0.50% | 2.44% | -0.25 | 0.88 | -53 | 191 | 178 [-190, 545] |
| SMA: suspension | -45 | -99 | [-520, 323] | -0.45% | -0.99% | -0.23 | -0.34 | -47 | -112 | -166 [-519, 214] |
| SMA: vol stop | -201 | 14 | [-529, 553] | -2.01% | 0.14% | -0.71 | 0.04 | -201 | -17 | -53 [-164, 48] |
| EMA: baseline | -291 | -45 | [-570, 497] | -2.91% | -0.45% | -1.06 | -0.12 | -293 | -50 | - |
| EMA: selected | -47 | -112 | [-281, 66] | -0.47% | -1.12% | -0.46 | -0.87 | -47 | -112 | -66 [-593, 426] |
| EMA: gated | 113 | -112 | [-436, 196] | 1.13% | -1.12% | 0.74 | -0.46 | 88 | -116 | -67 [-479, 309] |
| EMA: session rule | -129 | 79 | [-356, 536] | -1.29% | 0.79% | -0.61 | 0.25 | -132 | 57 | 124 [-146, 372] |
| EMA: suspension | -47 | -156 | [-569, 265] | -0.47% | -1.56% | -0.31 | -0.56 | -47 | -159 | -111 [-426, 220] |
| EMA: vol stop | -231 | 139 | [-281, 555] | -2.31% | 1.39% | -0.90 | 0.43 | -231 | 106 | 185 [-93, 442] |
| Donchian: baseline | -127 | 56 | [-567, 649] | -1.27% | 0.56% | -0.42 | 0.13 | -127 | 32 | - |
| Donchian: selected | 38 | -173 | [-650, 326] | 0.38% | -1.73% | 0.15 | -0.45 | 22 | -182 | -229 [-774, 339] |
| Donchian: gated | 91 | 71 | [-308, 437] | 0.91% | 0.71% | 0.50 | 0.27 | 73 | 43 | 16 [-441, 462] |
| Donchian: session rule | -16 | 17 | [-550, 564] | -0.16% | 0.17% | -0.06 | 0.04 | -21 | -9 | -39 [-235, 162] |
| Donchian: suspension | -127 | 56 | [-567, 649] | -1.27% | 0.56% | -0.42 | 0.13 | -127 | 32 | 0 [0, 0] |
| Donchian: vol stop | -88 | 147 | [-441, 725] | -0.88% | 1.47% | -0.30 | 0.36 | -91 | 109 | 91 [-84, 268] |
| Bollinger: baseline | -30 | -574 | [-1,058, -71] | -0.30% | -5.74% | -0.13 | -1.69 | -34 | -574 | - |
| Bollinger: selected | 95 | -278 | [-796, 245] | 0.95% | -2.78% | 0.37 | -0.77 | 74 | -279 | 296 [-91, 694] |
| Bollinger: gated | 92 | -427 | [-850, -29] | 0.92% | -4.27% | 0.47 | -1.49 | 63 | -427 | 147 [-91, 382] |
| Bollinger: session rule | 17 | -435 | [-878, 11] | 0.17% | -4.35% | 0.08 | -1.43 | 11 | -435 | 139 [-61, 341] |
| Bollinger: suspension | -30 | -574 | [-1,058, -71] | -0.30% | -5.74% | -0.13 | -1.69 | -34 | -574 | 0 [0, 0] |
| Bollinger: vol stop | -6 | -707 | [-1,151, -304] | -0.06% | -7.07% | -0.03 | -2.05 | -9 | -707 | -133 [-373, 66] |
| RSI: baseline | -17 | -91 | [-480, 270] | -0.17% | -0.91% | -0.11 | -0.34 | -19 | -91 | - |
| RSI: selected | 107 | -105 | [-484, 269] | 1.07% | -1.05% | 0.53 | -0.40 | 80 | -106 | -14 [-347, 318] |
| RSI: gated | 52 | 192 | [-0, 385] | 0.52% | 1.92% | 0.52 | 1.39 | 40 | 153 | 283 [-17, 611] |
| RSI: session rule | -10 | -60 | [-432, 294] | -0.10% | -0.60% | -0.06 | -0.23 | -17 | -60 | 31 [-15, 83] |
| RSI: suspension | -17 | -91 | [-480, 270] | -0.17% | -0.91% | -0.11 | -0.34 | -19 | -91 | 0 [0, 0] |
| RSI: vol stop | -8 | -93 | [-475, 265] | -0.08% | -0.93% | -0.05 | -0.35 | -10 | -93 | -2 [-67, 63] |
| ORB: baseline | -67 | -73 | [-128, -19] | -0.67% | -0.73% | -1.67 | -1.83 | -69 | -74 | - |
| ORB: selected | -17 | -55 | [-112, -1] | -0.17% | -0.55% | -0.43 | -1.37 | -22 | -57 | 18 [-43, 77] |
| ORB: gated | -67 | -73 | [-128, -19] | -0.67% | -0.73% | -1.67 | -1.83 | -69 | -74 | 0 [0, 0] |
| ORB: session rule | -67 | -73 | [-128, -19] | -0.67% | -0.73% | -1.67 | -1.83 | -69 | -74 | 0 [0, 0] |
| ORB: suspension | -6 | -9 | [-42, 23] | -0.06% | -0.09% | -0.28 | -0.41 | -8 | -11 | 64 [16, 113] |
| ORB: vol stop | 5 | 43 | [-372, 476] | 0.05% | 0.43% | 0.02 | 0.15 | 4 | 6 | 116 [-302, 549] |
| Gap: baseline | -23 | -203 | [-408, -83] | -0.23% | -2.03% | -0.79 | -1.59 | -23 | -204 | - |
| Gap: selected | -9 | -181 | [-380, -66] | -0.09% | -1.81% | -0.40 | -1.43 | -9 | -181 | 23 [-2, 48] |
| Gap: gated | -1 | -21 | [-36, -6] | -0.01% | -0.21% | -0.25 | -2.11 | -1 | -21 | 182 [64, 387] |
| Gap: session rule | -23 | -203 | [-408, -83] | -0.23% | -2.03% | -0.79 | -1.59 | -23 | -204 | 0 [0, 0] |
| Gap: suspension | 2 | -7 | [-17, 4] | 0.02% | -0.07% | 0.12 | -0.65 | 1 | -7 | 197 [78, 402] |
| Gap: vol stop | 206 | -49 | [-435, 331] | 2.06% | -0.49% | 1.15 | -0.18 | 159 | -73 | 154 [-131, 466] |
| Equal weight, 7 baselines | -112 | -124 | [-270, 26] | -1.12% | -1.24% | -1.49 | -1.21 | -112 | -125 | - |
| Inverse volatility (training), 7 baselines | -62 | -144 | [-250, -68] | -0.62% | -1.44% | -2.21 | -2.19 | -62 | -144 | -21 [-130, 87] |
| Equal weight, per-window selections | 38 | -117 | [-217, -17] | 0.38% | -1.17% | 0.75 | -1.69 | 30 | -117 | 7 [-195, 203] |
| Equal weight, baselines with positive training Sharpe | 0 | 0 | [0, 0] | 0.00% | 0.00% | n/a | n/a | 0 | 0 | 124 [-26, 270] |
| Half trend sleeve, half mean-reversion sleeve | -101 | -144 | [-266, -19] | -1.01% | -1.44% | -1.63 | -1.67 | -101 | -145 | -21 [-62, 22] |

![development vs holdout](figures/hold_baselines.png)

## Original frozen candidates (selection.json), hypothetical

The same configurations as the margin-constrained table of the original study, now without the margin truncation.

| Configuration | Bars | Dev / month | Holdout / month | Holdout 95% CI | Dev Sharpe | Holdout Sharpe | Holdout after tax |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `moving_average_sw_50_lw_200_rr` | 5m | 101 | 86 | [-175, 363] | 0.69 | 0.44 | 57 |
| `rsi_w_21_lo_40_up_60_rr` | 5m | 107 | -105 | [-484, 269] | 0.53 | -0.40 | -106 |
| `bollinger_w_50_k_2_rr` | 5m | 53 | -113 | [-587, 343] | 0.22 | -0.33 | -120 |
| `donchian_w_100_buf_20_rr` | 5m | 38 | -173 | [-650, 326] | 0.15 | -0.45 | -182 |
| `moving_average_sw_50_lw_200_rs` | 1m | -81 | -6 | [-284, 264] | -0.53 | -0.03 | -17 |
| `orb_rm_5_buf_5_me_1_sl_150_tp_150` | 1m | -15 | -29 | [-74, 15] | -0.38 | -0.90 | -30 |
| `opening_gap_mg_500_me_1_sl_150_tp_150` | 5m | -9 | -181 | [-380, -66] | -0.40 | -1.43 | -181 |
| `ema_sw_20_lw_50_rs` | 5m | -47 | -112 | [-281, 66] | -0.46 | -0.87 | -112 |
| `donchian_w_100_buf_20_rr` | 1m | -109 | -90 | [-710, 535] | -0.35 | -0.20 | -95 |
| `rsi_w_21_lo_30_up_70_rr` | 1m | -150 | -199 | [-486, 83] | -0.99 | -0.83 | -199 |
| `orb_rm_5_buf_0_me_1_sl_150_tp_150` | 5m | -17 | -55 | [-112, -1] | -0.43 | -1.37 | -57 |
| `bollinger_w_50_k_3_rr` | 1m | -118 | -328 | [-728, 70] | -0.67 | -1.16 | -328 |
| `ema_sw_20_lw_50_rr` | 1m | -481 | -188 | [-737, 361] | -1.57 | -0.46 | -188 |
| `opening_gap_mg_100_me_1_sl_150_tp_150` | 1m | -74 | -71 | [-110, -28] | -2.06 | -2.50 | -71 |

## Walk-forward continued through 2025-2026

Folds 2025H1-2026H2, every procedure refit on all sessions before each fold (training includes the development period and earlier holdout folds). The 2026H2 fold ends on 2026-12-16.

| Procedure | Per month | 95% CI | % / month | Sharpe [95% CI] | Max DD % of 10k | After tax / month | Diff vs reference [CI] | Diff CI, block 5 / 21 | After-tax diff [CI] | Folds > 0 | Folds better |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| SMA: baseline | 66 | [-499, 607] | 0.66% | 0.17 [-1.30, 1.62] | 49.4% | 32 | - | - | - | 3/4 | - |
| SMA: selected | 132 | [-149, 407] | 1.32% | 0.65 [-0.76, 1.93] | 26.5% | 94 | 65 [-523, 673] | [-541, 677] / [-519, 680] | 61 [-381, 528] | 3/4 | 1/4 |
| SMA: gated | -43 | [-403, 298] | -0.43% | -0.18 [-1.57, 1.24] | 44.3% | -55 | -109 [-539, 358] | [-567, 341] / [-544, 361] | -87 [-428, 281] | 2/4 | 1/4 |
| SMA: session rule | 217 | [-251, 677] | 2.17% | 0.69 [-0.81, 2.12] | 45.4% | 169 | 150 [-131, 426] | [-91, 399] / [-52, 357] | 136 [-76, 365] | 3/4 | 3/4 |
| SMA: suspension | -99 | [-520, 323] | -0.99% | -0.34 [-1.69, 1.19] | 58.5% | -112 | -166 [-519, 214] | [-542, 203] / [-482, 176] | -144 [-440, 173] | 0/4 | 1/4 |
| SMA: vol stop | 50 | [-494, 593] | 0.50% | 0.13 [-1.29, 1.56] | 48.3% | 17 | -16 [-76, 41] | [-76, 40] / [-74, 44] | -15 [-55, 29] | 3/4 | 2/4 |
| EMA: baseline | -45 | [-570, 497] | -0.45% | -0.12 [-1.56, 1.36] | 45.2% | -50 | - | - | - | 2/4 | - |
| EMA: selected | -112 | [-281, 66] | -1.12% | -0.87 [-2.35, 0.45] | 32.2% | -112 | -66 [-593, 426] | [-538, 381] / [-481, 331] | -62 [-429, 332] | 0/4 | 2/4 |
| EMA: gated | 61 | [-268, 390] | 0.61% | 0.24 [-1.05, 1.57] | 36.3% | 48 | 106 [-261, 468] | [-219, 445] / [-146, 361] | 98 [-135, 341] | 2/4 | 4/4 |
| EMA: session rule | 79 | [-356, 536] | 0.79% | 0.25 [-1.21, 1.67] | 33.8% | 57 | 124 [-146, 372] | [-104, 351] / [-58, 295] | 106 [-66, 300] | 3/4 | 3/4 |
| EMA: suspension | -156 | [-569, 265] | -1.56% | -0.56 [-2.02, 0.95] | 46.9% | -159 | -111 [-426, 220] | [-441, 213] / [-416, 213] | -109 [-411, 239] | 0/4 | 2/4 |
| EMA: vol stop | 139 | [-281, 555] | 1.39% | 0.43 [-0.87, 1.76] | 33.5% | 106 | 185 [-93, 442] | [-87, 445] / [-55, 428] | 156 [-45, 412] | 2/4 | 4/4 |
| Donchian: baseline | 56 | [-567, 649] | 0.56% | 0.13 [-1.32, 1.48] | 60.4% | 32 | - | - | - | 3/4 | - |
| Donchian: selected | -87 | [-598, 425] | -0.87% | -0.22 [-1.50, 1.06] | 71.3% | -119 | -143 [-669, 429] | [-649, 341] / [-670, 375] | -151 [-544, 258] | 2/4 | 2/4 |
| Donchian: gated | 97 | [-233, 443] | 0.97% | 0.39 [-0.96, 1.81] | 45.6% | 69 | 42 [-435, 529] | [-392, 473] / [-382, 435] | 37 [-273, 381] | 2/4 | 3/4 |
| Donchian: session rule | 47 | [-481, 586] | 0.47% | 0.12 [-1.29, 1.51] | 60.5% | 26 | -9 [-269, 240] | [-248, 220] / [-198, 183] | -6 [-158, 157] | 2/4 | 2/4 |
| Donchian: suspension | 56 | [-567, 649] | 0.56% | 0.13 [-1.32, 1.48] | 60.4% | 32 | 0 [0, 0] | [0, 0] / [0, 0] | 0 [0, 0] | 3/4 | 0/4 |
| Donchian: vol stop | 103 | [-494, 678] | 1.03% | 0.25 [-1.21, 1.63] | 70.8% | 73 | 47 [-115, 205] | [-114, 202] / [-110, 210] | 41 [-98, 180] | 3/4 | 3/4 |
| Bollinger: baseline | -574 | [-1,058, -71] | -5.74% | -1.69 [-3.03, -0.21] | 147.3% | -574 | - | - | - | 0/4 | - |
| Bollinger: selected | -164 | [-656, 343] | -1.64% | -0.45 [-1.77, 0.97] | 85.9% | -166 | 410 [-64, 909] | [-38, 835] / [-72, 911] | 408 [-24, 875] | 2/4 | 4/4 |
| Bollinger: gated | -279 | [-633, 56] | -2.79% | -1.18 [-2.46, 0.25] | 73.7% | -279 | 295 [-51, 643] | [-29, 631] / [-8, 641] | 295 [28, 575] | 0/4 | 4/4 |
| Bollinger: session rule | -435 | [-878, 11] | -4.35% | -1.43 [-2.86, 0.04] | 115.9% | -435 | 139 [-61, 341] | [-60, 351] / [-29, 304] | 139 [7, 271] | 0/4 | 4/4 |
| Bollinger: suspension | -574 | [-1,058, -71] | -5.74% | -1.69 [-3.03, -0.21] | 147.3% | -574 | 0 [0, 0] | [0, 0] / [0, 0] | 0 [0, 0] | 0/4 | 0/4 |
| Bollinger: vol stop | -676 | [-1,156, -199] | -6.76% | -1.94 [-3.18, -0.62] | 171.0% | -676 | -102 [-280, 50] | [-277, 50] / [-252, 25] | -102 [-237, 26] | 0/4 | 1/4 |
| RSI: baseline | -91 | [-480, 270] | -0.91% | -0.34 [-1.71, 1.07] | 73.5% | -91 | - | - | - | 1/4 | - |
| RSI: selected | -105 | [-484, 269] | -1.05% | -0.40 [-1.76, 1.08] | 53.7% | -106 | -14 [-347, 318] | [-364, 358] / [-396, 370] | -15 [-379, 318] | 0/4 | 3/4 |
| RSI: gated | 116 | [-105, 321] | 1.16% | 0.80 [-0.63, 2.47] | 23.2% | 92 | 207 [-100, 537] | [-133, 550] / [-96, 503] | 183 [-81, 463] | 2/4 | 3/4 |
| RSI: session rule | -60 | [-432, 294] | -0.60% | -0.23 [-1.58, 1.23] | 67.5% | -60 | 31 [-15, 83] | [-14, 83] / [-6, 71] | 31 [-15, 81] | 1/4 | 3/4 |
| RSI: suspension | -91 | [-480, 270] | -0.91% | -0.34 [-1.71, 1.07] | 73.5% | -91 | 0 [0, 0] | [0, 0] / [0, 0] | 0 [0, 0] | 1/4 | 0/4 |
| RSI: vol stop | -41 | [-400, 303] | -0.41% | -0.16 [-1.56, 1.26] | 62.9% | -41 | 50 [-28, 130] | [-34, 139] / [-20, 120] | 50 [-25, 121] | 1/4 | 3/4 |
| ORB: baseline | -73 | [-128, -19] | -0.73% | -1.83 [-3.25, -0.48] | 18.8% | -74 | - | - | - | 1/4 | - |
| ORB: selected | -55 | [-112, -1] | -0.55% | -1.37 [-2.83, -0.03] | 17.3% | -57 | 18 [-43, 77] | [-46, 84] / [-46, 84] | 16 [-43, 74] | 1/4 | 2/4 |
| ORB: gated | -73 | [-128, -19] | -0.73% | -1.83 [-3.25, -0.48] | 18.8% | -74 | 0 [0, 0] | [0, 0] / [0, 0] | 0 [0, 0] | 1/4 | 0/4 |
| ORB: session rule | -73 | [-128, -19] | -0.73% | -1.83 [-3.25, -0.48] | 18.8% | -74 | 0 [0, 0] | [0, 0] / [0, 0] | 0 [0, 0] | 1/4 | 0/4 |
| ORB: suspension | -9 | [-42, 23] | -0.09% | -0.41 [-1.77, 1.00] | 5.4% | -11 | 64 [16, 113] | [14, 114] / [8, 120] | 62 [12, 116] | 3/4 | 3/4 |
| ORB: vol stop | 143 | [-370, 690] | 1.43% | 0.45 [-1.24, 1.99] | 71.7% | 107 | 216 [-292, 770] | [-296, 769] / [-346, 837] | 180 [-376, 646] | 3/4 | 3/4 |
| Gap: baseline | -203 | [-408, -83] | -2.03% | -1.59 [-4.99, -1.34] | 48.6% | -204 | - | - | - | 0/4 | - |
| Gap: selected | -191 | [-392, -74] | -1.91% | -1.50 [-5.25, -1.30] | 44.4% | -191 | 13 [-10, 36] | [-12, 37] / [-9, 37] | 13 [-13, 38] | 0/4 | 1/4 |
| Gap: gated | -7 | [-16, 1] | -0.07% | -1.25 [-2.35, 0.21] | 1.6% | -7 | 196 [77, 399] | [67, 399] / [61, 417] | 197 [69, 410] | 0/4 | 4/4 |
| Gap: session rule | -203 | [-408, -83] | -2.03% | -1.59 [-4.99, -1.34] | 48.6% | -204 | 0 [0, 0] | [0, 0] / [0, 0] | 0 [0, 0] | 0/4 | 0/4 |
| Gap: suspension | -7 | [-17, 4] | -0.07% | -0.65 [-1.74, 0.38] | 2.3% | -7 | 197 [78, 402] | [70, 401] / [59, 418] | 197 [68, 409] | 0/4 | 4/4 |
| Gap: vol stop | 207 | [-280, 671] | 2.07% | 0.61 [-0.81, 1.98] | 50.6% | 145 | 410 [-20, 851] | [-40, 892] / [-39, 890] | 349 [-16, 756] | 2/4 | 3/4 |
| Equal weight, 7 baselines | -124 | [-270, 26] | -1.24% | -1.21 [-2.57, 0.28] | 32.7% | -125 | - | - | - | 0/4 | - |
| Inverse volatility (training), 7 baselines | -147 | [-256, -70] | -1.47% | -2.19 [-4.21, -1.60] | 34.6% | -147 | -24 [-134, 83] | [-122, 71] / [-127, 70] | -23 [-101, 55] | 0/4 | 3/4 |
| Equal weight, per-window selections | -83 | [-179, 12] | -0.83% | -1.23 [-2.59, 0.18] | 21.0% | -83 | 40 [-164, 236] | [-147, 227] / [-143, 217] | 42 [-138, 212] | 1/4 | 3/4 |
| Equal weight, baselines with positive training Sharpe | 0 | [0, 0] | 0.00% | n/a [n/a, n/a] | 0.0% | 0 | 124 [-26, 270] | [-14, 262] / [-4, 248] | 125 [10, 244] | 0/4 | 4/4 |
| Half trend sleeve, half mean-reversion sleeve | -144 | [-266, -19] | -1.44% | -1.67 [-3.01, -0.22] | 35.9% | -145 | -21 [-62, 22] | [-58, 15] / [-50, 7] | -20 [-45, 7] | 0/4 | 0/4 |

Per fold (net per month, R$):

| Procedure | 2025H1 | 2025H2 | 2026H1 | 2026H2 |
| --- | ---: | ---: | ---: | ---: |
| SMA: baseline | 143 | 226 | -391 | 289 |
| SMA: selected | 92 | -102 | 494 | 52 |
| SMA: gated | -43 | -265 | 73 | 79 |
| SMA: session rule | 29 | 489 | -322 | 677 |
| SMA: suspension | -101 | -9 | -137 | -156 |
| SMA: vol stop | 31 | 310 | -371 | 224 |
| EMA: baseline | -411 | -140 | 176 | 208 |
| EMA: selected | -235 | -108 | -50 | -51 |
| EMA: gated | -358 | -73 | 292 | 403 |
| EMA: session rule | -240 | 113 | 103 | 349 |
| EMA: suspension | -76 | -82 | -335 | -134 |
| EMA: vol stop | -182 | -64 | 421 | 402 |
| Donchian: baseline | 174 | -385 | 106 | 362 |
| Donchian: selected | -250 | 31 | 471 | -628 |
| Donchian: gated | 245 | -53 | -368 | 594 |
| Donchian: session rule | 271 | -204 | -137 | 280 |
| Donchian: suspension | 174 | -385 | 106 | 362 |
| Donchian: vol stop | 318 | -598 | 114 | 633 |
| Bollinger: baseline | -431 | -262 | -643 | -992 |
| Bollinger: selected | 32 | -196 | -642 | 165 |
| Bollinger: gated | -156 | -206 | -374 | -388 |
| Bollinger: session rule | -345 | -104 | -635 | -684 |
| Bollinger: suspension | -431 | -262 | -643 | -992 |
| Bollinger: vol stop | -371 | -497 | -710 | -1,155 |
| RSI: baseline | -192 | -420 | -380 | 675 |
| RSI: selected | -60 | -91 | -23 | -254 |
| RSI: gated | 111 | 0 | -67 | 438 |
| RSI: session rule | -168 | -426 | -338 | 743 |
| RSI: suspension | -192 | -420 | -380 | 675 |
| RSI: vol stop | -179 | -320 | -268 | 644 |
| ORB: baseline | -57 | 14 | -47 | -212 |
| ORB: selected | 21 | -6 | -47 | -196 |
| ORB: gated | -57 | 14 | -47 | -212 |
| ORB: session rule | -57 | 14 | -47 | -212 |
| ORB: suspension | 8 | 7 | 7 | -63 |
| ORB: vol stop | 581 | -281 | 75 | 223 |
| Gap: baseline | -35 | -23 | -161 | -619 |
| Gap: selected | -46 | -34 | -161 | -543 |
| Gap: gated | -5 | 0 | -22 | 0 |
| Gap: session rule | -35 | -23 | -161 | -619 |
| Gap: suspension | -9 | -11 | -5 | 0 |
| Gap: vol stop | -138 | -18 | 882 | 107 |
| Equal weight, 7 baselines | -116 | -142 | -191 | -41 |
| Inverse volatility (training), 7 baselines | -76 | -63 | -151 | -311 |
| Equal weight, per-window selections | -64 | -72 | 6 | -208 |
| Equal weight, baselines with positive training Sharpe | 0 | 0 | 0 | 0 |
| Half trend sleeve, half mean-reversion sleeve | -129 | -153 | -217 | -75 |

![holdout cumulative](figures/hold_cumulative.png)

## Executable with R$ 10,000 (engine, margin on)

One account per configuration, R$ 10,000, one contract, R$ 155 margin checked at each entry; 'after tax' runs pay IRRF and DARF from cash during the run, before later margin checks (DARFs due after the period end are not deducted; the year-end IRRF refund is never cash). Development runs are in-sample; holdout runs are the seen holdout. Each period starts from R$ 10,000 and zero tax balances.

### development

| Family | Variant | Tax | Configuration | Net (R$) | Per month | Taxes paid | Trades | Entries refused (margin) | First refusal | Equity <= 0 | Min equity |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| SMA | baseline | after | `moving_average_sw_9_lw_21_rr` | -8,705 | -244 | 571 | 4040 | 0 | never | never | 1,128 |
| SMA | baseline | before | `moving_average_sw_9_lw_21_rr` | -8,134 | -228 | 0 | 4040 | 0 | never | never | 1,698 |
| SMA | frozen candidate | after | `moving_average_sw_50_lw_200_rr` | 2,604 | 73 | 1,016 | 448 | 0 | never | never | 8,782 |
| SMA | frozen candidate | before | `moving_average_sw_50_lw_200_rr` | 3,620 | 101 | 0 | 448 | 0 | never | never | 8,845 |
| SMA | selected | after | `moving_average_sw_50_lw_200_rr` | 2,604 | 73 | 1,016 | 448 | 0 | never | never | 8,782 |
| SMA | session rule | after | `moving_average_sw_9_lw_21_rr_dll_50` | -2,215 | -62 | 432 | 2097 | 0 | never | never | 7,511 |
| SMA | vol stop | after | `moving_average_sw_9_lw_21_rr_srk_0p5_trm_2` | -7,747 | -217 | 574 | 4040 | 0 | never | never | 2,086 |
| SMA | gated | after | `moving_average_sw_9_lw_21_rr` | 1,722 | 48 | 1,121 | 1316 | 0 | never | never | 9,105 |
| SMA | suspension | after | `moving_average_sw_9_lw_21_rr` | -1,883 | -53 | 260 | 1789 | 0 | never | never | 7,025 |
| EMA | baseline | after | `ema_sw_9_lw_21_rr` | -9,879 | -277 | 505 | 3206 | 242 | 2024-10-25 | never | 113 |
| EMA | baseline | before | `ema_sw_9_lw_21_rr` | -9,866 | -277 | 0 | 3273 | 168 | 2024-11-14 | never | 126 |
| EMA | frozen candidate | after | `ema_sw_20_lw_50_rs` | -1,784 | -50 | 125 | 590 | 0 | never | never | 7,950 |
| EMA | frozen candidate | before | `ema_sw_20_lw_50_rs` | -1,659 | -47 | 0 | 590 | 0 | never | never | 8,072 |
| EMA | selected | after | `ema_sw_20_lw_50_rs` | -1,784 | -50 | 125 | 590 | 0 | never | never | 7,950 |
| EMA | session rule | after | `ema_sw_9_lw_21_rr_mcl_2` | -5,109 | -143 | 509 | 1794 | 0 | never | never | 3,801 |
| EMA | vol stop | after | `ema_sw_9_lw_21_rr_srk_0p5_trm_1` | -8,773 | -246 | 517 | 3417 | 0 | never | never | 903 |
| EMA | gated | after | `ema_sw_9_lw_21_rr` | 3,097 | 87 | 918 | 1114 | 0 | never | never | 8,931 |
| EMA | suspension | after | `ema_sw_9_lw_21_rr` | -1,870 | -52 | 186 | 1213 | 0 | never | never | 6,462 |
| Donchian | baseline | after | `donchian_w_20_buf_0_rr` | -5,177 | -145 | 635 | 2047 | 0 | never | never | 1,859 |
| Donchian | baseline | before | `donchian_w_20_buf_0_rr` | -4,542 | -127 | 0 | 2047 | 0 | never | never | 2,386 |
| Donchian | frozen candidate | after | `donchian_w_100_buf_20_rr` | 445 | 12 | 905 | 764 | 0 | never | never | 7,506 |
| Donchian | frozen candidate | before | `donchian_w_100_buf_20_rr` | 1,350 | 38 | 0 | 764 | 0 | never | never | 8,212 |
| Donchian | selected | after | `donchian_w_100_buf_20_rr` | 445 | 12 | 905 | 764 | 0 | never | never | 7,506 |
| Donchian | session rule | after | `donchian_w_20_buf_0_rr_mcl_2` | -1,207 | -34 | 619 | 1616 | 0 | never | never | 5,322 |
| Donchian | vol stop | after | `donchian_w_20_buf_0_rr_srk_0p5_trm_1` | -3,775 | -106 | 621 | 2488 | 0 | never | never | 2,856 |
| Donchian | gated | after | `donchian_w_20_buf_0_rr` | 2,561 | 72 | 681 | 680 | 0 | never | never | 7,822 |
| Donchian | suspension | after | `donchian_w_20_buf_0_rr` | -5,177 | -145 | 635 | 2047 | 0 | never | never | 1,859 |
| Bollinger | baseline | after | `bollinger_w_20_k_2_rr` | -1,684 | -47 | 612 | 2860 | 0 | never | never | 6,454 |
| Bollinger | baseline | before | `bollinger_w_20_k_2_rr` | -1,072 | -30 | 0 | 2860 | 0 | never | never | 6,704 |
| Bollinger | frozen candidate | after | `bollinger_w_50_k_2_rr` | 1,165 | 33 | 726 | 1542 | 0 | never | never | 7,937 |
| Bollinger | frozen candidate | before | `bollinger_w_50_k_2_rr` | 1,891 | 53 | 0 | 1542 | 0 | never | never | 8,021 |
| Bollinger | selected | after | `bollinger_w_50_k_1p5_rr` | 2,441 | 68 | 959 | 2009 | 0 | never | never | 8,252 |
| Bollinger | session rule | after | `bollinger_w_20_k_2_rr_dll_50` | 39 | 1 | 585 | 2360 | 0 | never | never | 7,488 |
| Bollinger | vol stop | after | `bollinger_w_20_k_2_rr_srk_0p5_trm_2` | -786 | -22 | 585 | 2993 | 0 | never | never | 6,350 |
| Bollinger | gated | after | `bollinger_w_20_k_2_rr` | 2,219 | 62 | 1,054 | 1934 | 0 | never | never | 8,247 |
| Bollinger | suspension | after | `bollinger_w_20_k_2_rr` | -1,684 | -47 | 612 | 2860 | 0 | never | never | 6,454 |
| RSI | baseline | after | `rsi_w_14_lo_30_up_70_rr` | -951 | -27 | 342 | 1149 | 0 | never | never | 7,618 |
| RSI | baseline | before | `rsi_w_14_lo_30_up_70_rr` | -610 | -17 | 0 | 1149 | 0 | never | never | 7,705 |
| RSI | frozen candidate | after | `rsi_w_21_lo_40_up_60_rr` | 2,714 | 76 | 1,086 | 1810 | 0 | never | never | 7,994 |
| RSI | frozen candidate | before | `rsi_w_21_lo_40_up_60_rr` | 3,800 | 107 | 0 | 1810 | 0 | never | never | 8,150 |
| RSI | selected | after | `rsi_w_21_lo_40_up_60_rr` | 2,714 | 76 | 1,086 | 1810 | 0 | never | never | 7,994 |
| RSI | session rule | after | `rsi_w_14_lo_30_up_70_rr_dll_50` | -733 | -21 | 381 | 1098 | 0 | never | never | 8,417 |
| RSI | vol stop | after | `rsi_w_14_lo_30_up_70_rr_srk_1_trm_1` | -617 | -17 | 335 | 1164 | 0 | never | never | 7,489 |
| RSI | gated | after | `rsi_w_14_lo_30_up_70_rr` | 1,405 | 39 | 447 | 418 | 0 | never | never | 8,760 |
| RSI | suspension | after | `rsi_w_14_lo_30_up_70_rr` | -951 | -27 | 342 | 1149 | 0 | never | never | 7,618 |
| ORB | baseline | after | `orb_rm_15_buf_0_me_1_sl_150_tp_150` | -2,549 | -71 | 158 | 744 | 0 | never | never | 7,380 |
| ORB | baseline | before | `orb_rm_15_buf_0_me_1_sl_150_tp_150` | -2,391 | -67 | 0 | 744 | 0 | never | never | 7,537 |
| ORB | frozen candidate | after | `orb_rm_5_buf_0_me_1_sl_150_tp_150` | -862 | -24 | 240 | 744 | 0 | never | never | 8,827 |
| ORB | frozen candidate | before | `orb_rm_5_buf_0_me_1_sl_150_tp_150` | -622 | -17 | 0 | 744 | 0 | never | never | 9,021 |
| ORB | selected | after | `orb_rm_5_buf_0_me_1_sl_150_tp_150` | -862 | -24 | 240 | 744 | 0 | never | never | 8,827 |
| ORB | session rule | after | `orb_rm_15_buf_0_me_1_sl_150_tp_150` | -2,549 | -71 | 158 | 744 | 0 | never | never | 7,380 |
| ORB | vol stop | after | `orb_rm_15_buf_0_me_1_sl_150_tp_150_srk_0p25` | -295 | -8 | 469 | 744 | 0 | never | never | 6,250 |
| ORB | gated | after | `orb_rm_15_buf_0_me_1_sl_150_tp_150` | -2,549 | -71 | 158 | 744 | 0 | never | never | 7,380 |
| ORB | suspension | after | `orb_rm_15_buf_0_me_1_sl_150_tp_150` | -303 | -8 | 85 | 218 | 0 | never | never | 9,505 |
| Gap | baseline | after | `opening_gap_mg_300_me_1_sl_150_tp_150` | -870 | -24 | 55 | 388 | 0 | never | never | 8,646 |
| Gap | baseline | before | `opening_gap_mg_300_me_1_sl_150_tp_150` | -815 | -23 | 0 | 388 | 0 | never | never | 8,687 |
| Gap | frozen candidate | after | `opening_gap_mg_500_me_1_sl_150_tp_150` | -355 | -10 | 51 | 213 | 0 | never | never | 9,442 |
| Gap | frozen candidate | before | `opening_gap_mg_500_me_1_sl_150_tp_150` | -304 | -9 | 0 | 213 | 0 | never | never | 9,486 |
| Gap | selected | after | `opening_gap_mg_500_me_1_sl_150_tp_150` | -355 | -10 | 51 | 213 | 0 | never | never | 9,442 |
| Gap | session rule | after | `opening_gap_mg_300_me_1_sl_150_tp_150` | -870 | -24 | 55 | 388 | 0 | never | never | 8,646 |
| Gap | vol stop | after | `opening_gap_mg_300_me_1_sl_150_tp_150_srk_0p25` | 5,620 | 158 | 1,722 | 388 | 0 | never | never | 9,432 |
| Gap | gated | after | `opening_gap_mg_300_me_1_sl_150_tp_150` | -41 | -1 | 1 | 9 | 0 | never | never | 9,872 |
| Gap | suspension | after | `opening_gap_mg_300_me_1_sl_150_tp_150` | 21 | 1 | 59 | 164 | 0 | never | never | 9,714 |

### holdout

| Family | Variant | Tax | Configuration | Net (R$) | Per month | Taxes paid | Trades | Entries refused (margin) | First refusal | Equity <= 0 | Min equity |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| SMA | baseline | after | `moving_average_sw_9_lw_21_rr` | 484 | 21 | 1,063 | 2568 | 0 | never | never | 8,461 |
| SMA | baseline | before | `moving_average_sw_9_lw_21_rr` | 1,547 | 66 | 0 | 2568 | 0 | never | never | 9,085 |
| SMA | frozen candidate | after | `moving_average_sw_50_lw_200_rr` | 1,232 | 53 | 767 | 293 | 0 | never | never | 8,000 |
| SMA | frozen candidate | before | `moving_average_sw_50_lw_200_rr` | 1,998 | 86 | 0 | 293 | 0 | never | never | 8,230 |
| SMA | selected | after | `moving_average_sw_50_lw_200_rr` | 1,232 | 53 | 767 | 293 | 0 | never | never | 8,000 |
| SMA | session rule | after | `moving_average_sw_9_lw_21_rr_dll_50` | 4,421 | 190 | 1,272 | 1260 | 0 | never | never | 8,538 |
| SMA | vol stop | after | `moving_average_sw_9_lw_21_rr_srk_0p5_trm_2` | -655 | -28 | 972 | 2568 | 0 | never | never | 8,165 |
| SMA | gated | after | `moving_average_sw_9_lw_21_rr` | -3,093 | -133 | 494 | 1438 | 0 | never | never | 4,933 |
| SMA | suspension | after | `moving_average_sw_9_lw_21_rr` | -2,735 | -117 | 428 | 1494 | 0 | never | never | 7,188 |
| EMA | baseline | after | `ema_sw_9_lw_21_rr` | -1,623 | -70 | 564 | 2159 | 0 | never | never | 5,735 |
| EMA | baseline | before | `ema_sw_9_lw_21_rr` | -1,058 | -45 | 0 | 2159 | 0 | never | never | 5,871 |
| EMA | frozen candidate | after | `ema_sw_20_lw_50_rs` | -2,708 | -116 | 103 | 405 | 0 | never | never | 6,741 |
| EMA | frozen candidate | before | `ema_sw_20_lw_50_rs` | -2,604 | -112 | 0 | 405 | 0 | never | never | 6,794 |
| EMA | selected | after | `ema_sw_20_lw_50_rs` | -2,708 | -116 | 103 | 405 | 0 | never | never | 6,741 |
| EMA | session rule | after | `ema_sw_9_lw_21_rr_mcl_2` | 1,084 | 47 | 750 | 1204 | 0 | never | never | 7,639 |
| EMA | vol stop | after | `ema_sw_9_lw_21_rr_srk_0p5_trm_1` | 2,310 | 99 | 931 | 2159 | 0 | never | never | 6,945 |
| EMA | gated | after | `ema_sw_9_lw_21_rr` | -2,918 | -125 | 304 | 1152 | 0 | never | never | 5,467 |
| EMA | suspension | after | `ema_sw_9_lw_21_rr` | -3,948 | -170 | 308 | 1062 | 0 | never | never | 5,328 |
| Donchian | baseline | after | `donchian_w_20_buf_0_rr` | 451 | 19 | 847 | 1323 | 0 | never | never | 5,197 |
| Donchian | baseline | before | `donchian_w_20_buf_0_rr` | 1,298 | 56 | 0 | 1323 | 0 | never | never | 5,684 |
| Donchian | frozen candidate | after | `donchian_w_100_buf_20_rr` | -4,558 | -196 | 522 | 516 | 0 | never | never | 4,503 |
| Donchian | frozen candidate | before | `donchian_w_100_buf_20_rr` | -4,036 | -173 | 0 | 516 | 0 | never | never | 4,697 |
| Donchian | selected | after | `donchian_w_100_buf_20_rr` | -4,558 | -196 | 522 | 516 | 0 | never | never | 4,503 |
| Donchian | session rule | after | `donchian_w_20_buf_0_rr_mcl_2` | -504 | -22 | 905 | 1075 | 0 | never | never | 5,992 |
| Donchian | vol stop | after | `donchian_w_20_buf_0_rr_srk_0p5_trm_1` | 2,422 | 104 | 997 | 1618 | 0 | never | never | 5,248 |
| Donchian | gated | after | `donchian_w_20_buf_0_rr` | 934 | 40 | 729 | 504 | 0 | never | never | 6,871 |
| Donchian | suspension | after | `donchian_w_20_buf_0_rr` | 451 | 19 | 847 | 1323 | 0 | never | never | 5,197 |
| Bollinger | baseline | after | `bollinger_w_20_k_2_rr` | -10,011 | -430 | 197 | 1157 | 1122 | 2026-03-25 | 2026-03-23 | -253 |
| Bollinger | baseline | before | `bollinger_w_20_k_2_rr` | -9,860 | -423 | 0 | 1181 | 1088 | 2026-04-02 | 2026-03-24 | -88 |
| Bollinger | frozen candidate | after | `bollinger_w_50_k_2_rr` | -3,161 | -136 | 528 | 979 | 0 | never | never | 2,989 |
| Bollinger | frozen candidate | before | `bollinger_w_50_k_2_rr` | -2,634 | -113 | 0 | 979 | 0 | never | never | 3,414 |
| Bollinger | selected | after | `bollinger_w_50_k_1p5_rr` | -6,938 | -298 | 476 | 1257 | 0 | never | never | 295 |
| Bollinger | session rule | after | `bollinger_w_20_k_2_rr_dll_50` | -9,884 | -424 | 294 | 1216 | 448 | 2026-09-02 | 2026-09-02 | -125 |
| Bollinger | vol stop | after | `bollinger_w_20_k_2_rr_srk_0p5_trm_2` | -10,123 | -435 | 189 | 1222 | 1134 | 2026-03-23 | 2026-03-23 | -123 |
| Bollinger | gated | after | `bollinger_w_20_k_2_rr` | -10,275 | -441 | 244 | 1163 | 23 | 2026-11-27 | 2026-11-27 | -428 |
| Bollinger | suspension | after | `bollinger_w_20_k_2_rr` | -10,011 | -430 | 197 | 1157 | 1122 | 2026-03-25 | 2026-03-23 | -253 |
| RSI | baseline | after | `rsi_w_14_lo_30_up_70_rr` | -2,438 | -105 | 314 | 788 | 0 | never | never | 2,408 |
| RSI | baseline | before | `rsi_w_14_lo_30_up_70_rr` | -2,124 | -91 | 0 | 788 | 0 | never | never | 2,626 |
| RSI | frozen candidate | after | `rsi_w_21_lo_40_up_60_rr` | -2,785 | -120 | 332 | 1123 | 0 | never | never | 5,370 |
| RSI | frozen candidate | before | `rsi_w_21_lo_40_up_60_rr` | -2,452 | -105 | 0 | 1123 | 0 | never | never | 5,628 |
| RSI | selected | after | `rsi_w_21_lo_40_up_60_rr` | -2,785 | -120 | 332 | 1123 | 0 | never | never | 5,370 |
| RSI | session rule | after | `rsi_w_14_lo_30_up_70_rr_dll_50` | -1,707 | -73 | 313 | 745 | 0 | never | never | 3,009 |
| RSI | vol stop | after | `rsi_w_14_lo_30_up_70_rr_srk_1_trm_1` | -2,474 | -106 | 314 | 816 | 0 | never | never | 2,786 |
| RSI | gated | after | `rsi_w_14_lo_30_up_70_rr` | 3,565 | 153 | 910 | 227 | 0 | never | never | 9,239 |
| RSI | suspension | after | `rsi_w_14_lo_30_up_70_rr` | -2,438 | -105 | 314 | 788 | 0 | never | never | 2,408 |
| ORB | baseline | after | `orb_rm_15_buf_0_me_1_sl_150_tp_150` | -1,765 | -76 | 65 | 480 | 0 | never | never | 8,235 |
| ORB | baseline | before | `orb_rm_15_buf_0_me_1_sl_150_tp_150` | -1,700 | -73 | 0 | 480 | 0 | never | never | 8,300 |
| ORB | frozen candidate | after | `orb_rm_5_buf_0_me_1_sl_150_tp_150` | -1,370 | -59 | 95 | 482 | 0 | never | never | 8,538 |
| ORB | frozen candidate | before | `orb_rm_5_buf_0_me_1_sl_150_tp_150` | -1,275 | -55 | 0 | 482 | 0 | never | never | 8,629 |
| ORB | selected | after | `orb_rm_5_buf_0_me_1_sl_150_tp_150` | -1,370 | -59 | 95 | 482 | 0 | never | never | 8,538 |
| ORB | session rule | after | `orb_rm_15_buf_0_me_1_sl_150_tp_150` | -1,765 | -76 | 65 | 480 | 0 | never | never | 8,235 |
| ORB | vol stop | after | `orb_rm_15_buf_0_me_1_sl_150_tp_150_srk_0p25` | -116 | -5 | 1,118 | 480 | 0 | never | never | 6,968 |
| ORB | gated | after | `orb_rm_15_buf_0_me_1_sl_150_tp_150` | -1,765 | -76 | 65 | 480 | 0 | never | never | 8,235 |
| ORB | suspension | after | `orb_rm_15_buf_0_me_1_sl_150_tp_150` | -271 | -12 | 54 | 156 | 0 | never | never | 9,729 |
| Gap | baseline | after | `opening_gap_mg_300_me_1_sl_150_tp_150` | -4,759 | -204 | 28 | 267 | 0 | never | never | 5,241 |
| Gap | baseline | before | `opening_gap_mg_300_me_1_sl_150_tp_150` | -4,732 | -203 | 0 | 267 | 0 | never | never | 5,268 |
| Gap | frozen candidate | after | `opening_gap_mg_500_me_1_sl_150_tp_150` | -4,220 | -181 | 15 | 167 | 0 | never | never | 5,780 |
| Gap | frozen candidate | before | `opening_gap_mg_500_me_1_sl_150_tp_150` | -4,204 | -181 | 0 | 167 | 0 | never | never | 5,796 |
| Gap | selected | after | `opening_gap_mg_500_me_1_sl_150_tp_150` | -4,220 | -181 | 15 | 167 | 0 | never | never | 5,780 |
| Gap | session rule | after | `opening_gap_mg_300_me_1_sl_150_tp_150` | -4,759 | -204 | 28 | 267 | 0 | never | never | 5,241 |
| Gap | vol stop | after | `opening_gap_mg_300_me_1_sl_150_tp_150_srk_0p25` | -1,758 | -75 | 621 | 267 | 0 | never | never | 7,134 |
| Gap | gated | after | `opening_gap_mg_300_me_1_sl_150_tp_150` | -489 | -21 | 2 | 29 | 0 | never | never | 9,511 |
| Gap | suspension | after | `opening_gap_mg_300_me_1_sl_150_tp_150` | -156 | -7 | 4 | 30 | 0 | never | never | 9,844 |

Separate-account ensemble (7 baselines, one R$ 10,000 account each, R$ 70,000 in total), development, after tax: total net R$ -29,815 (R$ -836 per month, -1.19% of R$ 70,000); accounts that reached zero equity: 0 of 7; accounts with refused entries: 1.

Separate-account ensemble (7 baselines, one R$ 10,000 account each, R$ 70,000 in total), holdout, after tax: total net R$ -19,660 (R$ -844 per month, -1.21% of R$ 70,000); accounts that reached zero equity: 1 of 7; accounts with refused entries: 1.

Check: executable runs before tax equal the hypothetical runs, session by session, until the first entry refused for margin:

| Family | Period | Sessions compared | First refusal | Max abs diff (R$) |
| --- | ---: | ---: | ---: | ---: |
| SMA | development | 749 | never | 0.000000 |
| EMA | development | 720 | 2024-11-14 | 0.000000 |
| Donchian | development | 749 | never | 0.000000 |
| Bollinger | development | 749 | never | 0.000000 |
| RSI | development | 749 | never | 0.000000 |
| ORB | development | 749 | never | 0.000000 |
| Gap | development | 749 | never | 0.000000 |
| SMA | holdout | 489 | never | 0.000000 |
| EMA | holdout | 489 | never | 0.000000 |
| Donchian | holdout | 489 | never | 0.000000 |
| Bollinger | holdout | 312 | 2026-04-02 | 0.000000 |
| RSI | holdout | 489 | never | 0.000000 |
| ORB | holdout | 489 | never | 0.000000 |
| Gap | holdout | 489 | never | 0.000000 |
