# WIN strategy study: development period (2022-2024)

|  |  |
| --- | --- |
| Instrument | WIN$N |
| Evaluated period | development: 2022-01-01 to 2024-12-31 |
| Configurations run (trials) | 654 |
| Generated | 2026-12-17 21:38 by `nexus_trade.study_report`, code 40ce6c9 |

> Research diagnostics, not evidence of profitability. Every number below comes from the development period only; the validation and holdout periods were not evaluated. With this many trials some configurations look good by chance alone.

## Data and periods

| Bars | Clean bars | Sessions | Coverage | Roll metadata |
| --- | ---: | ---: | ---: | ---: |
| 5m | 138,635 | 1,247 | 2021-12-17 to 2026-12-16 | yes |
| 1m | 692,592 | 1,247 | 2021-12-17 to 2026-12-16 | yes |

| Split | Start | End | Status |
| --- | --- | --- | --- |
| development | 2022-01-01 | 2024-12-31 | evaluated here |
| validation | 2025-01-01 | 2025-12-31 | not evaluated |
| holdout | 2026-01-01 | 2026-12-16 | not evaluated |

Data checks, 5m bars:

```text
Source: mt5:WIN$N:5m
Rows received: 138,641 | clean rows: 138,635 | timeframe: 0 days 00:05:00
Sessions: 1247 (2021-12-17 -> 2026-12-16)
Rows removed:
  - exact duplicate timestamps: 0
  - missing OHLCV values: 0
  - non-positive prices / negative volume: 0
  - inconsistent OHLC (high/low outside open/close): 0
  - zero volume (no trades: prices not executable): 0
  - outside official session hours: 6  e.g. 2022-10-24 17:55:00-03:00, 2023-10-31 17:55:00-03:00, 2023-11-21 18:25:00-03:00
Missing bars vs official schedule: 314 in 15 of 1247 sessions (never filled).
Sessions whose data starts after the official open: 12.
Note: MetaTrader 5 data: history depth depends on the broker server and on the terminal's 'Max bars in chart' setting.
Note: Stock history on broker MT5 servers can be dividend-adjusted (Clear's is): bars before the latest ex-date are scaled below the prices actually traded, and the scale changes at each new ex-date. Intraday % returns are unaffected; lot sizing and fixed BRL costs are. Futures series such as WIN$N are unadjusted.
Note: Fetched 138,641 bars from the MT5 terminal (server_tz='America/Sao_Paulo', volume='real').
Note: Symbol WIN$N: IBOVESPA MINI - Por Liquidez (WING27) - Sem Ajustes; lot (volume_min/step) 1/1; digits 0; currency BRL.
Note: Local cache WIN$N_5m.parquet: 138,641 bars, 2021-12-17 -> 2026-12-16.
```

Data checks, 1m bars:

```text
Source: mt5:WIN$N:1m
Rows received: 692,598 | clean rows: 692,592 | timeframe: 0 days 00:01:00
Sessions: 1247 (2021-12-17 -> 2026-12-16)
Rows removed:
  - exact duplicate timestamps: 0
  - missing OHLCV values: 0
  - non-positive prices / negative volume: 0
  - inconsistent OHLC (high/low outside open/close): 0
  - zero volume (no trades: prices not executable): 0
  - outside official session hours: 6  e.g. 2022-10-24 17:55:00-03:00, 2023-10-31 17:55:00-03:00, 2023-11-21 18:25:00-03:00
Missing bars vs official schedule: 2153 in 230 of 1247 sessions (never filled).
Sessions whose data starts after the official open: 211.
Note: MetaTrader 5 data: history depth depends on the broker server and on the terminal's 'Max bars in chart' setting.
Note: Stock history on broker MT5 servers can be dividend-adjusted (Clear's is): bars before the latest ex-date are scaled below the prices actually traded, and the scale changes at each new ex-date. Intraday % returns are unaffected; lot sizing and fixed BRL costs are. Futures series such as WIN$N are unadjusted.
Note: Fetched 692,598 bars from the MT5 terminal (server_tz='America/Sao_Paulo', volume='real').
Note: Symbol WIN$N: IBOVESPA MINI - Por Liquidez (WING27) - Sem Ajustes; lot (volume_min/step) 1/1; digits 0; currency BRL.
Note: Local cache WIN$N_1m.parquet: 692,598 bars, 2021-12-17 -> 2026-12-16.
```

## Assumptions

