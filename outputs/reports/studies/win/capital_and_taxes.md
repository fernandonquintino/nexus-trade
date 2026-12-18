# Capital and taxes

Two result types are kept apart everywhere:

- **Hypothetical (unconstrained)**: research runs with the margin check off, one contract on every signal whatever the equity. Sessions are then independent, so these are the series every analysis uses. Equity may go negative.
- **Executable with R$ 10,000**: engine runs with the margin check on (R$ 155 per contract) and, after tax, IRRF and DARF leaving cash during the run before later margin decisions (the refund is never counted as cash).

Capital quantities (cash basis; 'after tax' subtracts the tax cash flows):

- **R$ 10k exhausted**: first session whose equity reaches zero at the bars' adverse extremes (a bound: closes understate intrabar lows).
- **First entry short of margin**: where executable trading with R$ 10,000 would stop. (Margin calls while holding are not modelled.)
- **Required capital**: the smallest initial capital with every entry funded and equity always positive: max(margin x contracts - cumulative P&L before each entry, -cumulative P&L at the adverse extremes).
- **Max drawdown** is shown separately: it is not a capital requirement (a deep drawdown after large gains threatens no capital).

Taxes (IN RFB 1.585/2015 arts. 56, 65; see `taxes.py`): 20% of the monthly net day-trade result, losses carried forward indefinitely, 1% IRRF on each profitable session (credited within the calendar year, refundable through the annual return afterwards), DARF paid on the last business day of the following month, DARF below R$ 10 deferred. Economic after-tax = pre-tax - tax accrued; cash after-tax also leaves out the year-end refund receivable and DARFs due after the period. Each period evaluated on its own starts with zero balances.

## Hypothetical, development in-sample (2022-2024)

| Configuration | Per month pre-tax | After tax (economic) | After tax (cash) | Required capital pre-tax | Required capital after tax (cash) | Return / month on required | R$ 10k exhausted (adverse) | First entry short of margin | Max DD (R$) | Max DD % of 10k |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `baseline SMA 5m` | -228 | -228 | -244 | 8,395 | 8,965 | -2.54% | never | never | 8,421 | 84.2% |
| `baseline EMA 5m` | -291 | -293 | -306 | 10,808 | 11,327 | -2.59% | 2024-11-18 | 2024-11-14 | 11,486 | 114.9% |
| `baseline Donchian 5m` | -127 | -127 | -145 | 7,742 | 8,269 | -1.54% | never | never | 7,896 | 79.0% |
| `baseline Bollinger 5m` | -30 | -34 | -47 | 3,310 | 3,560 | -0.95% | never | never | 4,351 | 43.5% |
| `baseline RSI 5m` | -17 | -19 | -27 | 2,342 | 2,429 | -0.79% | never | never | 2,379 | 23.8% |
| `baseline ORB 5m` | -67 | -69 | -71 | 2,603 | 2,760 | -2.50% | never | never | 2,815 | 28.1% |
| `baseline Gap 5m` | -23 | -23 | -24 | 1,445 | 1,487 | -1.56% | never | never | 1,388 | 13.9% |
| `frozen moving_average_sw_50_lw_200_rr 5m` | 101 | 74 | 73 | 1,254 | 1,318 | 5.62% | never | never | 1,656 | 16.6% |
| `frozen rsi_w_21_lo_40_up_60_rr 5m` | 107 | 80 | 76 | 1,890 | 2,046 | 3.90% | never | never | 2,696 | 27.0% |
| `frozen bollinger_w_50_k_2_rr 5m` | 53 | 40 | 33 | 1,979 | 2,063 | 1.93% | never | never | 2,464 | 24.6% |
| `frozen donchian_w_100_buf_20_rr 5m` | 38 | 22 | 12 | 1,788 | 2,494 | 0.89% | never | never | 5,578 | 55.8% |
| `frozen opening_gap_mg_500_me_1_sl_150_tp_150 5m` | -9 | -9 | -10 | 648 | 685 | -1.34% | never | never | 627 | 6.3% |
| `frozen ema_sw_20_lw_50_rs 5m` | -47 | -47 | -50 | 2,023 | 2,145 | -2.17% | never | never | 1,910 | 19.1% |
| `frozen orb_rm_5_buf_0_me_1_sl_150_tp_150 5m` | -17 | -22 | -24 | 1,124 | 1,318 | -1.65% | never | never | 1,731 | 17.3% |
| `baseline SMA 1m` | -903 | -903 | -919 | 32,574 | 33,135 | -2.72% | 2023-02-22 | 2023-02-17 | 33,086 | 330.9% |
| `baseline EMA 1m` | -1,083 | -1,083 | -1,098 | 38,781 | 39,338 | -2.75% | 2022-10-06 | 2022-09-15 | 39,229 | 392.3% |
| `baseline Donchian 1m` | -323 | -323 | -341 | 13,388 | 13,939 | -2.32% | 2023-08-21 | 2023-08-21 | 14,054 | 140.5% |
| `baseline Bollinger 1m` | -311 | -312 | -324 | 11,570 | 12,035 | -2.59% | 2024-11-07 | 2024-11-07 | 11,798 | 118.0% |
| `baseline RSI 1m` | -61 | -69 | -77 | 3,328 | 3,808 | -1.81% | never | never | 4,691 | 46.9% |
| `baseline ORB 1m` | -42 | -45 | -47 | 1,721 | 1,901 | -2.37% | never | never | 2,098 | 21.0% |
| `baseline Gap 1m` | -70 | -70 | -71 | 2,656 | 2,700 | -2.60% | never | never | 2,615 | 26.2% |

### Tax by year: `moving_average_sw_50_lw_200_rr 5m` (frozen candidate, hypothetical, development)

| Year | Net pre-tax | Tax accrued | IRRF withheld | DARF paid | IRRF refund receivable | Loss carried out |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 2022 | 2,530 | 506 | 100 | 406 | 0 | 0 |
| 2023 | 1,940 | 388 | 73 | 315 | 0 | 0 |
| 2024 | -850 | 85 | 61 | 60 | 37 | 1,274 |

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
