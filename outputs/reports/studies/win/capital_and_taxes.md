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