| Item | Value | Status / source |
| --- | --- | --- |
| Instrument | WIN (mini Ibovespa future) | spec in `nexus_trade.market` |
| Initial capital | R$ 10,000.00 | user setting |
| Contract multiplier | R$ 0.20 per point | verified: B3 product page, Clear MT5 spec |
| Tick size | 5 points | verified: B3 product page, Clear MT5 spec |
| Contracts per trade | 1 | user setting (reduced if margin is insufficient) |
| Day-trade margin per contract | R$ 155.00 | assumption: R$ 100-155 quoted, broker-dependent |
| Exchange fee per side | R$ 0.25 per contract | derived from B3 fee rules; matches Clear's table (R$ 0.50 round trip) |
| Brokerage per side | R$ 0.00 per contract | Clear cost table (user-provided) |
| Slippage per side | 0.5 tick = 2.5 points | estimated: WING27 spread was 1 tick in 95% of quotes (2026-12-17) |
| Entry cutoff / forced flatten | 55 / 25 minutes before each session's official close (e.g. 17:30 / 18:00 on an 18:25 close) | user setting |
| Broker forced close (zeragem) | off | Clear cost table: R$ 20.00 per contract |
| Fills | next bar open, slippage against the trade | engine rule (no look-ahead) |
| Income tax | 20% of monthly net day-trade profit, losses carried | IN RFB 1.585/2015 |
| IRRF (withheld) | 1% of each profitable session, credited | IN RFB 1.585/2015 |
| Strategy exits | signal-based for the five indicator strategies; 150-point stop and target for the opening range and gap baselines; always flat at the session close | strategy definitions (see each strategy's report) |
| Indicator resets | continuous across sessions, restarting at contract rolls (WIN$N roll dates from the WIN$D/WIN$N offset) | study setting |

## Baseline comparison

Each strategy with its default parameters (indicator strategies continue across sessions and restart at contract rolls). Sorted by Sharpe ratio, descending; Sharpe uses every session, including sessions without trades.

### 1m bars

| Configuration | Bars | Trades | Net P&L | Fees | Slippage | Sharpe | Sortino | Profit factor | Win rate | Payoff | Per trade | Max DD | Months > 0 | Long | Short |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `rsi_w_14_lo_30_up_70_rr` | 1m | 5,116 | R$ -2,190.00 | R$ 2,558.00 | R$ 5,116.00 | -0.37 | -0.47 | 0.97 | 66.20% | 0.50 | R$ -0.43 | R$ 4,789.50 | 50.00% | R$ -706.50 | R$ -1,483.50 |
| `donchian_w_20_buf_0_rr` | 1m | 4,571 | R$ -9,945.50 | R$ 2,285.50 | R$ 4,571.00 | -1.04 | -1.41 | 0.92 | 35.70% | 1.66 | R$ -2.18 | R$ 10,940.25 | 13.89% | R$ -5,066.00 | R$ -4,879.50 |
| `orb_rm_15_buf_0_me_1_sl_150_tp_150` | 1m | 716 | R$ -1,509.00 | R$ 358.00 | R$ 716.00 | -1.07 | -1.44 | 0.87 | 48.18% | 0.94 | R$ -2.11 | R$ 2,106.25 | 41.67% | R$ -757.50 | R$ -751.50 |
| `moving_average_sw_9_lw_21_rr` | 1m | 7,604 | R$ -9,860.00 | R$ 3,802.00 | R$ 7,604.00 | -1.16 | -1.54 | 0.93 | 35.07% | 1.71 | R$ -1.30 | R$ 10,814.00 | 8.33% | R$ -4,100.50 | R$ -5,759.50 |
| `bollinger_w_20_k_2_rr` | 1m | 12,962 | R$ -9,908.00 | R$ 6,481.00 | R$ 12,962.00 | -1.18 | -1.54 | 0.94 | 64.47% | 0.52 | R$ -0.76 | R$ 10,576.00 | 33.33% | R$ -6,391.00 | R$ -3,517.00 |
| `ema_sw_9_lw_21_rr` | 1m | 4,049 | R$ -9,858.50 | R$ 2,024.50 | R$ 4,049.00 | -1.70 | -2.09 | 0.86 | 26.94% | 2.33 | R$ -2.43 | R$ 10,540.25 | 2.78% | R$ -4,595.00 | R$ -5,263.50 |
| `opening_gap_mg_300_me_1_sl_150_tp_150` | 1m | 366 | R$ -2,501.00 | R$ 183.00 | R$ 366.00 | -2.50 | -3.12 | 0.64 | 40.44% | 0.94 | R$ -6.83 | R$ 2,615.00 | 22.22% | R$ -1,579.00 | R$ -922.00 |

### 5m bars

| Configuration | Bars | Trades | Net P&L | Fees | Slippage | Sharpe | Sortino | Profit factor | Win rate | Payoff | Per trade | Max DD | Months > 0 | Long | Short |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `rsi_w_14_lo_30_up_70_rr` | 5m | 1,149 | R$ -609.50 | R$ 574.50 | R$ 1,149.00 | -0.11 | -0.13 | 0.98 | 64.06% | 0.55 | R$ -0.53 | R$ 2,494.00 | 44.44% | R$ -364.50 | R$ -245.00 |
| `bollinger_w_20_k_2_rr` | 5m | 2,860 | R$ -1,072.00 | R$ 1,430.00 | R$ 2,860.00 | -0.13 | -0.17 | 0.99 | 64.34% | 0.55 | R$ -0.37 | R$ 4,445.50 | 41.67% | R$ 392.00 | R$ -1,464.00 |
| `donchian_w_20_buf_0_rr` | 5m | 2,047 | R$ -4,542.50 | R$ 1,023.50 | R$ 2,047.00 | -0.42 | -0.57 | 0.96 | 41.04% | 1.37 | R$ -2.22 | R$ 8,198.00 | 36.11% | R$ -4,103.50 | R$ -439.00 |
| `opening_gap_mg_300_me_1_sl_150_tp_150` | 5m | 388 | R$ -815.00 | R$ 194.00 | R$ 388.00 | -0.79 | -1.06 | 0.87 | 48.20% | 0.94 | R$ -2.10 | R$ 1,426.50 | 44.44% | R$ -282.50 | R$ -532.50 |
| `moving_average_sw_9_lw_21_rr` | 5m | 4,040 | R$ -8,134.00 | R$ 2,020.00 | R$ 4,040.00 | -0.79 | -1.05 | 0.94 | 38.07% | 1.52 | R$ -2.01 | R$ 8,545.50 | 50.00% | R$ -5,564.50 | R$ -2,569.50 |
| `ema_sw_9_lw_21_rr` | 5m | 3,273 | R$ -9,866.50 | R$ 1,636.50 | R$ 3,273.00 | -1.03 | -1.35 | 0.91 | 31.35% | 1.99 | R$ -3.01 | R$ 10,950.75 | 33.33% | R$ -4,832.00 | R$ -5,034.50 |
| `orb_rm_15_buf_0_me_1_sl_150_tp_150` | 5m | 744 | R$ -2,391.00 | R$ 372.00 | R$ 744.00 | -1.67 | -2.20 | 0.81 | 46.37% | 0.94 | R$ -3.21 | R$ 2,815.00 | 36.11% | R$ -1,139.50 | R$ -1,251.50 |

#### Equity at session close, 1m bars, one contract, before tax

![Equity at session close, 1m bars, one contract, before tax](figures/baseline_equity_1m.png)

#### Net P&L per month and strategy, 1m bars (BRL, before tax)

![Net P&L per month and strategy, 1m bars (BRL, before tax)](figures/baseline_monthly_1m.png)

#### Long vs short trades, 1m bars: net P&L after costs

![Long vs short trades, 1m bars: net P&L after costs](figures/baseline_long_short_1m.png)

#### Equity at session close, 5m bars, one contract, before tax

![Equity at session close, 5m bars, one contract, before tax](figures/baseline_equity_5m.png)

#### Net P&L per month and strategy, 5m bars (BRL, before tax)

![Net P&L per month and strategy, 5m bars (BRL, before tax)](figures/baseline_monthly_5m.png)

#### Long vs short trades, 5m bars: net P&L after costs

![Long vs short trades, 5m bars: net P&L after costs](figures/baseline_long_short_5m.png)

## SMA crossover: full grid

| Bars | ran, with trades | ran, no trades | skipped (cannot trade in this data) | invalid parameters | failed (error) | duplicate (not re-run) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1m | 174 | 0 | 0 | 0 | 0 | 0 |
| 5m | 156 | 0 | 18 | 0 | 0 | 0 |

- 5m, skipped (9): needs 151 bars for its first signal plus 1 to fill before the entry cutoff; sessions have at most 102 - e.g. `moving_average_sw_3_lw_150_rs`, `moving_average_sw_5_lw_150_rs`, `moving_average_sw_8_lw_150_rs`
- 5m, skipped (9): needs 201 bars for its first signal plus 1 to fill before the entry cutoff; sessions have at most 102 - e.g. `moving_average_sw_3_lw_200_rs`, `moving_average_sw_5_lw_200_rs`, `moving_average_sw_8_lw_200_rs`

#### SMA crossover, 1m bars: net P&L before tax (BRL) by window pair

Grey hatched cells: configurations that cannot trade (reason above). Blank cells: pairs not tested. No interpolation.

![SMA crossover, 1m bars: net P&L before tax (BRL) by window pair](figures/moving_average_crossover_sma_cros_1m_net_pnl.png)

#### SMA crossover, 1m bars: Sharpe ratio (annualized) by window pair

Grey hatched cells: configurations that cannot trade (reason above). Blank cells: pairs not tested. No interpolation.

![SMA crossover, 1m bars: Sharpe ratio (annualized) by window pair](figures/moving_average_crossover_sma_cros_1m_sharpe.png)

#### SMA crossover, 5m bars: net P&L before tax (BRL) by window pair

Grey hatched cells: configurations that cannot trade (reason above). Blank cells: pairs not tested. No interpolation.

![SMA crossover, 5m bars: net P&L before tax (BRL) by window pair](figures/moving_average_crossover_sma_cros_5m_net_pnl.png)

#### SMA crossover, 5m bars: Sharpe ratio (annualized) by window pair

Grey hatched cells: configurations that cannot trade (reason above). Blank cells: pairs not tested. No interpolation.

![SMA crossover, 5m bars: Sharpe ratio (annualized) by window pair](figures/moving_average_crossover_sma_cros_5m_sharpe.png)

## Other strategies: bounded presets

| Bars | ran, with trades | ran, no trades | skipped (cannot trade in this data) | invalid parameters | failed (error) | duplicate (not re-run) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1m | 77 | 1 | 0 | 0 | 0 | 0 |
| 5m | 77 | 1 | 0 | 0 | 0 | 0 |


#### EMA crossover, 1m bars: net P&L before tax (BRL) by window pair

Grey hatched cells: configurations that cannot trade (reason above). Blank cells: pairs not tested. No interpolation.

![EMA crossover, 1m bars: net P&L before tax (BRL) by window pair](figures/ema_crossover_other_st_1m_net_pnl.png)

#### EMA crossover, 1m bars: Sharpe ratio (annualized) by window pair

Grey hatched cells: configurations that cannot trade (reason above). Blank cells: pairs not tested. No interpolation.

![EMA crossover, 1m bars: Sharpe ratio (annualized) by window pair](figures/ema_crossover_other_st_1m_sharpe.png)

#### EMA crossover, 5m bars: net P&L before tax (BRL) by window pair

Grey hatched cells: configurations that cannot trade (reason above). Blank cells: pairs not tested. No interpolation.

![EMA crossover, 5m bars: net P&L before tax (BRL) by window pair](figures/ema_crossover_other_st_5m_net_pnl.png)

#### EMA crossover, 5m bars: Sharpe ratio (annualized) by window pair

Grey hatched cells: configurations that cannot trade (reason above). Blank cells: pairs not tested. No interpolation.

![EMA crossover, 5m bars: Sharpe ratio (annualized) by window pair](figures/ema_crossover_other_st_5m_sharpe.png)

### EMA crossover

| Configuration | Bars | Trades | Net P&L | Fees | Slippage | Sharpe | Sortino | Profit factor | Win rate | Payoff | Per trade | Max DD | Months > 0 | Long | Short |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `ema_sw_12_lw_26_rs` | 5m | 1,816 | R$ -2,210.00 | R$ 908.00 | R$ 1,816.00 | -0.35 | -0.49 | 0.96 | 32.05% | 2.03 | R$ -1.22 | R$ 5,068.00 | 41.67% | R$ 329.00 | R$ -2,539.00 |
| `ema_sw_20_lw_50_rs` | 5m | 590 | R$ -1,659.00 | R$ 295.00 | R$ 590.00 | -0.46 | -0.67 | 0.91 | 40.00% | 1.37 | R$ -2.81 | R$ 2,019.00 | 44.44% | R$ -799.00 | R$ -860.00 |
| `ema_sw_9_lw_21_rs` | 5m | 2,580 | R$ -4,921.00 | R$ 1,290.00 | R$ 2,580.00 | -0.68 | -0.95 | 0.93 | 30.81% | 2.09 | R$ -1.91 | R$ 6,226.00 | 47.22% | R$ -1,474.00 | R$ -3,447.00 |
| `ema_sw_12_lw_26_rr` | 5m | 2,569 | R$ -7,765.50 | R$ 1,284.50 | R$ 2,569.00 | -0.85 | -1.15 | 0.92 | 33.09% | 1.86 | R$ -3.02 | R$ 9,804.50 | 44.44% | R$ -4,966.00 | R$ -2,799.50 |
| `ema_sw_20_lw_50_rr` | 5m | 1,433 | R$ -7,551.50 | R$ 716.50 | R$ 1,433.00 | -0.86 | -1.13 | 0.89 | 35.66% | 1.61 | R$ -5.27 | R$ 9,269.50 | 36.11% | R$ -5,967.50 | R$ -1,584.00 |
| `ema_sw_5_lw_13_rr` | 5m | 4,909 | R$ -9,899.50 | R$ 2,454.50 | R$ 4,909.00 | -1.00 | -1.34 | 0.92 | 28.42% | 2.33 | R$ -2.02 | R$ 11,319.00 | 33.33% | R$ -5,726.00 | R$ -4,173.50 |
| `ema_sw_9_lw_21_rr` | 5m | 3,273 | R$ -9,866.50 | R$ 1,636.50 | R$ 3,273.00 | -1.03 | -1.35 | 0.91 | 31.35% | 1.99 | R$ -3.01 | R$ 10,950.75 | 33.33% | R$ -4,832.00 | R$ -5,034.50 |
| `ema_sw_20_lw_50_rr` | 1m | 5,126 | R$ -9,858.00 | R$ 2,563.00 | R$ 5,126.00 | -1.03 | -1.37 | 0.92 | 27.60% | 2.42 | R$ -1.92 | R$ 10,625.75 | 16.67% | R$ -4,152.50 | R$ -5,705.50 |
| `ema_sw_20_lw_50_rs` | 1m | 5,367 | R$ -9,853.50 | R$ 2,683.50 | R$ 5,367.00 | -1.06 | -1.43 | 0.92 | 27.15% | 2.47 | R$ -1.84 | R$ 11,119.75 | 19.44% | R$ -4,790.50 | R$ -5,063.00 |
| `ema_sw_5_lw_13_rs` | 5m | 4,700 | R$ -9,860.00 | R$ 2,350.00 | R$ 4,700.00 | -1.10 | -1.52 | 0.91 | 28.72% | 2.27 | R$ -2.10 | R$ 11,359.25 | 41.67% | R$ -4,611.50 | R$ -5,248.50 |
| `ema_sw_12_lw_26_rr` | 1m | 3,472 | R$ -9,853.00 | R$ 1,736.00 | R$ 3,472.00 | -1.57 | -1.92 | 0.86 | 27.56% | 2.25 | R$ -2.84 | R$ 10,484.00 | 0.00% | R$ -4,014.00 | R$ -5,839.00 |
| `ema_sw_12_lw_26_rs` | 1m | 3,336 | R$ -9,880.00 | R$ 1,668.00 | R$ 3,336.00 | -1.66 | -2.01 | 0.84 | 27.31% | 2.25 | R$ -2.96 | R$ 10,436.25 | 2.78% | R$ -4,188.50 | R$ -5,691.50 |
| `ema_sw_9_lw_21_rr` | 1m | 4,049 | R$ -9,858.50 | R$ 2,024.50 | R$ 4,049.00 | -1.70 | -2.09 | 0.86 | 26.94% | 2.33 | R$ -2.43 | R$ 10,540.25 | 2.78% | R$ -4,595.00 | R$ -5,263.50 |
| `ema_sw_5_lw_13_rr` | 1m | 4,805 | R$ -9,881.50 | R$ 2,402.50 | R$ 4,805.00 | -1.81 | -2.17 | 0.85 | 26.41% | 2.37 | R$ -2.06 | R$ 10,327.50 | 0.00% | R$ -6,178.00 | R$ -3,703.50 |
| `ema_sw_9_lw_21_rs` | 1m | 3,694 | R$ -9,848.00 | R$ 1,847.00 | R$ 3,694.00 | -1.83 | -2.17 | 0.84 | 26.72% | 2.31 | R$ -2.67 | R$ 10,500.00 | 0.00% | R$ -4,578.00 | R$ -5,270.00 |
| `ema_sw_5_lw_13_rs` | 1m | 4,424 | R$ -9,850.00 | R$ 2,212.00 | R$ 4,424.00 | -1.99 | -2.28 | 0.83 | 26.04% | 2.37 | R$ -2.23 | R$ 10,295.75 | 0.00% | R$ -6,141.00 | R$ -3,709.00 |

### Donchian breakout

| Configuration | Bars | Trades | Net P&L | Fees | Slippage | Sharpe | Sortino | Profit factor | Win rate | Payoff | Per trade | Max DD | Months > 0 | Long | Short |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `donchian_w_100_buf_20_rr` | 5m | 764 | R$ 1,350.00 | R$ 382.00 | R$ 764.00 | 0.15 | 0.21 | 1.02 | 49.21% | 1.06 | R$ 1.77 | R$ 6,052.00 | 52.78% | R$ 1,345.00 | R$ 5.00 |
| `donchian_w_100_buf_10_rr` | 5m | 784 | R$ 739.00 | R$ 392.00 | R$ 784.00 | 0.08 | 0.11 | 1.01 | 48.60% | 1.07 | R$ 0.94 | R$ 6,685.00 | 47.22% | R$ 1,150.00 | R$ -411.00 |
| `donchian_w_100_buf_0_rr` | 5m | 799 | R$ 723.50 | R$ 399.50 | R$ 799.00 | 0.08 | 0.11 | 1.01 | 48.56% | 1.07 | R$ 0.91 | R$ 6,660.50 | 47.22% | R$ 1,466.50 | R$ -743.00 |
| `donchian_w_100_buf_5_rr` | 5m | 793 | R$ 529.50 | R$ 396.50 | R$ 793.00 | 0.06 | 0.08 | 1.01 | 48.55% | 1.07 | R$ 0.67 | R$ 6,811.00 | 47.22% | R$ 1,408.00 | R$ -878.50 |
| `donchian_w_20_buf_20_rr` | 5m | 1,826 | R$ -2,914.00 | R$ 913.00 | R$ 1,826.00 | -0.27 | -0.37 | 0.97 | 41.89% | 1.35 | R$ -1.60 | R$ 7,382.00 | 41.67% | R$ -3,311.50 | R$ 397.50 |
| `donchian_w_100_buf_10_rr` | 1m | 2,233 | R$ -3,671.50 | R$ 1,116.50 | R$ 2,233.00 | -0.34 | -0.47 | 0.97 | 40.48% | 1.42 | R$ -1.64 | R$ 8,724.50 | 36.11% | R$ -3,587.00 | R$ -84.50 |
| `donchian_w_30_buf_20_rr` | 5m | 1,457 | R$ -3,892.50 | R$ 728.50 | R$ 1,457.00 | -0.35 | -0.47 | 0.96 | 44.20% | 1.21 | R$ -2.67 | R$ 8,380.50 | 44.44% | R$ -3,476.00 | R$ -416.50 |
| `donchian_w_100_buf_20_rr` | 1m | 2,041 | R$ -3,880.50 | R$ 1,020.50 | R$ 2,041.00 | -0.35 | -0.48 | 0.96 | 40.42% | 1.42 | R$ -1.90 | R$ 8,899.50 | 38.89% | R$ -3,049.50 | R$ -831.00 |
| `donchian_w_30_buf_0_rr` | 5m | 1,573 | R$ -4,523.50 | R$ 786.50 | R$ 1,573.00 | -0.41 | -0.55 | 0.95 | 43.48% | 1.24 | R$ -2.88 | R$ 9,017.50 | 44.44% | R$ -4,179.00 | R$ -344.50 |
| `donchian_w_20_buf_0_rr` | 5m | 2,047 | R$ -4,542.50 | R$ 1,023.50 | R$ 2,047.00 | -0.42 | -0.57 | 0.96 | 41.04% | 1.37 | R$ -2.22 | R$ 8,198.00 | 36.11% | R$ -4,103.50 | R$ -439.00 |
| `donchian_w_20_buf_10_rr` | 5m | 1,941 | R$ -4,732.50 | R$ 970.50 | R$ 1,941.00 | -0.43 | -0.59 | 0.95 | 41.32% | 1.36 | R$ -2.44 | R$ 9,043.50 | 38.89% | R$ -4,414.00 | R$ -318.50 |
| `donchian_w_50_buf_0_rr` | 5m | 1,186 | R$ -4,719.00 | R$ 593.00 | R$ 1,186.00 | -0.45 | -0.61 | 0.94 | 45.87% | 1.11 | R$ -3.98 | R$ 6,892.50 | 41.67% | R$ -3,704.50 | R$ -1,014.50 |
| `donchian_w_50_buf_10_rr` | 5m | 1,158 | R$ -4,824.00 | R$ 579.00 | R$ 1,158.00 | -0.46 | -0.62 | 0.94 | 45.34% | 1.13 | R$ -4.17 | R$ 7,478.50 | 38.89% | R$ -3,383.50 | R$ -1,440.50 |
| `donchian_w_20_buf_5_rr` | 5m | 1,999 | R$ -4,996.50 | R$ 999.50 | R$ 1,999.00 | -0.46 | -0.62 | 0.95 | 40.97% | 1.37 | R$ -2.50 | R$ 9,024.50 | 36.11% | R$ -4,584.00 | R$ -412.50 |
| `donchian_w_50_buf_5_rr` | 5m | 1,176 | R$ -5,275.00 | R$ 588.00 | R$ 1,176.00 | -0.50 | -0.68 | 0.94 | 45.41% | 1.12 | R$ -4.49 | R$ 7,292.50 | 38.89% | R$ -3,603.50 | R$ -1,671.50 |
| `donchian_w_30_buf_5_rr` | 5m | 1,549 | R$ -5,518.50 | R$ 774.50 | R$ 1,549.00 | -0.50 | -0.67 | 0.94 | 43.12% | 1.24 | R$ -3.56 | R$ 9,021.00 | 44.44% | R$ -4,612.50 | R$ -906.00 |
| `donchian_w_30_buf_10_rr` | 5m | 1,520 | R$ -5,668.00 | R$ 760.00 | R$ 1,520.00 | -0.51 | -0.69 | 0.94 | 42.96% | 1.25 | R$ -3.73 | R$ 9,261.00 | 44.44% | R$ -4,790.00 | R$ -878.00 |
| `donchian_w_50_buf_20_rr` | 5m | 1,134 | R$ -5,750.00 | R$ 567.00 | R$ 1,134.00 | -0.54 | -0.74 | 0.93 | 45.50% | 1.11 | R$ -5.07 | R$ 8,505.00 | 38.89% | R$ -3,704.00 | R$ -2,046.00 |
| `donchian_w_100_buf_5_rr` | 1m | 2,340 | R$ -6,592.00 | R$ 1,170.00 | R$ 2,340.00 | -0.61 | -0.82 | 0.94 | 39.62% | 1.44 | R$ -2.82 | R$ 10,882.50 | 38.89% | R$ -5,480.50 | R$ -1,111.50 |
| `donchian_w_20_buf_20_rr` | 1m | 5,899 | R$ -7,787.50 | R$ 2,949.50 | R$ 5,899.00 | -0.69 | -0.94 | 0.96 | 37.21% | 1.61 | R$ -1.32 | R$ 10,939.00 | 41.67% | R$ -4,757.00 | R$ -3,030.50 |
| `donchian_w_10_buf_20_rr` | 5m | 2,898 | R$ -8,069.00 | R$ 1,449.00 | R$ 2,898.00 | -0.74 | -0.99 | 0.94 | 38.65% | 1.49 | R$ -2.78 | R$ 12,351.00 | 38.89% | R$ -5,360.50 | R$ -2,708.50 |
| `donchian_w_50_buf_20_rr` | 1m | 3,068 | R$ -9,864.00 | R$ 1,534.00 | R$ 3,068.00 | -0.89 | -1.17 | 0.93 | 37.78% | 1.53 | R$ -3.22 | R$ 12,222.00 | 41.67% | R$ -5,325.50 | R$ -4,538.50 |
| `donchian_w_30_buf_20_rr` | 1m | 3,821 | R$ -9,915.50 | R$ 1,910.50 | R$ 3,821.00 | -0.94 | -1.23 | 0.93 | 37.11% | 1.58 | R$ -2.60 | R$ 10,710.25 | 30.56% | R$ -5,448.00 | R$ -4,467.50 |
| `donchian_w_10_buf_10_rr` | 5m | 2,722 | R$ -9,884.00 | R$ 1,361.00 | R$ 2,722.00 | -0.95 | -1.24 | 0.92 | 37.77% | 1.51 | R$ -3.63 | R$ 10,764.75 | 33.33% | R$ -5,343.50 | R$ -4,540.50 |
| `donchian_w_10_buf_5_rr` | 5m | 2,922 | R$ -9,952.00 | R$ 1,461.00 | R$ 2,922.00 | -0.95 | -1.25 | 0.92 | 37.37% | 1.54 | R$ -3.41 | R$ 10,582.75 | 30.56% | R$ -4,319.50 | R$ -5,632.50 |
| `donchian_w_10_buf_0_rr` | 5m | 2,874 | R$ -9,879.00 | R$ 1,437.00 | R$ 2,874.00 | -0.96 | -1.26 | 0.92 | 37.61% | 1.52 | R$ -3.44 | R$ 10,259.25 | 25.00% | R$ -5,406.50 | R$ -4,472.50 |
| `donchian_w_100_buf_0_rr` | 1m | 2,064 | R$ -9,937.00 | R$ 1,032.00 | R$ 2,064.00 | -0.98 | -1.30 | 0.90 | 38.86% | 1.42 | R$ -4.81 | R$ 11,274.75 | 36.11% | R$ -6,134.00 | R$ -3,803.00 |
| `donchian_w_30_buf_10_rr` | 1m | 3,746 | R$ -9,938.00 | R$ 1,873.00 | R$ 3,746.00 | -0.99 | -1.28 | 0.92 | 36.33% | 1.62 | R$ -2.65 | R$ 10,532.00 | 25.00% | R$ -4,506.50 | R$ -5,431.50 |
| `donchian_w_20_buf_0_rr` | 1m | 4,571 | R$ -9,945.50 | R$ 2,285.50 | R$ 4,571.00 | -1.04 | -1.41 | 0.92 | 35.70% | 1.66 | R$ -2.18 | R$ 10,940.25 | 13.89% | R$ -5,066.00 | R$ -4,879.50 |
| `donchian_w_30_buf_0_rr` | 1m | 3,441 | R$ -9,905.50 | R$ 1,720.50 | R$ 3,441.00 | -1.05 | -1.36 | 0.92 | 35.72% | 1.65 | R$ -2.88 | R$ 11,210.25 | 13.89% | R$ -5,348.00 | R$ -4,557.50 |
| `donchian_w_20_buf_5_rr` | 1m | 4,423 | R$ -9,847.50 | R$ 2,211.50 | R$ 4,423.00 | -1.05 | -1.42 | 0.92 | 35.77% | 1.66 | R$ -2.23 | R$ 10,267.25 | 13.89% | R$ -4,769.50 | R$ -5,078.00 |
| `donchian_w_20_buf_10_rr` | 1m | 3,982 | R$ -9,900.00 | R$ 1,991.00 | R$ 3,982.00 | -1.08 | -1.43 | 0.92 | 36.06% | 1.63 | R$ -2.49 | R$ 10,438.75 | 16.67% | R$ -4,801.00 | R$ -5,099.00 |
| `donchian_w_30_buf_5_rr` | 1m | 2,868 | R$ -9,859.00 | R$ 1,434.00 | R$ 2,868.00 | -1.11 | -1.42 | 0.91 | 35.08% | 1.68 | R$ -3.44 | R$ 10,539.00 | 13.89% | R$ -4,236.00 | R$ -5,623.00 |
| `donchian_w_50_buf_5_rr` | 1m | 1,526 | R$ -9,904.00 | R$ 763.00 | R$ 1,526.00 | -1.14 | -1.43 | 0.86 | 34.60% | 1.63 | R$ -6.49 | R$ 10,466.25 | 11.11% | R$ -4,892.00 | R$ -5,012.00 |
| `donchian_w_50_buf_10_rr` | 1m | 1,455 | R$ -9,853.50 | R$ 727.50 | R$ 1,455.00 | -1.15 | -1.44 | 0.86 | 34.98% | 1.60 | R$ -6.77 | R$ 10,731.50 | 8.33% | R$ -4,797.50 | R$ -5,056.00 |
| `donchian_w_50_buf_0_rr` | 1m | 1,115 | R$ -9,959.50 | R$ 557.50 | R$ 1,115.00 | -1.41 | -1.69 | 0.80 | 33.00% | 1.62 | R$ -8.93 | R$ 10,533.75 | 5.56% | R$ -4,439.50 | R$ -5,520.00 |
| `donchian_w_10_buf_20_rr` | 1m | 2,505 | R$ -9,894.50 | R$ 1,252.50 | R$ 2,505.00 | -1.78 | -2.13 | 0.85 | 35.65% | 1.54 | R$ -3.95 | R$ 10,510.25 | 2.78% | R$ -4,794.00 | R$ -5,100.50 |
| `donchian_w_10_buf_0_rr` | 1m | 2,749 | R$ -9,871.50 | R$ 1,374.50 | R$ 2,749.00 | -1.81 | -2.17 | 0.84 | 34.12% | 1.61 | R$ -3.59 | R$ 10,411.75 | 2.78% | R$ -5,789.50 | R$ -4,082.00 |
| `donchian_w_10_buf_5_rr` | 1m | 2,854 | R$ -9,851.00 | R$ 1,427.00 | R$ 2,854.00 | -1.85 | -2.22 | 0.85 | 34.65% | 1.59 | R$ -3.45 | R$ 10,440.25 | 2.78% | R$ -4,487.00 | R$ -5,364.00 |
| `donchian_w_10_buf_10_rr` | 1m | 2,692 | R$ -9,893.00 | R$ 1,346.00 | R$ 2,692.00 | -1.90 | -2.27 | 0.84 | 34.55% | 1.60 | R$ -3.67 | R$ 10,391.25 | 2.78% | R$ -4,373.50 | R$ -5,519.50 |

### Bollinger reversion

| Configuration | Bars | Trades | Net P&L | Fees | Slippage | Sharpe | Sortino | Profit factor | Win rate | Payoff | Per trade | Max DD | Months > 0 | Long | Short |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `bollinger_w_50_k_2p5_rr` | 5m | 1,105 | R$ 3,395.50 | R$ 552.50 | R$ 1,105.00 | 0.44 | 0.59 | 1.07 | 61.54% | 0.67 | R$ 3.07 | R$ 2,298.50 | 52.78% | R$ 2,377.00 | R$ 1,018.50 |
| `bollinger_w_50_k_1p5_rr` | 5m | 2,009 | R$ 3,400.50 | R$ 1,004.50 | R$ 2,009.00 | 0.37 | 0.51 | 1.04 | 64.71% | 0.57 | R$ 1.69 | R$ 2,869.50 | 61.11% | R$ 1,026.00 | R$ 2,374.50 |
| `bollinger_w_50_k_2_rr` | 5m | 1,542 | R$ 1,891.00 | R$ 771.00 | R$ 1,542.00 | 0.22 | 0.29 | 1.03 | 62.71% | 0.61 | R$ 1.23 | R$ 2,751.75 | 58.33% | R$ -121.50 | R$ 2,012.50 |
| `bollinger_w_30_k_1p5_rr` | 5m | 2,879 | R$ 1,149.50 | R$ 1,439.50 | R$ 2,879.00 | 0.13 | 0.18 | 1.01 | 65.68% | 0.53 | R$ 0.40 | R$ 3,239.00 | 52.78% | R$ 129.50 | R$ 1,020.00 |
| `bollinger_w_30_k_2_rr` | 5m | 2,166 | R$ 898.00 | R$ 1,083.00 | R$ 2,166.00 | 0.11 | 0.15 | 1.01 | 63.34% | 0.59 | R$ 0.41 | R$ 2,868.00 | 58.33% | R$ -918.00 | R$ 1,816.00 |
| `bollinger_w_50_k_3_rr` | 5m | 653 | R$ -34.50 | R$ 326.50 | R$ 653.00 | -0.01 | -0.01 | 1.00 | 62.17% | 0.61 | R$ -0.05 | R$ 2,680.00 | 44.44% | R$ 338.50 | R$ -373.00 |
| `bollinger_w_50_k_2_rr` | 1m | 6,970 | R$ -455.00 | R$ 3,485.00 | R$ 6,970.00 | -0.05 | -0.07 | 1.00 | 67.14% | 0.49 | R$ -0.07 | R$ 4,510.75 | 50.00% | R$ -858.50 | R$ 403.50 |
| `bollinger_w_20_k_2_rr` | 5m | 2,860 | R$ -1,072.00 | R$ 1,430.00 | R$ 2,860.00 | -0.13 | -0.17 | 0.99 | 64.34% | 0.55 | R$ -0.37 | R$ 4,445.50 | 41.67% | R$ 392.00 | R$ -1,464.00 |
| `bollinger_w_20_k_1p5_rr` | 5m | 3,833 | R$ -2,281.50 | R$ 1,916.50 | R$ 3,833.00 | -0.25 | -0.35 | 0.98 | 65.41% | 0.52 | R$ -0.60 | R$ 4,535.00 | 41.67% | R$ -2,084.00 | R$ -197.50 |
| `bollinger_w_30_k_3_rr` | 5m | 743 | R$ -1,735.50 | R$ 371.50 | R$ 743.00 | -0.30 | -0.37 | 0.95 | 60.70% | 0.61 | R$ -2.34 | R$ 2,554.50 | 44.44% | R$ -323.50 | R$ -1,412.00 |
| `bollinger_w_10_k_2p5_rr` | 1m | 3,965 | R$ -1,299.50 | R$ 1,982.50 | R$ 3,965.00 | -0.32 | -0.40 | 0.97 | 60.78% | 0.63 | R$ -0.33 | R$ 2,846.50 | 47.22% | R$ -2,140.50 | R$ 841.00 |
| `bollinger_w_50_k_2p5_rr` | 1m | 4,677 | R$ -3,065.50 | R$ 2,338.50 | R$ 4,677.00 | -0.38 | -0.50 | 0.97 | 64.79% | 0.53 | R$ -0.66 | R$ 4,948.00 | 47.22% | R$ -1,794.50 | R$ -1,271.00 |
| `bollinger_w_30_k_2p5_rr` | 5m | 1,416 | R$ -3,024.00 | R$ 708.00 | R$ 1,416.00 | -0.41 | -0.53 | 0.95 | 61.09% | 0.60 | R$ -2.14 | R$ 4,807.50 | 47.22% | R$ -2,735.00 | R$ -289.00 |
| `bollinger_w_10_k_2p5_rr` | 5m | 1,096 | R$ -2,563.00 | R$ 548.00 | R$ 1,096.00 | -0.56 | -0.68 | 0.92 | 58.67% | 0.65 | R$ -2.34 | R$ 4,190.00 | 36.11% | R$ -1,747.00 | R$ -816.00 |
| `bollinger_w_10_k_2_rr` | 5m | 3,961 | R$ -4,805.50 | R$ 1,980.50 | R$ 3,961.00 | -0.62 | -0.79 | 0.95 | 62.66% | 0.57 | R$ -1.21 | R$ 5,798.00 | 41.67% | R$ -3,491.00 | R$ -1,314.50 |
| `bollinger_w_50_k_3_rr` | 1m | 2,607 | R$ -4,202.50 | R$ 1,303.50 | R$ 2,607.00 | -0.67 | -0.84 | 0.94 | 62.41% | 0.57 | R$ -1.61 | R$ 4,950.50 | 33.33% | R$ -2,166.00 | R$ -2,036.50 |
| `bollinger_w_20_k_3_rr` | 1m | 2,255 | R$ -3,028.50 | R$ 1,127.50 | R$ 2,255.00 | -0.70 | -0.89 | 0.93 | 59.69% | 0.63 | R$ -1.34 | R$ 4,081.50 | 38.89% | R$ -2,405.00 | R$ -623.50 |
| `bollinger_w_50_k_1p5_rr` | 1m | 9,148 | R$ -7,190.00 | R$ 4,574.00 | R$ 9,148.00 | -0.75 | -0.98 | 0.96 | 68.81% | 0.43 | R$ -0.79 | R$ 8,841.50 | 38.89% | R$ -2,594.50 | R$ -4,595.50 |
| `bollinger_w_20_k_3_rr` | 5m | 692 | R$ -3,740.00 | R$ 346.00 | R$ 692.00 | -0.77 | -0.92 | 0.87 | 60.98% | 0.56 | R$ -5.40 | R$ 5,054.00 | 38.89% | R$ -2,148.00 | R$ -1,592.00 |
| `bollinger_w_10_k_1p5_rr` | 5m | 6,312 | R$ -6,837.00 | R$ 3,156.00 | R$ 6,312.00 | -0.78 | -1.01 | 0.95 | 64.89% | 0.51 | R$ -1.08 | R$ 8,031.00 | 36.11% | R$ -3,747.00 | R$ -3,090.00 |
| `bollinger_w_20_k_2p5_rr` | 5m | 1,666 | R$ -6,344.00 | R$ 833.00 | R$ 1,666.00 | -0.93 | -1.17 | 0.90 | 60.62% | 0.58 | R$ -3.81 | R$ 7,457.00 | 38.89% | R$ -1,830.00 | R$ -4,514.00 |
| `bollinger_w_30_k_3_rr` | 1m | 2,777 | R$ -5,408.50 | R$ 1,388.50 | R$ 2,777.00 | -1.02 | -1.27 | 0.91 | 60.89% | 0.58 | R$ -1.95 | R$ 6,064.50 | 36.11% | R$ -2,916.00 | R$ -2,492.50 |
| `bollinger_w_30_k_1p5_rr` | 1m | 13,290 | R$ -9,906.00 | R$ 6,645.00 | R$ 13,290.00 | -1.05 | -1.36 | 0.95 | 67.31% | 0.46 | R$ -0.75 | R$ 10,027.50 | 33.33% | R$ -4,167.00 | R$ -5,739.00 |
| `bollinger_w_30_k_2_rr` | 1m | 10,212 | R$ -9,514.00 | R$ 5,106.00 | R$ 10,212.00 | -1.07 | -1.36 | 0.94 | 65.35% | 0.50 | R$ -0.93 | R$ 9,903.50 | 27.78% | R$ -6,046.50 | R$ -3,467.50 |
| `bollinger_w_20_k_2_rr` | 1m | 12,962 | R$ -9,908.00 | R$ 6,481.00 | R$ 12,962.00 | -1.18 | -1.54 | 0.94 | 64.47% | 0.52 | R$ -0.76 | R$ 10,576.00 | 33.33% | R$ -6,391.00 | R$ -3,517.00 |
| `bollinger_w_20_k_2p5_rr` | 1m | 6,975 | R$ -8,526.50 | R$ 3,487.50 | R$ 6,975.00 | -1.25 | -1.56 | 0.92 | 62.18% | 0.56 | R$ -1.22 | R$ 9,070.50 | 33.33% | R$ -4,718.00 | R$ -3,808.50 |
| `bollinger_w_20_k_1p5_rr` | 1m | 7,973 | R$ -9,862.50 | R$ 3,986.50 | R$ 7,973.00 | -1.38 | -1.74 | 0.92 | 66.29% | 0.47 | R$ -1.24 | R$ 9,929.00 | 8.33% | R$ -5,456.00 | R$ -4,406.50 |
| `bollinger_w_30_k_2p5_rr` | 1m | 6,100 | R$ -10,252.00 | R$ 3,050.00 | R$ 6,100.00 | -1.42 | -1.76 | 0.91 | 63.20% | 0.53 | R$ -1.68 | R$ 10,318.00 | 25.00% | R$ -5,013.00 | R$ -5,239.00 |
| `bollinger_w_10_k_1p5_rr` | 1m | 12,717 | R$ -9,865.50 | R$ 6,358.50 | R$ 12,717.00 | -1.44 | -1.83 | 0.93 | 64.04% | 0.52 | R$ -0.78 | R$ 10,607.00 | 8.33% | R$ -4,904.00 | R$ -4,961.50 |
| `bollinger_w_10_k_2_rr` | 1m | 11,405 | R$ -9,850.50 | R$ 5,702.50 | R$ 11,405.00 | -1.45 | -1.80 | 0.93 | 63.00% | 0.54 | R$ -0.86 | R$ 10,160.50 | 16.67% | R$ -4,806.00 | R$ -5,044.50 |
| `bollinger_w_10_k_3_rr` | 5m | 0 | R$ 0.00 | R$ 0.00 | R$ 0.00 | n/a | n/a | n/a | n/a | n/a | n/a | R$ -0.00 | 0.00% | n/a | n/a |
| `bollinger_w_10_k_3_rr` | 1m | 0 | R$ 0.00 | R$ 0.00 | R$ 0.00 | n/a | n/a | n/a | n/a | n/a | n/a | R$ -0.00 | 0.00% | n/a | n/a |

### RSI reversion

| Configuration | Bars | Trades | Net P&L | Fees | Slippage | Sharpe | Sortino | Profit factor | Win rate | Payoff | Per trade | Max DD | Months > 0 | Long | Short |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `rsi_w_21_lo_40_up_60_rr` | 5m | 1,810 | R$ 3,800.00 | R$ 905.00 | R$ 1,810.00 | 0.53 | 0.69 | 1.07 | 68.78% | 0.48 | R$ 2.10 | R$ 2,936.75 | 55.56% | R$ 516.50 | R$ 3,283.50 |
| `rsi_w_21_lo_30_up_70_rr` | 5m | 559 | R$ -160.50 | R$ 279.50 | R$ 559.00 | -0.03 | -0.04 | 0.99 | 60.82% | 0.64 | R$ -0.29 | R$ 4,764.00 | 50.00% | R$ -2,370.00 | R$ 2,209.50 |
| `rsi_w_14_lo_40_up_60_rr` | 5m | 2,779 | R$ -683.50 | R$ 1,389.50 | R$ 2,779.00 | -0.10 | -0.12 | 0.99 | 71.36% | 0.40 | R$ -0.25 | R$ 4,134.50 | 52.78% | R$ -2,774.50 | R$ 2,091.00 |
| `rsi_w_14_lo_30_up_70_rr` | 5m | 1,149 | R$ -609.50 | R$ 574.50 | R$ 1,149.00 | -0.11 | -0.13 | 0.98 | 64.06% | 0.55 | R$ -0.53 | R$ 2,494.00 | 44.44% | R$ -364.50 | R$ -245.00 |
| `rsi_w_14_lo_30_up_70_rr` | 1m | 5,116 | R$ -2,190.00 | R$ 2,558.00 | R$ 5,116.00 | -0.37 | -0.47 | 0.97 | 66.20% | 0.50 | R$ -0.43 | R$ 4,789.50 | 50.00% | R$ -706.50 | R$ -1,483.50 |
| `rsi_w_7_lo_30_up_70_rr` | 5m | 3,274 | R$ -4,398.00 | R$ 1,637.00 | R$ 3,274.00 | -0.68 | -0.85 | 0.94 | 68.36% | 0.43 | R$ -1.34 | R$ 6,365.00 | 47.22% | R$ -2,113.00 | R$ -2,285.00 |
| `rsi_w_21_lo_20_up_80_rr` | 1m | 337 | R$ -2,045.50 | R$ 168.50 | R$ 337.00 | -0.75 | -0.85 | 0.82 | 59.94% | 0.55 | R$ -6.07 | R$ 2,789.00 | 47.22% | R$ -612.50 | R$ -1,433.00 |
| `rsi_w_21_lo_20_up_80_rr` | 5m | 65 | R$ -1,877.50 | R$ 32.50 | R$ 65.00 | -0.77 | -0.86 | 0.64 | 52.31% | 0.58 | R$ -28.88 | R$ 3,076.25 | 50.00% | R$ -202.50 | R$ -1,675.00 |
| `rsi_w_21_lo_40_up_60_rr` | 1m | 7,996 | R$ -6,019.00 | R$ 3,998.00 | R$ 7,996.00 | -0.80 | -1.03 | 0.95 | 69.80% | 0.41 | R$ -0.75 | R$ 6,775.00 | 30.56% | R$ -3,159.50 | R$ -2,859.50 |
| `rsi_w_14_lo_20_up_80_rr` | 5m | 260 | R$ -2,966.00 | R$ 130.00 | R$ 260.00 | -0.88 | -1.02 | 0.78 | 56.15% | 0.61 | R$ -11.41 | R$ 3,693.50 | 38.89% | R$ -2,081.50 | R$ -884.50 |
| `rsi_w_7_lo_40_up_60_rr` | 5m | 5,028 | R$ -6,277.00 | R$ 2,514.00 | R$ 5,028.00 | -0.96 | -1.19 | 0.92 | 72.24% | 0.35 | R$ -1.25 | R$ 8,511.50 | 44.44% | R$ -2,374.50 | R$ -3,902.50 |
| `rsi_w_7_lo_20_up_80_rr` | 5m | 1,457 | R$ -5,101.50 | R$ 728.50 | R$ 1,457.00 | -0.98 | -1.16 | 0.87 | 64.93% | 0.47 | R$ -3.50 | R$ 5,550.25 | 36.11% | R$ -3,579.50 | R$ -1,522.00 |
| `rsi_w_21_lo_30_up_70_rr` | 1m | 2,205 | R$ -5,332.50 | R$ 1,102.50 | R$ 2,205.00 | -0.99 | -1.20 | 0.89 | 62.04% | 0.55 | R$ -2.42 | R$ 7,273.25 | 38.89% | R$ -3,575.50 | R$ -1,757.00 |
| `rsi_w_7_lo_20_up_80_rr` | 1m | 6,660 | R$ -5,403.00 | R$ 3,330.00 | R$ 6,660.00 | -1.10 | -1.38 | 0.93 | 64.17% | 0.52 | R$ -0.81 | R$ 7,100.00 | 36.11% | R$ -2,105.50 | R$ -3,297.50 |
| `rsi_w_14_lo_20_up_80_rr` | 1m | 1,157 | R$ -4,350.50 | R$ 578.50 | R$ 1,157.00 | -1.19 | -1.38 | 0.84 | 58.69% | 0.59 | R$ -3.76 | R$ 5,103.50 | 44.44% | R$ -2,871.00 | R$ -1,479.50 |
| `rsi_w_14_lo_40_up_60_rr` | 1m | 7,814 | R$ -9,848.00 | R$ 3,907.00 | R$ 7,814.00 | -1.71 | -2.12 | 0.90 | 70.59% | 0.37 | R$ -1.26 | R$ 9,903.00 | 11.11% | R$ -6,000.50 | R$ -3,847.50 |
| `rsi_w_7_lo_30_up_70_rr` | 1m | 6,789 | R$ -9,952.50 | R$ 3,394.50 | R$ 6,789.00 | -1.97 | -2.35 | 0.87 | 67.48% | 0.42 | R$ -1.47 | R$ 10,313.00 | 2.78% | R$ -5,654.50 | R$ -4,298.00 |
| `rsi_w_7_lo_40_up_60_rr` | 1m | 7,310 | R$ -9,850.00 | R$ 3,655.00 | R$ 7,310.00 | -2.32 | -2.72 | 0.84 | 70.78% | 0.35 | R$ -1.35 | R$ 9,918.25 | 2.78% | R$ -4,276.50 | R$ -5,573.50 |

### Opening range breakout

| Configuration | Bars | Trades | Net P&L | Fees | Slippage | Sharpe | Sortino | Profit factor | Win rate | Payoff | Per trade | Max DD | Months > 0 | Long | Short |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `orb_rm_10_buf_10_me_1_sl_150_tp_150` | 1m | 716 | R$ -167.00 | R$ 358.00 | R$ 716.00 | -0.12 | -0.16 | 0.98 | 51.26% | 0.94 | R$ -0.23 | R$ 1,275.00 | 47.22% | R$ 16.00 | R$ -183.00 |
| `orb_rm_10_buf_0_me_1_sl_150_tp_150` | 1m | 716 | R$ -228.00 | R$ 358.00 | R$ 716.00 | -0.16 | -0.22 | 0.98 | 51.12% | 0.94 | R$ -0.32 | R$ 1,279.00 | 47.22% | R$ -106.00 | R$ -122.00 |
| `orb_rm_10_buf_5_me_1_sl_150_tp_150` | 1m | 716 | R$ -289.00 | R$ 358.00 | R$ 716.00 | -0.21 | -0.28 | 0.97 | 50.98% | 0.94 | R$ -0.40 | R$ 1,397.00 | 47.22% | R$ -137.50 | R$ -151.50 |
| `orb_rm_5_buf_20_me_1_sl_150_tp_150` | 1m | 716 | R$ -411.00 | R$ 358.00 | R$ 716.00 | -0.29 | -0.40 | 0.96 | 50.70% | 0.94 | R$ -0.57 | R$ 1,280.25 | 41.67% | R$ -316.50 | R$ -94.50 |
| `orb_rm_5_buf_10_me_1_sl_150_tp_150` | 1m | 716 | R$ -472.00 | R$ 358.00 | R$ 716.00 | -0.34 | -0.46 | 0.96 | 50.56% | 0.94 | R$ -0.66 | R$ 1,596.50 | 41.67% | R$ -314.50 | R$ -157.50 |
| `orb_rm_5_buf_5_me_1_sl_150_tp_150` | 1m | 716 | R$ -533.00 | R$ 358.00 | R$ 716.00 | -0.38 | -0.52 | 0.95 | 50.42% | 0.94 | R$ -0.74 | R$ 1,846.50 | 44.44% | R$ -436.50 | R$ -96.50 |
| `orb_rm_5_buf_0_me_1_sl_150_tp_150` | 5m | 744 | R$ -622.00 | R$ 372.00 | R$ 744.00 | -0.43 | -0.60 | 0.95 | 50.27% | 0.94 | R$ -0.84 | R$ 1,732.75 | 44.44% | R$ -283.50 | R$ -338.50 |
| `orb_rm_5_buf_5_me_1_sl_150_tp_150` | 5m | 744 | R$ -622.00 | R$ 372.00 | R$ 744.00 | -0.43 | -0.60 | 0.95 | 50.27% | 0.94 | R$ -0.84 | R$ 1,610.75 | 50.00% | R$ -252.00 | R$ -370.00 |
| `orb_rm_10_buf_20_me_1_sl_150_tp_150` | 1m | 716 | R$ -655.00 | R$ 358.00 | R$ 716.00 | -0.47 | -0.64 | 0.94 | 50.14% | 0.94 | R$ -0.91 | R$ 1,668.50 | 47.22% | R$ -322.50 | R$ -332.50 |
| `orb_rm_5_buf_0_me_1_sl_150_tp_150` | 1m | 716 | R$ -777.00 | R$ 358.00 | R$ 716.00 | -0.55 | -0.76 | 0.93 | 49.86% | 0.94 | R$ -1.09 | R$ 1,974.50 | 41.67% | R$ -466.00 | R$ -311.00 |
| `orb_rm_5_buf_10_me_1_sl_150_tp_150` | 5m | 744 | R$ -1,049.00 | R$ 372.00 | R$ 744.00 | -0.73 | -0.99 | 0.91 | 49.33% | 0.94 | R$ -1.41 | R$ 1,821.00 | 44.44% | R$ -494.00 | R$ -555.00 |
| `orb_rm_5_buf_20_me_1_sl_150_tp_150` | 5m | 744 | R$ -1,354.00 | R$ 372.00 | R$ 744.00 | -0.94 | -1.28 | 0.89 | 48.66% | 0.94 | R$ -1.82 | R$ 2,020.75 | 41.67% | R$ -832.50 | R$ -521.50 |
| `orb_rm_15_buf_0_me_1_sl_150_tp_150` | 1m | 716 | R$ -1,509.00 | R$ 358.00 | R$ 716.00 | -1.07 | -1.44 | 0.87 | 48.18% | 0.94 | R$ -2.11 | R$ 2,106.25 | 41.67% | R$ -757.50 | R$ -751.50 |
| `orb_rm_10_buf_0_me_1_sl_150_tp_150` | 5m | 744 | R$ -1,720.00 | R$ 372.00 | R$ 744.00 | -1.20 | -1.61 | 0.86 | 47.85% | 0.94 | R$ -2.31 | R$ 2,396.25 | 44.44% | R$ -1,023.50 | R$ -696.50 |
| `orb_rm_15_buf_5_me_1_sl_150_tp_150` | 1m | 716 | R$ -1,753.00 | R$ 358.00 | R$ 716.00 | -1.25 | -1.67 | 0.85 | 47.63% | 0.94 | R$ -2.45 | R$ 2,228.25 | 47.22% | R$ -724.00 | R$ -1,029.00 |
| `orb_rm_15_buf_10_me_1_sl_150_tp_150` | 1m | 716 | R$ -1,814.00 | R$ 358.00 | R$ 716.00 | -1.29 | -1.72 | 0.85 | 47.49% | 0.94 | R$ -2.53 | R$ 2,289.25 | 47.22% | R$ -568.50 | R$ -1,245.50 |
| `orb_rm_10_buf_20_me_1_sl_150_tp_150` | 5m | 743 | R$ -1,932.50 | R$ 371.50 | R$ 743.00 | -1.35 | -1.80 | 0.84 | 47.38% | 0.94 | R$ -2.60 | R$ 2,241.75 | 36.11% | R$ -1,387.50 | R$ -545.00 |
| `orb_rm_10_buf_5_me_1_sl_150_tp_150` | 5m | 744 | R$ -1,964.00 | R$ 372.00 | R$ 744.00 | -1.37 | -1.83 | 0.84 | 47.31% | 0.94 | R$ -2.64 | R$ 2,459.25 | 41.67% | R$ -1,053.00 | R$ -911.00 |
| `orb_rm_15_buf_20_me_1_sl_150_tp_150` | 1m | 716 | R$ -2,058.00 | R$ 358.00 | R$ 716.00 | -1.46 | -1.94 | 0.83 | 46.93% | 0.94 | R$ -2.87 | R$ 2,678.75 | 44.44% | R$ -594.00 | R$ -1,464.00 |
| `orb_rm_10_buf_10_me_1_sl_150_tp_150` | 5m | 744 | R$ -2,208.00 | R$ 372.00 | R$ 744.00 | -1.54 | -2.04 | 0.82 | 46.77% | 0.94 | R$ -2.97 | R$ 2,582.25 | 36.11% | R$ -1,324.50 | R$ -883.50 |
| `orb_rm_15_buf_0_me_1_sl_150_tp_150` | 5m | 744 | R$ -2,391.00 | R$ 372.00 | R$ 744.00 | -1.67 | -2.20 | 0.81 | 46.37% | 0.94 | R$ -3.21 | R$ 2,815.00 | 36.11% | R$ -1,139.50 | R$ -1,251.50 |
| `orb_rm_60_buf_0_me_1_sl_150_tp_150` | 1m | 706 | R$ -2,379.00 | R$ 353.00 | R$ 706.00 | -1.71 | -2.25 | 0.80 | 46.18% | 0.93 | R$ -3.37 | R$ 2,540.00 | 38.89% | R$ -2,091.50 | R$ -287.50 |
| `orb_rm_15_buf_20_me_1_sl_150_tp_150` | 5m | 742 | R$ -2,450.00 | R$ 371.00 | R$ 742.00 | -1.71 | -2.26 | 0.81 | 46.23% | 0.94 | R$ -3.30 | R$ 2,826.25 | 41.67% | R$ -1,348.00 | R$ -1,102.00 |
| `orb_rm_30_buf_0_me_1_sl_150_tp_150` | 1m | 715 | R$ -2,453.50 | R$ 357.50 | R$ 715.00 | -1.75 | -2.30 | 0.80 | 46.01% | 0.94 | R$ -3.43 | R$ 3,061.00 | 36.11% | R$ -1,267.00 | R$ -1,186.50 |
| `orb_rm_15_buf_10_me_1_sl_150_tp_150` | 5m | 744 | R$ -2,513.00 | R$ 372.00 | R$ 744.00 | -1.76 | -2.31 | 0.80 | 46.10% | 0.94 | R$ -3.38 | R$ 2,818.50 | 33.33% | R$ -1,289.00 | R$ -1,224.00 |
| `orb_rm_15_buf_5_me_1_sl_150_tp_150` | 5m | 744 | R$ -2,574.00 | R$ 372.00 | R$ 744.00 | -1.80 | -2.36 | 0.80 | 45.97% | 0.94 | R$ -3.46 | R$ 2,879.50 | 33.33% | R$ -1,230.00 | R$ -1,344.00 |
| `orb_rm_30_buf_20_me_1_sl_150_tp_150` | 1m | 715 | R$ -2,575.50 | R$ 357.50 | R$ 715.00 | -1.84 | -2.41 | 0.79 | 45.73% | 0.94 | R$ -3.60 | R$ 2,878.00 | 30.56% | R$ -1,082.00 | R$ -1,493.50 |
| `orb_rm_30_buf_10_me_1_sl_150_tp_150` | 1m | 715 | R$ -2,575.50 | R$ 357.50 | R$ 715.00 | -1.84 | -2.41 | 0.79 | 45.73% | 0.94 | R$ -3.60 | R$ 2,939.00 | 36.11% | R$ -987.50 | R$ -1,588.00 |
| `orb_rm_60_buf_10_me_1_sl_150_tp_150` | 1m | 705 | R$ -2,626.50 | R$ 352.50 | R$ 705.00 | -1.89 | -2.47 | 0.78 | 45.53% | 0.94 | R$ -3.73 | R$ 2,726.50 | 33.33% | R$ -1,721.50 | R$ -905.00 |
| `orb_rm_60_buf_5_me_1_sl_150_tp_150` | 1m | 705 | R$ -2,626.50 | R$ 352.50 | R$ 705.00 | -1.89 | -2.47 | 0.78 | 45.53% | 0.94 | R$ -3.73 | R$ 2,787.50 | 36.11% | R$ -2,028.50 | R$ -598.00 |
| `orb_rm_30_buf_5_me_1_sl_150_tp_150` | 1m | 715 | R$ -2,758.50 | R$ 357.50 | R$ 715.00 | -1.97 | -2.57 | 0.78 | 45.31% | 0.94 | R$ -3.86 | R$ 3,156.50 | 36.11% | R$ -1,328.00 | R$ -1,430.50 |
| `orb_rm_60_buf_0_me_1_sl_150_tp_150` | 5m | 733 | R$ -2,802.50 | R$ 366.50 | R$ 733.00 | -1.98 | -2.58 | 0.78 | 45.43% | 0.93 | R$ -3.82 | R$ 3,170.00 | 30.56% | R$ -2,253.00 | R$ -549.50 |
| `orb_rm_30_buf_10_me_1_sl_150_tp_150` | 5m | 743 | R$ -2,847.50 | R$ 371.50 | R$ 743.00 | -1.99 | -2.60 | 0.78 | 45.36% | 0.94 | R$ -3.83 | R$ 3,238.50 | 33.33% | R$ -1,767.00 | R$ -1,080.50 |
| `orb_rm_30_buf_20_me_1_sl_150_tp_150` | 5m | 741 | R$ -2,845.50 | R$ 370.50 | R$ 741.00 | -2.00 | -2.60 | 0.78 | 45.34% | 0.94 | R$ -3.84 | R$ 3,192.50 | 33.33% | R$ -1,737.50 | R$ -1,108.00 |
| `orb_rm_30_buf_0_me_1_sl_150_tp_150` | 5m | 743 | R$ -2,969.50 | R$ 371.50 | R$ 743.00 | -2.08 | -2.71 | 0.77 | 45.09% | 0.94 | R$ -4.00 | R$ 3,238.50 | 33.33% | R$ -1,861.50 | R$ -1,108.00 |
| `orb_rm_60_buf_20_me_1_sl_150_tp_150` | 1m | 704 | R$ -2,961.00 | R$ 352.00 | R$ 704.00 | -2.13 | -2.76 | 0.76 | 44.74% | 0.94 | R$ -4.21 | R$ 3,040.25 | 33.33% | R$ -1,873.00 | R$ -1,088.00 |
| `orb_rm_30_buf_5_me_1_sl_150_tp_150` | 5m | 743 | R$ -3,091.50 | R$ 371.50 | R$ 743.00 | -2.17 | -2.81 | 0.76 | 44.82% | 0.94 | R$ -4.16 | R$ 3,421.50 | 30.56% | R$ -1,891.00 | R$ -1,200.50 |
| `orb_rm_60_buf_5_me_1_sl_150_tp_150` | 5m | 733 | R$ -3,109.50 | R$ 366.50 | R$ 733.00 | -2.20 | -2.85 | 0.76 | 44.75% | 0.93 | R$ -4.24 | R$ 3,477.00 | 30.56% | R$ -2,127.00 | R$ -982.50 |
| `orb_rm_60_buf_10_me_1_sl_150_tp_150` | 5m | 732 | R$ -3,444.00 | R$ 366.00 | R$ 732.00 | -2.44 | -3.13 | 0.73 | 43.99% | 0.93 | R$ -4.70 | R$ 3,811.50 | 30.56% | R$ -2,247.00 | R$ -1,197.00 |
| `orb_rm_60_buf_20_me_1_sl_150_tp_150` | 5m | 730 | R$ -3,445.00 | R$ 365.00 | R$ 730.00 | -2.44 | -3.14 | 0.73 | 43.84% | 0.94 | R$ -4.72 | R$ 3,812.50 | 25.00% | R$ -2,217.50 | R$ -1,227.50 |

### Opening gap reversal

| Configuration | Bars | Trades | Net P&L | Fees | Slippage | Sharpe | Sortino | Profit factor | Win rate | Payoff | Per trade | Max DD | Months > 0 | Long | Short |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `opening_gap_mg_1000_me_1_sl_150_tp_150` | 5m | 51 | R$ -81.50 | R$ 25.50 | R$ 51.00 | -0.22 | -0.29 | 0.90 | 49.02% | 0.94 | R$ -1.60 | R$ 244.50 | 25.00% | R$ -181.50 | R$ 100.00 |
| `opening_gap_mg_500_me_1_sl_150_tp_150` | 5m | 213 | R$ -304.50 | R$ 106.50 | R$ 213.00 | -0.40 | -0.54 | 0.91 | 49.30% | 0.94 | R$ -1.43 | R$ 627.00 | 38.89% | R$ -41.00 | R$ -263.50 |
| `opening_gap_mg_1000_me_1_sl_150_tp_150` | 1m | 34 | R$ -217.00 | R$ 17.00 | R$ 34.00 | -0.70 | -0.89 | 0.66 | 41.18% | 0.94 | R$ -6.38 | R$ 325.00 | 11.11% | R$ -138.00 | R$ -79.00 |
| `opening_gap_mg_300_me_1_sl_150_tp_150` | 5m | 388 | R$ -815.00 | R$ 194.00 | R$ 388.00 | -0.79 | -1.06 | 0.87 | 48.20% | 0.94 | R$ -2.10 | R$ 1,426.50 | 44.44% | R$ -282.50 | R$ -532.50 |
| `opening_gap_mg_200_me_1_sl_150_tp_150` | 5m | 510 | R$ -1,303.00 | R$ 255.00 | R$ 510.00 | -1.10 | -1.47 | 0.85 | 47.45% | 0.94 | R$ -2.55 | R$ 1,872.50 | 38.89% | R$ -281.50 | R$ -1,021.50 |
| `opening_gap_mg_100_me_1_sl_150_tp_150` | 5m | 626 | R$ -1,846.00 | R$ 313.00 | R$ 626.00 | -1.40 | -1.86 | 0.82 | 46.81% | 0.94 | R$ -2.95 | R$ 2,253.75 | 41.67% | R$ -554.00 | R$ -1,292.00 |
| `opening_gap_mg_100_me_1_sl_150_tp_150` | 1m | 601 | R$ -2,644.50 | R$ 300.50 | R$ 601.00 | -2.06 | -2.66 | 0.75 | 44.43% | 0.94 | R$ -4.40 | R$ 2,829.25 | 25.00% | R$ -1,667.50 | R$ -977.00 |
| `opening_gap_mg_300_me_1_sl_150_tp_150` | 1m | 366 | R$ -2,501.00 | R$ 183.00 | R$ 366.00 | -2.50 | -3.12 | 0.64 | 40.44% | 0.94 | R$ -6.83 | R$ 2,615.00 | 22.22% | R$ -1,579.00 | R$ -922.00 |
| `opening_gap_mg_200_me_1_sl_150_tp_150` | 1m | 486 | R$ -2,987.00 | R$ 243.00 | R$ 486.00 | -2.59 | -3.26 | 0.67 | 41.56% | 0.94 | R$ -6.15 | R$ 3,130.50 | 16.67% | R$ -1,578.00 | R$ -1,409.00 |
| `opening_gap_mg_500_me_1_sl_150_tp_150` | 1m | 194 | R$ -2,085.00 | R$ 97.00 | R$ 194.00 | -2.86 | -3.39 | 0.48 | 34.02% | 0.94 | R$ -10.75 | R$ 2,171.50 | 5.56% | R$ -942.00 | R$ -1,143.00 |

## Candidates (development only, not validated)

Rule: eligible runs have status `ok`, at least 200 trades and a share of profitable months of at least 0%. Score = median `sharpe` of the configuration and its neighbours one step away on the strategy's two main parameters (windows; window and buffer, width or threshold; range and buffer; minimum gap), other settings equal, which favours plateaus over isolated peaks. Top 1 per strategy and bar size.

| Configuration | Bars | Trades | Net P&L | Fees | Slippage | Sharpe | Sortino | Profit factor | Win rate | Payoff | Per trade | Max DD | Months > 0 | Long | Short |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `moving_average_sw_50_lw_200_rr` | 5m | 448 | R$ 3,620.00 | R$ 224.00 | R$ 448.00 | 0.69 | 1.03 | 1.16 | 51.12% | 1.11 | R$ 8.08 | R$ 1,831.00 | 58.33% | R$ 4,264.50 | R$ -644.50 |
| `rsi_w_21_lo_40_up_60_rr` | 5m | 1,810 | R$ 3,800.00 | R$ 905.00 | R$ 1,810.00 | 0.53 | 0.69 | 1.07 | 68.78% | 0.48 | R$ 2.10 | R$ 2,936.75 | 55.56% | R$ 516.50 | R$ 3,283.50 |
| `bollinger_w_50_k_2_rr` | 5m | 1,542 | R$ 1,891.00 | R$ 771.00 | R$ 1,542.00 | 0.22 | 0.29 | 1.03 | 62.71% | 0.61 | R$ 1.23 | R$ 2,751.75 | 58.33% | R$ -121.50 | R$ 2,012.50 |
| `donchian_w_100_buf_20_rr` | 5m | 764 | R$ 1,350.00 | R$ 382.00 | R$ 764.00 | 0.15 | 0.21 | 1.02 | 49.21% | 1.06 | R$ 1.77 | R$ 6,052.00 | 52.78% | R$ 1,345.00 | R$ 5.00 |
| `moving_average_sw_50_lw_200_rs` | 1m | 1,363 | R$ -2,884.50 | R$ 681.50 | R$ 1,363.00 | -0.53 | -0.73 | 0.93 | 36.90% | 1.59 | R$ -2.12 | R$ 4,394.50 | 41.67% | R$ 275.00 | R$ -3,159.50 |
| `orb_rm_5_buf_5_me_1_sl_150_tp_150` | 1m | 716 | R$ -533.00 | R$ 358.00 | R$ 716.00 | -0.38 | -0.52 | 0.95 | 50.42% | 0.94 | R$ -0.74 | R$ 1,846.50 | 44.44% | R$ -436.50 | R$ -96.50 |
| `opening_gap_mg_500_me_1_sl_150_tp_150` | 5m | 213 | R$ -304.50 | R$ 106.50 | R$ 213.00 | -0.40 | -0.54 | 0.91 | 49.30% | 0.94 | R$ -1.43 | R$ 627.00 | 38.89% | R$ -41.00 | R$ -263.50 |
| `ema_sw_20_lw_50_rs` | 5m | 590 | R$ -1,659.00 | R$ 295.00 | R$ 590.00 | -0.46 | -0.67 | 0.91 | 40.00% | 1.37 | R$ -2.81 | R$ 2,019.00 | 44.44% | R$ -799.00 | R$ -860.00 |
| `donchian_w_100_buf_20_rr` | 1m | 2,041 | R$ -3,880.50 | R$ 1,020.50 | R$ 2,041.00 | -0.35 | -0.48 | 0.96 | 40.42% | 1.42 | R$ -1.90 | R$ 8,899.50 | 38.89% | R$ -3,049.50 | R$ -831.00 |
| `rsi_w_21_lo_30_up_70_rr` | 1m | 2,205 | R$ -5,332.50 | R$ 1,102.50 | R$ 2,205.00 | -0.99 | -1.20 | 0.89 | 62.04% | 0.55 | R$ -2.42 | R$ 7,273.25 | 38.89% | R$ -3,575.50 | R$ -1,757.00 |
| `orb_rm_5_buf_0_me_1_sl_150_tp_150` | 5m | 744 | R$ -622.00 | R$ 372.00 | R$ 744.00 | -0.43 | -0.60 | 0.95 | 50.27% | 0.94 | R$ -0.84 | R$ 1,732.75 | 44.44% | R$ -283.50 | R$ -338.50 |
| `bollinger_w_50_k_3_rr` | 1m | 2,607 | R$ -4,202.50 | R$ 1,303.50 | R$ 2,607.00 | -0.67 | -0.84 | 0.94 | 62.41% | 0.57 | R$ -1.61 | R$ 4,950.50 | 33.33% | R$ -2,166.00 | R$ -2,036.50 |
| `ema_sw_20_lw_50_rr` | 1m | 5,126 | R$ -9,858.00 | R$ 2,563.00 | R$ 5,126.00 | -1.03 | -1.37 | 0.92 | 27.60% | 2.42 | R$ -1.92 | R$ 10,625.75 | 16.67% | R$ -4,152.50 | R$ -5,705.50 |
| `opening_gap_mg_100_me_1_sl_150_tp_150` | 1m | 601 | R$ -2,644.50 | R$ 300.50 | R$ 601.00 | -2.06 | -2.66 | 0.75 | 44.43% | 0.94 | R$ -4.40 | R$ 2,829.25 | 25.00% | R$ -1,667.50 | R$ -977.00 |

| Configuration | Bars | Score |
| --- | ---: | ---: |
| `moving_average_sw_50_lw_200_rr` | 5m | 0.59 |
| `rsi_w_21_lo_40_up_60_rr` | 5m | 0.22 |
| `bollinger_w_50_k_2_rr` | 5m | 0.17 |
| `donchian_w_100_buf_20_rr` | 5m | -0.19 |
| `moving_average_sw_50_lw_200_rs` | 1m | -0.19 |
| `orb_rm_5_buf_5_me_1_sl_150_tp_150` | 1m | -0.27 |
| `opening_gap_mg_500_me_1_sl_150_tp_150` | 5m | -0.40 |
| `ema_sw_20_lw_50_rs` | 5m | -0.40 |
| `donchian_w_100_buf_20_rr` | 1m | -0.62 |
| `rsi_w_21_lo_30_up_70_rr` | 1m | -0.68 |
| `orb_rm_5_buf_0_me_1_sl_150_tp_150` | 5m | -0.82 |
| `bollinger_w_50_k_3_rr` | 1m | -0.84 |
| `ema_sw_20_lw_50_rr` | 1m | -1.30 |
| `opening_gap_mg_100_me_1_sl_150_tp_150` | 1m | -2.33 |

Frozen selection for later validation: `selection.json` (written before any validation or holdout run).

## Stop / target grid: moving_average_sw_50_lw_200_rr (5m)

| Configuration | Bars | Trades | Net P&L | Fees | Slippage | Sharpe | Sortino | Profit factor | Win rate | Payoff | Per trade | Max DD | Months > 0 | Long | Short |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `moving_average_sw_50_lw_200_rr_sl_200_tp_500` | 5m | 448 | R$ 2,648.00 | R$ 224.00 | R$ 448.00 | 1.18 | 2.09 | 1.24 | 37.05% | 2.10 | R$ 5.91 | R$ 999.50 | 66.67% | R$ 858.50 | R$ 1,789.50 |
| `moving_average_sw_50_lw_200_rr_sl_200` | 5m | 448 | R$ 4,059.00 | R$ 224.00 | R$ 448.00 | 1.17 | 2.90 | 1.32 | 29.24% | 3.20 | R$ 9.06 | R$ 1,306.75 | 58.33% | R$ 1,648.50 | R$ 2,410.50 |
| `moving_average_sw_50_lw_200_rr_sl_300` | 5m | 448 | R$ 4,024.00 | R$ 224.00 | R$ 448.00 | 1.03 | 2.16 | 1.26 | 36.61% | 2.17 | R$ 8.98 | R$ 1,300.25 | 61.11% | R$ 2,909.50 | R$ 1,114.50 |
| `moving_average_sw_50_lw_200_rr_sl_300_tp_100` | 5m | 448 | R$ 1,161.00 | R$ 224.00 | R$ 448.00 | 0.97 | 1.17 | 1.21 | 77.68% | 0.35 | R$ 2.59 | R$ 481.75 | 72.22% | R$ 310.50 | R$ 850.50 |
| `moving_average_sw_50_lw_200_rr_sl_500` | 5m | 448 | R$ 4,197.00 | R$ 224.00 | R$ 448.00 | 0.94 | 1.68 | 1.22 | 45.54% | 1.45 | R$ 9.37 | R$ 1,331.00 | 66.67% | R$ 3,815.50 | R$ 381.50 |
| `moving_average_sw_50_lw_200_rr_sl_300_tp_500` | 5m | 448 | R$ 2,398.00 | R$ 224.00 | R$ 448.00 | 0.92 | 1.43 | 1.18 | 44.64% | 1.46 | R$ 5.35 | R$ 1,150.25 | 58.33% | R$ 1,424.50 | R$ 973.50 |
| `moving_average_sw_50_lw_200_rr_sl_500_tp_500` | 5m | 448 | R$ 2,858.00 | R$ 224.00 | R$ 448.00 | 0.92 | 1.28 | 1.18 | 53.79% | 1.01 | R$ 6.38 | R$ 1,384.75 | 66.67% | R$ 2,147.50 | R$ 710.50 |
| `moving_average_sw_50_lw_200_rr_sl_150_tp_500` | 5m | 448 | R$ 1,621.00 | R$ 224.00 | R$ 448.00 | 0.81 | 1.55 | 1.17 | 29.69% | 2.77 | R$ 3.62 | R$ 702.75 | 69.44% | R$ 186.50 | R$ 1,434.50 |
| `moving_average_sw_50_lw_200_rr_sl_150` | 5m | 448 | R$ 2,252.00 | R$ 224.00 | R$ 448.00 | 0.77 | 1.97 | 1.21 | 22.77% | 4.11 | R$ 5.03 | R$ 1,127.25 | 55.56% | R$ 642.50 | R$ 1,609.50 |
| `moving_average_sw_50_lw_200_rr_tp_500` | 5m | 448 | R$ 2,799.00 | R$ 224.00 | R$ 448.00 | 0.76 | 0.96 | 1.15 | 59.15% | 0.80 | R$ 6.25 | R$ 1,737.50 | 58.33% | R$ 2,876.50 | R$ -77.50 |
| `moving_average_sw_50_lw_200_rr` | 5m | 448 | R$ 3,620.00 | R$ 224.00 | R$ 448.00 | 0.69 | 1.03 | 1.16 | 51.12% | 1.11 | R$ 8.08 | R$ 1,831.00 | 58.33% | R$ 4,264.50 | R$ -644.50 |
| `moving_average_sw_50_lw_200_rr_sl_300_tp_150` | 5m | 448 | R$ 1,019.00 | R$ 224.00 | R$ 448.00 | 0.67 | 0.84 | 1.13 | 68.53% | 0.52 | R$ 2.27 | R$ 533.25 | 63.89% | R$ 315.50 | R$ 703.50 |
| `moving_average_sw_50_lw_200_rr_tp_100` | 5m | 448 | R$ 1,194.00 | R$ 224.00 | R$ 448.00 | 0.67 | 0.73 | 1.19 | 85.94% | 0.19 | R$ 2.67 | R$ 815.50 | 58.33% | R$ 649.50 | R$ 544.50 |
| `moving_average_sw_50_lw_200_rr_sl_200_tp_150` | 5m | 448 | R$ 748.00 | R$ 224.00 | R$ 448.00 | 0.58 | 0.79 | 1.11 | 60.49% | 0.72 | R$ 1.67 | R$ 640.00 | 61.11% | R$ 106.50 | R$ 641.50 |
| `moving_average_sw_50_lw_200_rr_tp_150` | 5m | 448 | R$ 1,283.00 | R$ 224.00 | R$ 448.00 | 0.58 | 0.66 | 1.14 | 79.24% | 0.30 | R$ 2.86 | R$ 912.75 | 66.67% | R$ 592.50 | R$ 690.50 |
| `moving_average_sw_50_lw_200_rr_sl_200_tp_200` | 5m | 448 | R$ 799.00 | R$ 224.00 | R$ 448.00 | 0.56 | 0.79 | 1.10 | 53.12% | 0.97 | R$ 1.78 | R$ 600.25 | 52.78% | R$ 304.50 | R$ 494.50 |
| `moving_average_sw_50_lw_200_rr_sl_300_tp_200` | 5m | 448 | R$ 944.00 | R$ 224.00 | R$ 448.00 | 0.56 | 0.73 | 1.10 | 61.16% | 0.70 | R$ 2.11 | R$ 597.50 | 58.33% | R$ 597.50 | R$ 346.50 |
| `moving_average_sw_50_lw_200_rr_sl_50` | 5m | 448 | R$ 1,098.00 | R$ 224.00 | R$ 448.00 | 0.55 | 2.32 | 1.24 | 9.38% | 11.94 | R$ 2.45 | R$ 787.75 | 47.22% | R$ 536.50 | R$ 561.50 |
| `moving_average_sw_50_lw_200_rr_sl_200_tp_100` | 5m | 448 | R$ 563.00 | R$ 224.00 | R$ 448.00 | 0.54 | 0.67 | 1.10 | 69.64% | 0.48 | R$ 1.26 | R$ 605.00 | 61.11% | R$ 4.50 | R$ 558.50 |
| `moving_average_sw_50_lw_200_rr_tp_50` | 5m | 448 | R$ 604.00 | R$ 224.00 | R$ 448.00 | 0.50 | 0.53 | 1.18 | 92.63% | 0.09 | R$ 1.35 | R$ 777.25 | 66.67% | R$ 299.50 | R$ 304.50 |
| `moving_average_sw_50_lw_200_rr_tp_200` | 5m | 448 | R$ 1,078.00 | R$ 224.00 | R$ 448.00 | 0.44 | 0.51 | 1.09 | 73.21% | 0.40 | R$ 2.41 | R$ 912.50 | 52.78% | R$ 931.50 | R$ 146.50 |
| `moving_average_sw_50_lw_200_rr_sl_100` | 5m | 448 | R$ 1,063.00 | R$ 224.00 | R$ 448.00 | 0.43 | 1.25 | 1.13 | 15.40% | 6.22 | R$ 2.37 | R$ 960.75 | 47.22% | R$ 752.50 | R$ 310.50 |
| `moving_average_sw_50_lw_200_rr_sl_100_tp_500` | 5m | 448 | R$ 640.00 | R$ 224.00 | R$ 448.00 | 0.38 | 0.80 | 1.08 | 20.76% | 4.14 | R$ 1.43 | R$ 759.25 | 52.78% | R$ 315.50 | R$ 324.50 |
| `moving_average_sw_50_lw_200_rr_sl_150_tp_200` | 5m | 448 | R$ 383.00 | R$ 224.00 | R$ 448.00 | 0.31 | 0.45 | 1.05 | 45.54% | 1.26 | R$ 0.85 | R$ 385.00 | 55.56% | R$ -169.50 | R$ 552.50 |
| `moving_average_sw_50_lw_200_rr_sl_150_tp_150` | 5m | 448 | R$ 320.00 | R$ 224.00 | R$ 448.00 | 0.28 | 0.40 | 1.05 | 52.68% | 0.94 | R$ 0.71 | R$ 395.75 | 50.00% | R$ -277.50 | R$ 597.50 |
| `moving_average_sw_50_lw_200_rr_sl_500_tp_100` | 5m | 448 | R$ 423.00 | R$ 224.00 | R$ 448.00 | 0.27 | 0.31 | 1.06 | 81.70% | 0.24 | R$ 0.94 | R$ 681.75 | 58.33% | R$ -298.50 | R$ 721.50 |
| `moving_average_sw_50_lw_200_rr_sl_300_tp_50` | 5m | 448 | R$ 218.00 | R$ 224.00 | R$ 448.00 | 0.25 | 0.28 | 1.06 | 86.83% | 0.16 | R$ 0.49 | R$ 416.00 | 55.56% | R$ 74.50 | R$ 143.50 |
| `moving_average_sw_50_lw_200_rr_sl_150_tp_100` | 5m | 448 | R$ 162.00 | R$ 224.00 | R$ 448.00 | 0.18 | 0.23 | 1.03 | 62.28% | 0.62 | R$ 0.36 | R$ 522.00 | 50.00% | R$ -206.50 | R$ 368.50 |
| `moving_average_sw_50_lw_200_rr_sl_500_tp_150` | 5m | 448 | R$ 328.00 | R$ 224.00 | R$ 448.00 | 0.17 | 0.20 | 1.04 | 74.33% | 0.36 | R$ 0.73 | R$ 748.75 | 66.67% | R$ -108.50 | R$ 436.50 |
| `moving_average_sw_50_lw_200_rr_tp_300` | 5m | 448 | R$ 555.00 | R$ 224.00 | R$ 448.00 | 0.17 | 0.20 | 1.04 | 66.07% | 0.53 | R$ 1.24 | R$ 1,634.00 | 55.56% | R$ 1,808.50 | R$ -1,253.50 |
| `moving_average_sw_50_lw_200_rr_sl_500_tp_300` | 5m | 448 | R$ 436.00 | R$ 224.00 | R$ 448.00 | 0.17 | 0.21 | 1.03 | 60.04% | 0.69 | R$ 0.97 | R$ 1,829.25 | 61.11% | R$ 744.50 | R$ -308.50 |
| `moving_average_sw_50_lw_200_rr_sl_500_tp_200` | 5m | 448 | R$ 338.00 | R$ 224.00 | R$ 448.00 | 0.16 | 0.20 | 1.03 | 68.08% | 0.48 | R$ 0.75 | R$ 894.75 | 63.89% | R$ 312.50 | R$ 25.50 |
| `moving_average_sw_50_lw_200_rr_sl_50_tp_500` | 5m | 448 | R$ 197.00 | R$ 224.00 | R$ 448.00 | 0.16 | 0.42 | 1.04 | 12.05% | 7.61 | R$ 0.44 | R$ 699.75 | 55.56% | R$ -24.50 | R$ 221.50 |
| `moving_average_sw_50_lw_200_rr_sl_300_tp_300` | 5m | 448 | R$ 89.00 | R$ 224.00 | R$ 448.00 | 0.04 | 0.06 | 1.01 | 50.45% | 0.99 | R$ 0.20 | R$ 1,343.75 | 58.33% | R$ 226.50 | R$ -137.50 |
| `moving_average_sw_50_lw_200_rr_sl_200_tp_300` | 5m | 448 | R$ -39.00 | R$ 224.00 | R$ 448.00 | -0.02 | -0.03 | 1.00 | 41.74% | 1.39 | R$ -0.09 | R$ 1,297.00 | 55.56% | R$ -438.50 | R$ 399.50 |
| `moving_average_sw_50_lw_200_rr_sl_500_tp_50` | 5m | 448 | R$ -133.00 | R$ 224.00 | R$ 448.00 | -0.12 | -0.13 | 0.97 | 89.73% | 0.11 | R$ -0.30 | R$ 561.25 | 58.33% | R$ -176.50 | R$ 43.50 |
| `moving_average_sw_50_lw_200_rr_sl_200_tp_50` | 5m | 448 | R$ -203.00 | R$ 224.00 | R$ 448.00 | -0.28 | -0.32 | 0.94 | 80.36% | 0.23 | R$ -0.45 | R$ 602.50 | 58.33% | R$ 27.50 | R$ -230.50 |
| `moving_average_sw_50_lw_200_rr_sl_150_tp_300` | 5m | 448 | R$ -580.00 | R$ 224.00 | R$ 448.00 | -0.38 | -0.58 | 0.94 | 34.15% | 1.80 | R$ -1.29 | R$ 999.50 | 47.22% | R$ -941.50 | R$ 361.50 |
| `moving_average_sw_50_lw_200_rr_sl_50_tp_200` | 5m | 448 | R$ -301.00 | R$ 224.00 | R$ 448.00 | -0.39 | -0.70 | 0.93 | 21.65% | 3.35 | R$ -0.67 | R$ 578.00 | 41.67% | R$ -207.50 | R$ -93.50 |
| `moving_average_sw_50_lw_200_rr_sl_100_tp_200` | 5m | 448 | R$ -559.00 | R$ 224.00 | R$ 448.00 | -0.53 | -0.81 | 0.91 | 33.48% | 1.81 | R$ -1.25 | R$ 844.75 | 38.89% | R$ -340.50 | R$ -218.50 |
| `moving_average_sw_50_lw_200_rr_sl_100_tp_150` | 5m | 448 | R$ -638.00 | R$ 224.00 | R$ 448.00 | -0.68 | -0.98 | 0.89 | 39.51% | 1.36 | R$ -1.42 | R$ 864.25 | 36.11% | R$ -444.50 | R$ -193.50 |
| `moving_average_sw_50_lw_200_rr_sl_100_tp_300` | 5m | 448 | R$ -972.00 | R$ 224.00 | R$ 448.00 | -0.77 | -1.24 | 0.86 | 24.78% | 2.62 | R$ -2.17 | R$ 1,008.00 | 44.44% | R$ -546.50 | R$ -425.50 |
| `moving_average_sw_50_lw_200_rr_sl_50_tp_300` | 5m | 448 | R$ -723.00 | R$ 224.00 | R$ 448.00 | -0.81 | -1.58 | 0.84 | 14.73% | 4.83 | R$ -1.61 | R$ 786.00 | 47.22% | R$ -463.50 | R$ -259.50 |
| `moving_average_sw_50_lw_200_rr_sl_50_tp_150` | 5m | 448 | R$ -530.00 | R$ 224.00 | R$ 448.00 | -0.81 | -1.32 | 0.86 | 25.45% | 2.53 | R$ -1.18 | R$ 676.00 | 27.78% | R$ -325.50 | R$ -204.50 |
| `moving_average_sw_50_lw_200_rr_sl_100_tp_100` | 5m | 448 | R$ -669.00 | R$ 224.00 | R$ 448.00 | -0.88 | -1.16 | 0.86 | 48.88% | 0.90 | R$ -1.49 | R$ 826.25 | 38.89% | R$ -263.50 | R$ -405.50 |
| `moving_average_sw_50_lw_200_rr_sl_150_tp_50` | 5m | 448 | R$ -705.00 | R$ 224.00 | R$ 448.00 | -1.09 | -1.24 | 0.82 | 72.99% | 0.30 | R$ -1.57 | R$ 750.50 | 41.67% | R$ -385.50 | R$ -319.50 |
| `moving_average_sw_50_lw_200_rr_sl_50_tp_100` | 5m | 448 | R$ -642.00 | R$ 224.00 | R$ 448.00 | -1.20 | -1.73 | 0.82 | 32.59% | 1.69 | R$ -1.43 | R$ 784.00 | 30.56% | R$ -270.50 | R$ -371.50 |
| `moving_average_sw_50_lw_200_rr_sl_100_tp_50` | 5m | 448 | R$ -1,417.00 | R$ 224.00 | R$ 448.00 | -2.58 | -2.90 | 0.64 | 59.15% | 0.44 | R$ -3.16 | R$ 1,417.00 | 22.22% | R$ -509.50 | R$ -907.50 |
| `moving_average_sw_50_lw_200_rr_sl_50_tp_50` | 5m | 448 | R$ -1,372.00 | R$ 224.00 | R$ 448.00 | -3.51 | -4.01 | 0.55 | 40.18% | 0.83 | R$ -3.06 | R$ 1,378.50 | 16.67% | R$ -657.50 | R$ -714.50 |

![Stop / target grid: moving_average_sw_50_lw_200_rr (5m)](figures/stop___target_grid__moving_average_sw_50_lw_200_rr__5m.png)

## Holding-time limit: moving_average_sw_50_lw_200_rr (5m)

| Configuration | Bars | Trades | Net P&L | Fees | Slippage | Sharpe | Sortino | Profit factor | Win rate | Payoff | Per trade | Max DD | Months > 0 | Long | Short |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `moving_average_sw_50_lw_200_rr_mh_120` | 5m | 448 | R$ 2,943.00 | R$ 224.00 | R$ 448.00 | 0.74 | 1.11 | 1.18 | 50.22% | 1.17 | R$ 6.57 | R$ 1,370.50 | 55.56% | R$ 1,609.50 | R$ 1,333.50 |
| `moving_average_sw_50_lw_200_rr` | 5m | 448 | R$ 3,620.00 | R$ 224.00 | R$ 448.00 | 0.69 | 1.03 | 1.16 | 51.12% | 1.11 | R$ 8.08 | R$ 1,831.00 | 58.33% | R$ 4,264.50 | R$ -644.50 |
| `moving_average_sw_50_lw_200_rr_mh_60` | 5m | 448 | R$ 1,891.00 | R$ 224.00 | R$ 448.00 | 0.66 | 0.97 | 1.15 | 51.34% | 1.09 | R$ 4.22 | R$ 1,035.50 | 63.89% | R$ 1,393.50 | R$ 497.50 |
| `moving_average_sw_50_lw_200_rr_mh_15` | 5m | 448 | R$ 461.00 | R$ 224.00 | R$ 448.00 | 0.30 | 0.44 | 1.07 | 50.00% | 1.07 | R$ 1.03 | R$ 754.75 | 47.22% | R$ -227.50 | R$ 688.50 |
| `moving_average_sw_50_lw_200_rr_mh_30` | 5m | 448 | R$ 444.00 | R$ 224.00 | R$ 448.00 | 0.21 | 0.30 | 1.05 | 48.21% | 1.12 | R$ 0.99 | R$ 1,011.50 | 55.56% | R$ -23.50 | R$ 467.50 |

## Stop / target grid: rsi_w_21_lo_40_up_60_rr (5m)

| Configuration | Bars | Trades | Net P&L | Fees | Slippage | Sharpe | Sortino | Profit factor | Win rate | Payoff | Per trade | Max DD | Months > 0 | Long | Short |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `rsi_w_21_lo_40_up_60_rr_sl_500` | 5m | 2,342 | R$ 4,657.00 | R$ 1,171.00 | R$ 2,342.00 | 0.76 | 1.07 | 1.07 | 63.92% | 0.60 | R$ 1.99 | R$ 3,535.00 | 63.89% | R$ 316.50 | R$ 4,340.50 |
| `rsi_w_21_lo_40_up_60_rr_sl_500_tp_300` | 5m | 2,382 | R$ 3,536.00 | R$ 1,191.00 | R$ 2,382.00 | 0.63 | 0.86 | 1.05 | 66.29% | 0.54 | R$ 1.48 | R$ 3,972.75 | 66.67% | R$ 1,323.00 | R$ 2,213.00 |
| `rsi_w_21_lo_40_up_60_rr_sl_500_tp_500` | 5m | 2,343 | R$ 3,683.50 | R$ 1,171.50 | R$ 2,343.00 | 0.62 | 0.86 | 1.05 | 64.06% | 0.59 | R$ 1.57 | R$ 3,644.00 | 63.89% | R$ -58.00 | R$ 3,741.50 |
| `rsi_w_21_lo_40_up_60_rr_sl_300` | 5m | 2,803 | R$ 3,265.50 | R$ 1,401.50 | R$ 2,803.00 | 0.56 | 0.80 | 1.04 | 53.87% | 0.89 | R$ 1.17 | R$ 4,009.00 | 61.11% | R$ 512.00 | R$ 2,753.50 |
| `rsi_w_21_lo_40_up_60_rr` | 5m | 1,810 | R$ 3,800.00 | R$ 905.00 | R$ 1,810.00 | 0.53 | 0.69 | 1.07 | 68.78% | 0.48 | R$ 2.10 | R$ 2,936.75 | 55.56% | R$ 516.50 | R$ 3,283.50 |
| `rsi_w_21_lo_40_up_60_rr_tp_500` | 5m | 1,811 | R$ 3,013.50 | R$ 905.50 | R$ 1,811.00 | 0.43 | 0.55 | 1.05 | 68.86% | 0.48 | R$ 1.66 | R$ 2,902.75 | 58.33% | R$ 284.50 | R$ 2,729.00 |
| `rsi_w_21_lo_40_up_60_rr_tp_300` | 5m | 1,860 | R$ 2,868.00 | R$ 930.00 | R$ 1,860.00 | 0.43 | 0.54 | 1.05 | 70.54% | 0.44 | R$ 1.54 | R$ 3,085.00 | 58.33% | R$ 1,511.50 | R$ 1,356.50 |
| `rsi_w_21_lo_40_up_60_rr_sl_300_tp_500` | 5m | 2,803 | R$ 2,334.50 | R$ 1,401.50 | R$ 2,803.00 | 0.41 | 0.57 | 1.03 | 54.05% | 0.88 | R$ 0.83 | R$ 4,156.00 | 61.11% | R$ -7.00 | R$ 2,341.50 |
| `rsi_w_21_lo_40_up_60_rr_sl_150` | 5m | 3,409 | R$ 1,952.50 | R$ 1,704.50 | R$ 3,409.00 | 0.41 | 0.60 | 1.03 | 37.67% | 1.70 | R$ 0.57 | R$ 3,087.50 | 52.78% | R$ -957.50 | R$ 2,910.00 |
| `rsi_w_21_lo_40_up_60_rr_sl_200` | 5m | 3,191 | R$ 2,025.50 | R$ 1,595.50 | R$ 3,191.00 | 0.39 | 0.56 | 1.03 | 44.12% | 1.30 | R$ 0.63 | R$ 3,308.25 | 52.78% | R$ -915.50 | R$ 2,941.00 |
| `rsi_w_21_lo_40_up_60_rr_sl_300_tp_300` | 5m | 2,822 | R$ 1,234.00 | R$ 1,411.00 | R$ 2,822.00 | 0.24 | 0.32 | 1.02 | 56.48% | 0.78 | R$ 0.44 | R$ 4,663.00 | 63.89% | R$ 639.50 | R$ 594.50 |
| `rsi_w_21_lo_40_up_60_rr_sl_150_tp_500` | 5m | 3,409 | R$ 910.50 | R$ 1,704.50 | R$ 3,409.00 | 0.20 | 0.28 | 1.01 | 37.75% | 1.67 | R$ 0.27 | R$ 3,190.50 | 52.78% | R$ -1,504.50 | R$ 2,415.00 |
| `rsi_w_21_lo_40_up_60_rr_sl_500_tp_200` | 5m | 2,471 | R$ 987.50 | R$ 1,235.50 | R$ 2,471.00 | 0.20 | 0.26 | 1.02 | 70.21% | 0.43 | R$ 0.40 | R$ 3,270.00 | 58.33% | R$ -118.00 | R$ 1,105.50 |
| `rsi_w_21_lo_40_up_60_rr_sl_200_tp_500` | 5m | 3,191 | R$ 999.50 | R$ 1,595.50 | R$ 3,191.00 | 0.20 | 0.28 | 1.01 | 44.25% | 1.28 | R$ 0.31 | R$ 3,461.25 | 50.00% | R$ -1,570.50 | R$ 2,570.00 |
| `rsi_w_21_lo_40_up_60_rr_sl_500_tp_150` | 5m | 2,587 | R$ 734.50 | R$ 1,293.50 | R$ 2,587.00 | 0.17 | 0.21 | 1.01 | 74.49% | 0.35 | R$ 0.28 | R$ 2,721.25 | 58.33% | R$ 296.50 | R$ 438.00 |
| `rsi_w_21_lo_40_up_60_rr_sl_150_tp_300` | 5m | 3,411 | R$ 386.50 | R$ 1,705.50 | R$ 3,411.00 | 0.09 | 0.13 | 1.01 | 40.08% | 1.50 | R$ 0.11 | R$ 3,333.50 | 52.78% | R$ -657.00 | R$ 1,043.50 |
| `rsi_w_21_lo_40_up_60_rr_sl_200_tp_300` | 5m | 3,199 | R$ 139.50 | R$ 1,599.50 | R$ 3,199.00 | 0.03 | 0.04 | 1.00 | 46.64% | 1.15 | R$ 0.04 | R$ 3,802.75 | 50.00% | R$ -917.50 | R$ 1,057.00 |
| `rsi_w_21_lo_40_up_60_rr_sl_500_tp_100` | 5m | 2,786 | R$ 5.00 | R$ 1,393.00 | R$ 2,786.00 | 0.00 | 0.00 | 1.00 | 80.76% | 0.24 | R$ 0.00 | R$ 3,735.00 | 50.00% | R$ -498.00 | R$ 503.00 |
| `rsi_w_21_lo_40_up_60_rr_tp_200` | 5m | 1,974 | R$ -385.00 | R$ 987.00 | R$ 1,974.00 | -0.06 | -0.07 | 0.99 | 73.51% | 0.36 | R$ -0.20 | R$ 3,055.50 | 50.00% | R$ -237.50 | R$ -147.50 |
| `rsi_w_21_lo_40_up_60_rr_tp_150` | 5m | 2,121 | R$ -817.50 | R$ 1,060.50 | R$ 2,121.00 | -0.14 | -0.17 | 0.98 | 77.04% | 0.29 | R$ -0.39 | R$ 2,712.75 | 47.22% | R$ 653.00 | R$ -1,470.50 |
| `rsi_w_21_lo_40_up_60_rr_tp_100` | 5m | 2,382 | R$ -1,049.00 | R$ 1,191.00 | R$ 2,382.00 | -0.20 | -0.23 | 0.97 | 82.96% | 0.20 | R$ -0.44 | R$ 3,272.25 | 55.56% | R$ 280.50 | R$ -1,329.50 |
| `rsi_w_21_lo_40_up_60_rr_sl_300_tp_200` | 5m | 2,892 | R$ -1,119.00 | R$ 1,446.00 | R$ 2,892.00 | -0.24 | -0.31 | 0.98 | 61.27% | 0.62 | R$ -0.39 | R$ 4,706.75 | 58.33% | R$ -82.50 | R$ -1,036.50 |
| `rsi_w_21_lo_40_up_60_rr_sl_150_tp_200` | 5m | 3,423 | R$ -1,356.50 | R$ 1,711.50 | R$ 3,423.00 | -0.37 | -0.49 | 0.98 | 45.40% | 1.17 | R$ -0.40 | R$ 3,775.50 | 47.22% | R$ -1,518.00 | R$ 161.50 |
| `rsi_w_21_lo_40_up_60_rr_sl_200_tp_200` | 5m | 3,232 | R$ -1,568.00 | R$ 1,616.00 | R$ 3,232.00 | -0.38 | -0.50 | 0.98 | 51.98% | 0.90 | R$ -0.49 | R$ 4,036.75 | 50.00% | R$ -1,483.00 | R$ -85.00 |
| `rsi_w_21_lo_40_up_60_rr_tp_50` | 5m | 2,810 | R$ -1,625.00 | R$ 1,405.00 | R$ 2,810.00 | -0.40 | -0.44 | 0.94 | 90.85% | 0.09 | R$ -0.58 | R$ 3,010.75 | 55.56% | R$ -1,243.50 | R$ -381.50 |
| `rsi_w_21_lo_40_up_60_rr_sl_100` | 5m | 3,643 | R$ -1,891.50 | R$ 1,821.50 | R$ 3,643.00 | -0.48 | -0.68 | 0.97 | 28.00% | 2.48 | R$ -0.52 | R$ 3,192.75 | 36.11% | R$ -2,518.00 | R$ 626.50 |
| `rsi_w_21_lo_40_up_60_rr_sl_300_tp_100` | 5m | 3,108 | R$ -1,876.00 | R$ 1,554.00 | R$ 3,108.00 | -0.54 | -0.66 | 0.96 | 74.16% | 0.33 | R$ -0.60 | R$ 4,369.50 | 52.78% | R$ -1,045.00 | R$ -831.00 |
| `rsi_w_21_lo_40_up_60_rr_sl_300_tp_150` | 5m | 2,973 | R$ -2,233.50 | R$ 1,486.50 | R$ 2,973.00 | -0.54 | -0.68 | 0.96 | 66.16% | 0.49 | R$ -0.75 | R$ 4,129.25 | 50.00% | R$ -109.50 | R$ -2,124.00 |
| `rsi_w_21_lo_40_up_60_rr_sl_100_tp_500` | 5m | 3,643 | R$ -2,304.50 | R$ 1,821.50 | R$ 3,643.00 | -0.59 | -0.83 | 0.96 | 28.14% | 2.45 | R$ -0.63 | R$ 3,556.00 | 30.56% | R$ -2,634.00 | R$ 329.50 |
| `rsi_w_21_lo_40_up_60_rr_sl_500_tp_50` | 5m | 3,123 | R$ -1,887.50 | R$ 1,561.50 | R$ 3,123.00 | -0.59 | -0.68 | 0.93 | 89.15% | 0.11 | R$ -0.60 | R$ 3,301.25 | 38.89% | R$ -1,683.50 | R$ -204.00 |
| `rsi_w_21_lo_40_up_60_rr_sl_100_tp_300` | 5m | 3,643 | R$ -2,314.50 | R$ 1,821.50 | R$ 3,643.00 | -0.64 | -0.89 | 0.96 | 30.19% | 2.21 | R$ -0.64 | R$ 3,550.00 | 36.11% | R$ -2,045.00 | R$ -269.50 |
| `rsi_w_21_lo_40_up_60_rr_sl_150_tp_150` | 5m | 3,450 | R$ -2,218.00 | R$ 1,725.00 | R$ 3,450.00 | -0.70 | -0.90 | 0.96 | 50.99% | 0.92 | R$ -0.64 | R$ 3,415.00 | 44.44% | R$ -1,138.00 | R$ -1,080.00 |
| `rsi_w_21_lo_40_up_60_rr_sl_200_tp_150` | 5m | 3,277 | R$ -2,965.50 | R$ 1,638.50 | R$ 3,277.00 | -0.83 | -1.05 | 0.95 | 57.31% | 0.71 | R$ -0.90 | R$ 4,069.50 | 36.11% | R$ -1,330.50 | R$ -1,635.00 |
| `rsi_w_21_lo_40_up_60_rr_sl_200_tp_100` | 5m | 3,366 | R$ -3,752.00 | R$ 1,683.00 | R$ 3,366.00 | -1.24 | -1.51 | 0.92 | 65.92% | 0.48 | R$ -1.11 | R$ 5,172.00 | 33.33% | R$ -2,341.00 | R$ -1,411.00 |
| `rsi_w_21_lo_40_up_60_rr_sl_150_tp_100` | 5m | 3,507 | R$ -3,421.50 | R$ 1,753.50 | R$ 3,507.00 | -1.28 | -1.59 | 0.92 | 59.77% | 0.62 | R$ -0.98 | R$ 4,865.00 | 30.56% | R$ -2,427.50 | R$ -994.00 |
| `rsi_w_21_lo_40_up_60_rr_sl_100_tp_200` | 5m | 3,648 | R$ -4,004.00 | R$ 1,824.00 | R$ 3,648.00 | -1.29 | -1.69 | 0.92 | 34.79% | 1.73 | R$ -1.10 | R$ 4,648.25 | 27.78% | R$ -2,951.50 | R$ -1,052.50 |
| `rsi_w_21_lo_40_up_60_rr_sl_300_tp_50` | 5m | 3,350 | R$ -4,318.00 | R$ 1,675.00 | R$ 3,350.00 | -1.60 | -1.85 | 0.86 | 84.30% | 0.16 | R$ -1.29 | R$ 5,362.25 | 30.56% | R$ -2,564.00 | R$ -1,754.00 |
| `rsi_w_21_lo_40_up_60_rr_sl_100_tp_150` | 5m | 3,657 | R$ -4,789.50 | R$ 1,828.50 | R$ 3,657.00 | -1.77 | -2.24 | 0.90 | 40.06% | 1.34 | R$ -1.31 | R$ 4,920.00 | 27.78% | R$ -2,537.00 | R$ -2,252.50 |
| `rsi_w_21_lo_40_up_60_rr_sl_50` | 5m | 3,781 | R$ -5,703.50 | R$ 1,890.50 | R$ 3,781.00 | -2.00 | -2.86 | 0.84 | 15.50% | 4.61 | R$ -1.51 | R$ 5,967.75 | 30.56% | R$ -3,605.50 | R$ -2,098.00 |
| `rsi_w_21_lo_40_up_60_rr_sl_50_tp_500` | 5m | 3,781 | R$ -5,717.50 | R$ 1,890.50 | R$ 3,781.00 | -2.00 | -2.87 | 0.84 | 15.58% | 4.57 | R$ -1.51 | R$ 5,943.75 | 27.78% | R$ -3,430.50 | R$ -2,287.00 |
| `rsi_w_21_lo_40_up_60_rr_sl_50_tp_300` | 5m | 3,781 | R$ -5,406.50 | R$ 1,890.50 | R$ 3,781.00 | -2.06 | -2.84 | 0.85 | 17.01% | 4.15 | R$ -1.43 | R$ 5,756.75 | 33.33% | R$ -3,193.50 | R$ -2,213.00 |
| `rsi_w_21_lo_40_up_60_rr_sl_50_tp_200` | 5m | 3,781 | R$ -5,879.50 | R$ 1,890.50 | R$ 3,781.00 | -2.61 | -3.37 | 0.83 | 20.42% | 3.24 | R$ -1.56 | R$ 6,190.00 | 33.33% | R$ -3,874.50 | R$ -2,005.00 |
| `rsi_w_21_lo_40_up_60_rr_sl_100_tp_100` | 5m | 3,683 | R$ -6,584.50 | R$ 1,841.50 | R$ 3,683.00 | -2.92 | -3.42 | 0.84 | 48.09% | 0.91 | R$ -1.79 | R$ 6,618.00 | 16.67% | R$ -4,019.00 | R$ -2,565.50 |
| `rsi_w_21_lo_40_up_60_rr_sl_200_tp_50` | 5m | 3,534 | R$ -7,416.00 | R$ 1,767.00 | R$ 3,534.00 | -3.11 | -3.43 | 0.78 | 77.08% | 0.23 | R$ -2.10 | R$ 7,725.50 | 16.67% | R$ -4,530.00 | R$ -2,886.00 |
| `rsi_w_21_lo_40_up_60_rr_sl_50_tp_150` | 5m | 3,781 | R$ -6,342.50 | R$ 1,890.50 | R$ 3,781.00 | -3.22 | -3.96 | 0.81 | 24.31% | 2.51 | R$ -1.68 | R$ 6,479.00 | 22.22% | R$ -3,637.50 | R$ -2,705.00 |
| `rsi_w_21_lo_40_up_60_rr_sl_150_tp_50` | 5m | 3,635 | R$ -8,239.50 | R$ 1,817.50 | R$ 3,635.00 | -3.98 | -4.31 | 0.75 | 71.22% | 0.30 | R$ -2.27 | R$ 8,461.00 | 13.89% | R$ -4,841.00 | R$ -3,398.50 |
| `rsi_w_21_lo_40_up_60_rr_sl_50_tp_100` | 5m | 3,782 | R$ -8,181.00 | R$ 1,891.00 | R$ 3,782.00 | -5.10 | -5.63 | 0.73 | 30.20% | 1.69 | R$ -2.16 | R$ 8,251.50 | 8.33% | R$ -4,592.00 | R$ -3,589.00 |
| `rsi_w_21_lo_40_up_60_rr_sl_100_tp_50` | 5m | 2,454 | R$ -9,862.00 | R$ 1,227.00 | R$ 2,454.00 | -6.42 | -6.25 | 0.57 | 56.40% | 0.44 | R$ -4.02 | R$ 9,907.00 | 0.00% | R$ -5,377.00 | R$ -4,485.00 |
| `rsi_w_21_lo_40_up_60_rr_sl_50_tp_50` | 5m | 2,316 | R$ -9,855.00 | R$ 1,158.00 | R$ 2,316.00 | -8.81 | -7.91 | 0.44 | 34.50% | 0.83 | R$ -4.26 | R$ 9,860.50 | 0.00% | R$ -5,379.50 | R$ -4,475.50 |

![Stop / target grid: rsi_w_21_lo_40_up_60_rr (5m)](figures/stop___target_grid__rsi_w_21_lo_40_up_60_rr__5m.png)

## Holding-time limit: rsi_w_21_lo_40_up_60_rr (5m)

| Configuration | Bars | Trades | Net P&L | Fees | Slippage | Sharpe | Sortino | Profit factor | Win rate | Payoff | Per trade | Max DD | Months > 0 | Long | Short |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `rsi_w_21_lo_40_up_60_rr_mh_60` | 5m | 2,454 | R$ 6,579.00 | R$ 1,227.00 | R$ 2,454.00 | 1.12 | 1.62 | 1.11 | 58.35% | 0.79 | R$ 2.68 | R$ 2,191.25 | 61.11% | R$ 2,246.50 | R$ 4,332.50 |
| `rsi_w_21_lo_40_up_60_rr_mh_120` | 5m | 2,109 | R$ 5,348.50 | R$ 1,054.50 | R$ 2,109.00 | 0.80 | 1.08 | 1.09 | 65.67% | 0.57 | R$ 2.54 | R$ 2,974.50 | 61.11% | R$ 1,035.50 | R$ 4,313.00 |
| `rsi_w_21_lo_40_up_60_rr` | 5m | 1,810 | R$ 3,800.00 | R$ 905.00 | R$ 1,810.00 | 0.53 | 0.69 | 1.07 | 68.78% | 0.48 | R$ 2.10 | R$ 2,936.75 | 55.56% | R$ 516.50 | R$ 3,283.50 |
| `rsi_w_21_lo_40_up_60_rr_mh_15` | 5m | 3,338 | R$ 1,527.00 | R$ 1,669.00 | R$ 3,338.00 | 0.39 | 0.54 | 1.03 | 51.74% | 0.96 | R$ 0.46 | R$ 2,471.00 | 55.56% | R$ -262.00 | R$ 1,789.00 |
| `rsi_w_21_lo_40_up_60_rr_mh_30` | 5m | 2,898 | R$ 1,882.00 | R$ 1,449.00 | R$ 2,898.00 | 0.36 | 0.50 | 1.03 | 53.69% | 0.89 | R$ 0.65 | R$ 2,940.00 | 58.33% | R$ -1,113.50 | R$ 2,995.50 |

## Slippage sensitivity: baselines (5m)

| Configuration | Bars | Trades | Net P&L | Fees | Slippage | Sharpe | Sortino | Profit factor | Win rate | Payoff | Per trade | Max DD | Months > 0 | Long | Short |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `bollinger_w_20_k_2_rr` | 5m | 2,860 | R$ 1,788.00 | R$ 1,430.00 | R$ 0.00 | 0.21 | 0.29 | 1.02 | 64.76% | 0.56 | R$ 0.63 | R$ 3,808.50 | 47.22% | R$ 1,848.00 | R$ -60.00 |
| `rsi_w_14_lo_30_up_70_rr` | 5m | 1,149 | R$ 539.50 | R$ 574.50 | R$ 0.00 | 0.09 | 0.12 | 1.01 | 64.58% | 0.56 | R$ 0.47 | R$ 2,190.00 | 44.44% | R$ 210.50 | R$ 329.00 |
| `donchian_w_20_buf_0_rr` | 5m | 2,047 | R$ -2,495.50 | R$ 1,023.50 | R$ 0.00 | -0.23 | -0.32 | 0.98 | 41.43% | 1.38 | R$ -1.22 | R$ 6,672.00 | 41.67% | R$ -3,070.50 | R$ 575.00 |
| `rsi_w_14_lo_30_up_70_rr` | 5m | 1,149 | R$ -1,758.50 | R$ 574.50 | R$ 2,298.00 | -0.31 | -0.38 | 0.96 | 63.27% | 0.55 | R$ -1.53 | R$ 2,798.00 | 44.44% | R$ -939.50 | R$ -819.00 |
| `moving_average_sw_9_lw_21_rr` | 5m | 4,040 | R$ -4,094.00 | R$ 2,020.00 | R$ 0.00 | -0.40 | -0.54 | 0.97 | 38.71% | 1.53 | R$ -1.01 | R$ 5,335.00 | 52.78% | R$ -3,541.50 | R$ -552.50 |
| `bollinger_w_20_k_2_rr` | 5m | 2,860 | R$ -3,932.00 | R$ 1,430.00 | R$ 5,720.00 | -0.47 | -0.61 | 0.96 | 63.81% | 0.54 | R$ -1.37 | R$ 6,111.50 | 38.89% | R$ -1,064.00 | R$ -2,868.00 |
| `opening_gap_mg_300_me_1_sl_150_tp_150` | 5m | 388 | R$ -494.00 | R$ 194.00 | R$ 0.00 | -0.48 | -0.67 | 0.92 | 48.71% | 0.97 | R$ -1.27 | R$ 1,158.50 | 47.22% | R$ -185.50 | R$ -308.50 |
| `donchian_w_20_buf_0_rr` | 5m | 2,047 | R$ -6,589.50 | R$ 1,023.50 | R$ 4,094.00 | -0.61 | -0.81 | 0.94 | 40.89% | 1.36 | R$ -3.22 | R$ 9,724.00 | 30.56% | R$ -5,136.50 | R$ -1,453.00 |
| `ema_sw_9_lw_21_rr` | 5m | 3,417 | R$ -6,945.50 | R$ 1,708.50 | R$ 0.00 | -0.71 | -0.95 | 0.94 | 31.34% | 2.06 | R$ -2.03 | R$ 8,867.00 | 36.11% | R$ -3,975.00 | R$ -2,970.50 |
| `rsi_w_14_lo_30_up_70_rr` | 5m | 1,149 | R$ -4,056.50 | R$ 574.50 | R$ 4,596.00 | -0.72 | -0.86 | 0.90 | 62.84% | 0.53 | R$ -3.53 | R$ 4,717.50 | 41.67% | R$ -2,089.50 | R$ -1,967.00 |
| `moving_average_sw_9_lw_21_rr` | 5m | 3,823 | R$ -9,845.50 | R$ 1,911.50 | R$ 7,646.00 | -0.98 | -1.29 | 0.92 | 37.88% | 1.51 | R$ -2.58 | R$ 10,070.50 | 47.22% | R$ -5,671.50 | R$ -4,174.00 |
| `donchian_w_20_buf_0_rr` | 5m | 1,601 | R$ -9,859.50 | R$ 800.50 | R$ 6,404.00 | -0.98 | -1.28 | 0.89 | 41.29% | 1.27 | R$ -6.16 | R$ 10,113.00 | 22.22% | R$ -6,368.00 | R$ -3,491.50 |
| `orb_rm_15_buf_0_me_1_sl_150_tp_150` | 5m | 744 | R$ -1,512.00 | R$ 372.00 | R$ 0.00 | -1.07 | -1.45 | 0.87 | 47.45% | 0.97 | R$ -2.03 | R$ 2,072.25 | 38.89% | R$ -638.50 | R$ -873.50 |
| `ema_sw_9_lw_21_rr` | 5m | 2,855 | R$ -9,929.50 | R$ 1,427.50 | R$ 5,710.00 | -1.07 | -1.39 | 0.90 | 31.10% | 1.99 | R$ -3.48 | R$ 10,620.25 | 27.78% | R$ -4,708.50 | R$ -5,221.00 |
| `opening_gap_mg_300_me_1_sl_150_tp_150` | 5m | 388 | R$ -1,182.00 | R$ 194.00 | R$ 776.00 | -1.16 | -1.52 | 0.82 | 47.42% | 0.90 | R$ -3.05 | R$ 1,657.50 | 44.44% | R$ -496.50 | R$ -685.50 |
| `bollinger_w_20_k_2_rr` | 5m | 2,621 | R$ -9,892.50 | R$ 1,310.50 | R$ 10,484.00 | -1.23 | -1.57 | 0.88 | 61.96% | 0.54 | R$ -3.77 | R$ 10,767.00 | 30.56% | R$ -3,307.50 | R$ -6,585.00 |
| `donchian_w_20_buf_0_rr` | 5m | 772 | R$ -9,924.00 | R$ 386.00 | R$ 6,176.00 | -1.24 | -1.55 | 0.81 | 38.99% | 1.27 | R$ -12.85 | R$ 10,130.25 | 8.33% | R$ -5,328.00 | R$ -4,596.00 |
| `ema_sw_9_lw_21_rr` | 5m | 1,451 | R$ -9,853.50 | R$ 725.50 | R$ 5,804.00 | -1.27 | -1.62 | 0.84 | 29.15% | 2.03 | R$ -6.79 | R$ 10,065.75 | 8.33% | R$ -4,912.50 | R$ -4,941.00 |
| `moving_average_sw_9_lw_21_rr` | 5m | 1,362 | R$ -9,888.00 | R$ 681.00 | R$ 5,448.00 | -1.32 | -1.64 | 0.82 | 34.95% | 1.53 | R$ -7.26 | R$ 10,058.25 | 11.11% | R$ -4,440.00 | R$ -5,448.00 |
| `rsi_w_14_lo_30_up_70_rr` | 5m | 1,149 | R$ -8,652.50 | R$ 574.50 | R$ 9,192.00 | -1.54 | -1.79 | 0.79 | 60.84% | 0.51 | R$ -7.53 | R$ 9,265.50 | 36.11% | R$ -4,389.50 | R$ -4,263.00 |
| `bollinger_w_20_k_2_rr` | 5m | 1,050 | R$ -9,901.00 | R$ 525.00 | R$ 8,400.00 | -1.65 | -2.01 | 0.77 | 60.10% | 0.51 | R$ -9.43 | R$ 10,270.00 | 5.56% | R$ -4,733.50 | R$ -5,167.50 |
| `ema_sw_9_lw_21_rr` | 5m | 825 | R$ -9,887.50 | R$ 412.50 | R$ 6,600.00 | -1.67 | -2.02 | 0.72 | 27.39% | 1.92 | R$ -11.98 | R$ 10,093.75 | 2.78% | R$ -4,378.50 | R$ -5,509.00 |
| `opening_gap_mg_300_me_1_sl_150_tp_150` | 5m | 388 | R$ -1,810.00 | R$ 194.00 | R$ 1,552.00 | -1.77 | -2.24 | 0.73 | 46.39% | 0.85 | R$ -4.66 | R$ 2,036.50 | 38.89% | R$ -867.50 | R$ -942.50 |
| `moving_average_sw_9_lw_21_rr` | 5m | 751 | R$ -9,850.50 | R$ 375.50 | R$ 6,008.00 | -1.89 | -2.21 | 0.68 | 32.36% | 1.43 | R$ -13.12 | R$ 10,034.00 | 2.78% | R$ -5,100.00 | R$ -4,750.50 |
| `orb_rm_15_buf_0_me_1_sl_150_tp_150` | 5m | 744 | R$ -3,096.00 | R$ 372.00 | R$ 1,488.00 | -2.20 | -2.83 | 0.76 | 45.56% | 0.90 | R$ -4.16 | R$ 3,480.00 | 25.00% | R$ -1,375.50 | R$ -1,720.50 |
| `opening_gap_mg_300_me_1_sl_150_tp_150` | 5m | 388 | R$ -3,306.00 | R$ 194.00 | R$ 3,104.00 | -3.21 | -3.75 | 0.56 | 43.30% | 0.74 | R$ -8.52 | R$ 3,373.50 | 13.89% | R$ -1,669.50 | R$ -1,636.50 |
| `orb_rm_15_buf_0_me_1_sl_150_tp_150` | 5m | 744 | R$ -4,680.00 | R$ 372.00 | R$ 2,976.00 | -3.34 | -4.08 | 0.66 | 43.68% | 0.85 | R$ -6.29 | R$ 5,000.00 | 19.44% | R$ -2,352.50 | R$ -2,327.50 |
| `orb_rm_15_buf_0_me_1_sl_150_tp_150` | 5m | 744 | R$ -7,608.00 | R$ 372.00 | R$ 5,952.00 | -5.49 | -6.08 | 0.50 | 40.46% | 0.74 | R$ -10.23 | R$ 7,781.25 | 8.33% | R$ -4,066.50 | R$ -3,541.50 |

![Slippage sensitivity: baselines (5m)](figures/slippage_sensitivity__baselines__5m.png)

![Slippage sensitivity: baselines (5m)](figures/slippage_sensitivity__baselines__5m.png)

## Caveats

- Development period only (2022-01-01 to 2024-12-31); no validation or holdout result exists yet. Indicators never used bars after the development end.
- 654 configurations were run in total; the best of many trials is biased upwards (multiple testing).
- Before this study, a June-December 2026 SMA 9/21 report was produced: that one configuration has already been seen on part of the holdout year.
- OHLC bars only: stop and target inside the same bar are resolved as the stop (worst case) and counted as ambiguous; fills at the next bar's open; no order book.
- Slippage default 0.5 tick (2.5 points) per execution, measured on 2026-12-17 quotes; earlier years may have had different spreads. Fees: B3 R$ 0.25 per contract and side (derived), Clear brokerage zero.
- Returns are relative to R$ 10,000 for one contract (margin assumed R$ 155): a sizing convention, not a margin simulation.
- Taxes are not included in this comparison (they are in the per-strategy reports).
