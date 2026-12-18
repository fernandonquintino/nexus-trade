# rsi_w_14_lo_30_up_70_rr: WIN$N 5m

|  |  |
| --- | --- |
| Instrument | WIN$N (WIN (mini Ibovespa future)) |
| Data source | MetaTrader 5 terminal (Clear) |
| Timeframe | 5m |
| Period | 2022-01-01 to 2024-12-31 |
| Sessions in the period | 749 (2022-01-03 to 2024-12-30) |
| Strategy | `rsi_reversion` (report `rsi_w_14_lo_30_up_70_rr`) |
| Net P&L before tax | R$ -609.50 |
| Net P&L after tax | R$ -918.86 |
| Generated | 2026-12-17 21:40 by `nexus_trade.write_report`, code 40ce6c9 |

## Strategy

RSI mean reversion. Wilder's RSI over `window` bars (average gain and loss seeded with the
simple mean of the first `window` close-to-close changes, then smoothed with alpha
1/window; no losses = 100, no gains = 0, no change = 50). Long entry when the RSI comes
back up to the `lower` threshold (previous bar below it, current at or above); short
entry when it comes back down to `upper`. Exit a long when the RSI reaches 50 or more,
a short when it reaches 50 or less, or at the session close. An entry whose exit level
is already reached on the same bar is suppressed. Entries happen only while flat; an
exit never reverses the position.

| Parameter | Value |
| --- | --- |
| `window` | `14` |
| `lower` | `30.0` |
| `upper` | `70.0` |
| `reset_each_session` | `False` |
| `reset_on_roll` | `True` |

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
| Entries | only while flat | strategy definition |
| Stop loss / take profit | off | user setting or strategy baseline |
| Maximum holding time | off | user setting |
| Income tax | 20% of monthly net day-trade profit, losses carried | IN RFB 1.585/2015 |
| IRRF (withheld) | 1% of each profitable session, credited | IN RFB 1.585/2015 |

## Data quality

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

Requested period: 2022-01-01 -> 2024-12-31
Sessions with data in the period: 749 (2022-01-03 -> 2024-12-30)
Warm-up sessions before the start (indicators only, no trading): 9
WARNING: no data for the end of the period (2024-12-31 -> 2024-12-31); the effective end is 2024-12-30.
Weekdays without data inside the period: 32 (2022-02-28, 2022-03-01, 2022-04-15, 2022-04-21, 2022-06-16, 2022-09-07, 2022-10-12, 2022-11-02, 2022-11-15, 2022-12-30, 2023-02-20, 2023-02-21, 2023-04-07, 2023-04-21, 2023-05-01, 2023-06-08, 2023-09-07, 2023-10-12, 2023-11-02, 2023-11-15, 2023-12-25, 2023-12-29, 2024-01-01, 2024-02-12, 2024-02-13, 2024-03-29, 2024-05-01, 2024-05-30, 2024-11-15, 2024-11-20, 2024-12-24, 2024-12-25) - B3 holidays or provider gaps; check them against the B3 calendar.
```

Look-ahead check passed at 25 truncation points.

Contract rolls of the continuous series in the loaded window (positions are flat overnight, so no trade crosses a roll):

| Session | Offset before | Offset after | Price jump (points) |
| --- | ---: | ---: | ---: |
| 2022-02-16 | 76,000 | 74,610 | 1,390 |
| 2022-04-13 | 74,610 | 72,580 | 2,030 |
| 2022-06-15 | 72,580 | 70,470 | 2,110 |
| 2022-08-17 | 70,470 | 68,355 | 2,115 |
| 2022-10-13 | 68,355 | 66,355 | 2,000 |
| 2022-12-14 | 66,355 | 64,035 | 2,320 |
| 2023-02-15 | 64,035 | 62,350 | 1,685 |
| 2023-04-12 | 62,350 | 60,320 | 2,030 |
| 2023-06-14 | 60,320 | 58,050 | 2,270 |
| 2023-08-16 | 58,050 | 55,740 | 2,310 |
| 2023-10-18 | 55,740 | 53,960 | 1,780 |
| 2023-12-13 | 53,960 | 51,795 | 2,165 |
| 2024-02-14 | 51,795 | 49,555 | 2,240 |
| 2024-04-17 | 49,555 | 47,770 | 1,785 |
| 2024-06-12 | 47,770 | 45,780 | 1,990 |
| 2024-08-14 | 45,780 | 43,645 | 2,135 |
| 2024-10-16 | 43,645 | 41,355 | 2,290 |
| 2024-12-18 | 41,355 | 39,425 | 1,930 |

## Results before tax

| Section | Metric | Value | Note |
| --- | --- | ---: | --- |
| Financial | Initial capital | R$ 10,000.00 |  |
| Financial | Final capital | R$ 9,390.50 | equity at the last bar (positions are flat) |
| Financial | Gross P&L (before execution costs) | R$ 1,114.00 | at raw bar-open prices, before fees and slippage |
| Financial | Total transaction costs (fees) | R$ 574.50 |  |
| Financial | Total estimated slippage | R$ 1,149.00 |  |
| Financial | Net P&L (after execution costs) | R$ -609.50 | before income tax |
| Financial | Total return | -6.09% | on the initial capital; futures are margined, so this depends on the capital chosen |
| Financial | Annualized return | -2.09% | compounded over 749 sessions, 252 per year |
| Financial | Average daily return | 0.00% | mean over all 749 sessions in the period, including days without trades |
| Trading | Period | 2022-01-03 -> 2024-12-30 |  |
| Trading | Trading days (sessions) | 749 |  |
| Trading | Sessions skipped (incomplete data) | 0 |  |
| Trading | Completed trades | 1,149 | a reversal closes one trade and opens another |
| Trading | Executions (filled orders) | 2,298 | entries + exits; a reversal is one exit and one entry at the same open |
| Trading | Long trades | 575 | net R$ -364.50 |
| Trading | Short trades | 574 | net R$ -245.00 |
| Trading | Net P&L long | R$ -364.50 | after costs |
| Trading | Net P&L short | R$ -245.00 | after costs |
| Trading | Winning trades | 736 | net P&L > 0 |
| Trading | Losing trades | 413 | net P&L < 0 |
| Trading | Win rate | 64.06% |  |
| Trading | Average winning trade | R$ 52.11 |  |
| Trading | Average losing trade | R$ -94.34 |  |
| Trading | Average net P&L per trade | R$ -0.53 | expectancy per trade, after costs |
| Trading | Payoff ratio | 0.55 | mean win / \|mean loss\| |
| Trading | Largest winning trade | R$ 253.50 |  |
| Trading | Largest losing trade | R$ -654.50 |  |
| Trading | Profit factor | 0.98 | sum of wins / \|sum of losses\| |
| Trading | Average trade duration | 1h 33m | entry fill to exit fill |
| Trading | Exits by reason | exit_signal 1002, session_close 147 |  |
| Risk | Maximum drawdown | R$ 2,494.00 | peak-to-trough on bar-close equity |
| Risk | Maximum drawdown (%) | 24.42% | relative to the running peak |
| Risk | Sharpe ratio | -0.11 | daily P&L over the initial capital (fixed contracts); annualized (sqrt 252), 749 daily returns, risk-free rate 0.00%/yr; short samples are unreliable |
| Risk | Sortino ratio | -0.13 | daily P&L over the initial capital (fixed contracts); annualized (sqrt 252), target 0%, 749 daily returns |
| Risk | Calmar ratio | -0.09 | annualized return / max drawdown (%) |
| Risk | Profitable months | 44.44% | share of the 36 months with data, months without trades included |
| Risk | Profitable trading days | 61.93% | share of the 683 days with at least one trade |
| Risk | Time in market | 25.95% | share of bars ending with an open position |

## Results after tax

Day-trade income tax applied month by month to the results above. Cash timing is simplified: IRRF is deducted at the end of each profitable session and the DARF at the end of the month (it is actually due on the last business day of the next month).

| Section | Metric | Value | Note |
| --- | --- | ---: | --- |
| After tax | Income tax due | R$ 79.00 | 20% of monthly taxable day-trade profit |
| After tax | IRRF withheld | R$ 309.37 | 1% of each profitable session's net result |
| After tax | DARF paid | R$ 0.00 | tax due minus IRRF credit |
| After tax | Total tax paid | R$ 309.37 | IRRF + DARF (cash out) |
| After tax | Final capital after tax | R$ 9,081.14 | cash basis |
| After tax | Net P&L after tax | R$ -918.86 |  |
| After tax | Total return after tax | -9.19% |  |
| After tax | Maximum drawdown after tax | R$ 2,579.70 | peak-to-trough on after-tax equity |
| After tax | Maximum drawdown after tax (%) | 25.26% | relative to the running peak |
| After tax | Loss carryforward left | R$ 1,004.50 | offsets future day-trade gains |
| After tax | IRRF credit left | R$ 230.36 | offsets future day-trade tax |
| After tax | DARF deferred (owed) | R$ 0.00 | below the R$ 10 minimum, payable with a later DARF |

### Monthly tax computation

| Month | Net result | Loss carried in | Taxable | Tax due (20%) | IRRF withheld | IRRF credit used | DARF paid | DARF deferred | Loss carried out | IRRF credit left |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2022-01 | R$ -288.50 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 7.68 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 288.50 | R$ 7.68 |
| 2022-02 | R$ -166.00 | R$ 288.50 | R$ 0.00 | R$ 0.00 | R$ 5.88 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 454.50 | R$ 13.56 |
| 2022-03 | R$ -150.00 | R$ 454.50 | R$ 0.00 | R$ 0.00 | R$ 7.20 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 604.50 | R$ 20.76 |
| 2022-04 | R$ -1,238.00 | R$ 604.50 | R$ 0.00 | R$ 0.00 | R$ 5.86 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 1,842.50 | R$ 26.61 |
| 2022-05 | R$ 645.50 | R$ 1,842.50 | R$ 0.00 | R$ 0.00 | R$ 12.48 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 1,197.00 | R$ 39.09 |
| 2022-06 | R$ 393.00 | R$ 1,197.00 | R$ 0.00 | R$ 0.00 | R$ 10.52 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 804.00 | R$ 49.61 |
| 2022-07 | R$ 286.50 | R$ 804.00 | R$ 0.00 | R$ 0.00 | R$ 8.19 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 517.50 | R$ 57.80 |
| 2022-08 | R$ -404.00 | R$ 517.50 | R$ 0.00 | R$ 0.00 | R$ 10.74 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 921.50 | R$ 68.54 |
| 2022-09 | R$ -84.00 | R$ 921.50 | R$ 0.00 | R$ 0.00 | R$ 13.97 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 1,005.50 | R$ 82.51 |
| 2022-10 | R$ -497.00 | R$ 1,005.50 | R$ 0.00 | R$ 0.00 | R$ 11.04 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 1,502.50 | R$ 93.56 |
| 2022-11 | R$ 973.50 | R$ 1,502.50 | R$ 0.00 | R$ 0.00 | R$ 18.80 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 529.00 | R$ 112.36 |
| 2022-12 | R$ 503.50 | R$ 529.00 | R$ 0.00 | R$ 0.00 | R$ 12.52 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 25.50 | R$ 124.88 |
| 2023-01 | R$ -395.50 | R$ 25.50 | R$ 0.00 | R$ 0.00 | R$ 7.78 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 421.00 | R$ 132.66 |
| 2023-02 | R$ -58.50 | R$ 421.00 | R$ 0.00 | R$ 0.00 | R$ 5.18 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 479.50 | R$ 137.84 |
| 2023-03 | R$ -298.50 | R$ 479.50 | R$ 0.00 | R$ 0.00 | R$ 9.67 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 778.00 | R$ 147.50 |
| 2023-04 | R$ 667.00 | R$ 778.00 | R$ 0.00 | R$ 0.00 | R$ 13.90 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 111.00 | R$ 161.40 |
| 2023-05 | R$ 506.00 | R$ 111.00 | R$ 395.00 | R$ 79.00 | R$ 9.93 | R$ 79.00 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 92.33 |
| 2023-06 | R$ -83.50 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 6.15 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 83.50 | R$ 98.48 |
| 2023-07 | R$ -441.00 | R$ 83.50 | R$ 0.00 | R$ 0.00 | R$ 7.28 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 524.50 | R$ 105.76 |
| 2023-08 | R$ 253.50 | R$ 524.50 | R$ 0.00 | R$ 0.00 | R$ 8.15 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 271.00 | R$ 113.91 |
| 2023-09 | R$ -67.50 | R$ 271.00 | R$ 0.00 | R$ 0.00 | R$ 4.29 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 338.50 | R$ 118.20 |
| 2023-10 | R$ 140.50 | R$ 338.50 | R$ 0.00 | R$ 0.00 | R$ 8.13 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 198.00 | R$ 126.34 |
| 2023-11 | R$ -498.00 | R$ 198.00 | R$ 0.00 | R$ 0.00 | R$ 5.48 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 696.00 | R$ 131.81 |
| 2023-12 | R$ 58.00 | R$ 696.00 | R$ 0.00 | R$ 0.00 | R$ 7.20 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 638.00 | R$ 139.01 |
| 2024-01 | R$ -395.50 | R$ 638.00 | R$ 0.00 | R$ 0.00 | R$ 4.91 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 1,033.50 | R$ 143.91 |
| 2024-02 | R$ -699.50 | R$ 1,033.50 | R$ 0.00 | R$ 0.00 | R$ 3.00 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 1,733.00 | R$ 146.92 |
| 2024-03 | R$ 374.00 | R$ 1,733.00 | R$ 0.00 | R$ 0.00 | R$ 9.35 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 1,359.00 | R$ 156.27 |
| 2024-04 | R$ -434.00 | R$ 1,359.00 | R$ 0.00 | R$ 0.00 | R$ 8.58 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 1,793.00 | R$ 164.84 |
| 2024-05 | R$ 318.50 | R$ 1,793.00 | R$ 0.00 | R$ 0.00 | R$ 6.46 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 1,474.50 | R$ 171.30 |
| 2024-06 | R$ 570.50 | R$ 1,474.50 | R$ 0.00 | R$ 0.00 | R$ 9.36 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 904.00 | R$ 180.66 |
| 2024-07 | R$ -281.50 | R$ 904.00 | R$ 0.00 | R$ 0.00 | R$ 6.07 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 1,185.50 | R$ 186.73 |
| 2024-08 | R$ -188.50 | R$ 1,185.50 | R$ 0.00 | R$ 0.00 | R$ 7.53 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 1,374.00 | R$ 194.25 |
| 2024-09 | R$ 267.50 | R$ 1,374.00 | R$ 0.00 | R$ 0.00 | R$ 9.96 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 1,106.50 | R$ 204.22 |
| 2024-10 | R$ 664.50 | R$ 1,106.50 | R$ 0.00 | R$ 0.00 | R$ 10.54 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 442.00 | R$ 214.76 |
| 2024-11 | R$ 109.00 | R$ 442.00 | R$ 0.00 | R$ 0.00 | R$ 7.74 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 333.00 | R$ 222.50 |
| 2024-12 | R$ -671.50 | R$ 333.00 | R$ 0.00 | R$ 0.00 | R$ 7.87 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 1,004.50 | R$ 230.36 |

## Monthly evolution

| Month | Trades | Win rate | Gross P&L | Fees | Slippage | Net before tax | Tax paid | Net after tax | Equity (before tax) | Equity (after tax) | Cum. return after tax |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2022-01 | 33 | 54.55% | R$ -239.00 | R$ 16.50 | R$ 33.00 | R$ -288.50 | R$ 7.68 | R$ -296.18 | R$ 9,711.50 | R$ 9,703.82 | -2.96% |
| 2022-02 | 30 | 66.67% | R$ -121.00 | R$ 15.00 | R$ 30.00 | R$ -166.00 | R$ 5.88 | R$ -171.88 | R$ 9,545.50 | R$ 9,531.93 | -4.68% |
| 2022-03 | 28 | 60.71% | R$ -108.00 | R$ 14.00 | R$ 28.00 | R$ -150.00 | R$ 7.20 | R$ -157.19 | R$ 9,395.50 | R$ 9,374.74 | -6.25% |
| 2022-04 | 28 | 39.29% | R$ -1,196.00 | R$ 14.00 | R$ 28.00 | R$ -1,238.00 | R$ 5.86 | R$ -1,243.86 | R$ 8,157.50 | R$ 8,130.89 | -18.69% |
| 2022-05 | 33 | 66.67% | R$ 695.00 | R$ 16.50 | R$ 33.00 | R$ 645.50 | R$ 12.48 | R$ 633.02 | R$ 8,803.00 | R$ 8,763.91 | -12.36% |
| 2022-06 | 34 | 67.65% | R$ 444.00 | R$ 17.00 | R$ 34.00 | R$ 393.00 | R$ 10.52 | R$ 382.48 | R$ 9,196.00 | R$ 9,146.39 | -8.54% |
| 2022-07 | 35 | 60.00% | R$ 339.00 | R$ 17.50 | R$ 35.00 | R$ 286.50 | R$ 8.19 | R$ 278.31 | R$ 9,482.50 | R$ 9,424.69 | -5.75% |
| 2022-08 | 38 | 63.16% | R$ -347.00 | R$ 19.00 | R$ 38.00 | R$ -404.00 | R$ 10.74 | R$ -414.74 | R$ 9,078.50 | R$ 9,009.95 | -9.90% |
| 2022-09 | 30 | 70.00% | R$ -39.00 | R$ 15.00 | R$ 30.00 | R$ -84.00 | R$ 13.97 | R$ -97.97 | R$ 8,994.50 | R$ 8,911.99 | -10.88% |
| 2022-10 | 26 | 61.54% | R$ -458.00 | R$ 13.00 | R$ 26.00 | R$ -497.00 | R$ 11.04 | R$ -508.05 | R$ 8,497.50 | R$ 8,403.94 | -15.96% |
| 2022-11 | 37 | 62.16% | R$ 1,029.00 | R$ 18.50 | R$ 37.00 | R$ 973.50 | R$ 18.80 | R$ 954.70 | R$ 9,471.00 | R$ 9,358.64 | -6.41% |
| 2022-12 | 31 | 80.65% | R$ 550.00 | R$ 15.50 | R$ 31.00 | R$ 503.50 | R$ 12.52 | R$ 490.98 | R$ 9,974.50 | R$ 9,849.62 | -1.50% |
| 2023-01 | 37 | 59.46% | R$ -340.00 | R$ 18.50 | R$ 37.00 | R$ -395.50 | R$ 7.78 | R$ -403.28 | R$ 9,579.00 | R$ 9,446.34 | -5.54% |
| 2023-02 | 25 | 56.00% | R$ -21.00 | R$ 12.50 | R$ 25.00 | R$ -58.50 | R$ 5.18 | R$ -63.68 | R$ 9,520.50 | R$ 9,382.66 | -6.17% |
| 2023-03 | 37 | 62.16% | R$ -243.00 | R$ 18.50 | R$ 37.00 | R$ -298.50 | R$ 9.67 | R$ -308.17 | R$ 9,222.00 | R$ 9,074.50 | -9.26% |
| 2023-04 | 26 | 76.92% | R$ 706.00 | R$ 13.00 | R$ 26.00 | R$ 667.00 | R$ 13.90 | R$ 653.10 | R$ 9,889.00 | R$ 9,727.59 | -2.72% |
| 2023-05 | 40 | 75.00% | R$ 566.00 | R$ 20.00 | R$ 40.00 | R$ 506.00 | R$ 9.93 | R$ 496.07 | R$ 10,395.00 | R$ 10,223.67 | 2.24% |
| 2023-06 | 33 | 57.58% | R$ -34.00 | R$ 16.50 | R$ 33.00 | R$ -83.50 | R$ 6.15 | R$ -89.65 | R$ 10,311.50 | R$ 10,134.01 | 1.34% |
| 2023-07 | 30 | 63.33% | R$ -396.00 | R$ 15.00 | R$ 30.00 | R$ -441.00 | R$ 7.28 | R$ -448.28 | R$ 9,870.50 | R$ 9,685.74 | -3.14% |
| 2023-08 | 35 | 60.00% | R$ 306.00 | R$ 17.50 | R$ 35.00 | R$ 253.50 | R$ 8.15 | R$ 245.35 | R$ 10,124.00 | R$ 9,931.09 | -0.69% |
| 2023-09 | 31 | 61.29% | R$ -21.00 | R$ 15.50 | R$ 31.00 | R$ -67.50 | R$ 4.29 | R$ -71.79 | R$ 10,056.50 | R$ 9,859.30 | -1.41% |
| 2023-10 | 37 | 62.16% | R$ 196.00 | R$ 18.50 | R$ 37.00 | R$ 140.50 | R$ 8.13 | R$ 132.37 | R$ 10,197.00 | R$ 9,991.66 | -0.08% |
| 2023-11 | 34 | 61.76% | R$ -447.00 | R$ 17.00 | R$ 34.00 | R$ -498.00 | R$ 5.48 | R$ -503.48 | R$ 9,699.00 | R$ 9,488.18 | -5.12% |
| 2023-12 | 32 | 71.88% | R$ 106.00 | R$ 16.00 | R$ 32.00 | R$ 58.00 | R$ 7.20 | R$ 50.80 | R$ 9,757.00 | R$ 9,538.99 | -4.61% |
| 2024-01 | 31 | 54.84% | R$ -349.00 | R$ 15.50 | R$ 31.00 | R$ -395.50 | R$ 4.91 | R$ -400.40 | R$ 9,361.50 | R$ 9,138.59 | -8.61% |
| 2024-02 | 25 | 60.00% | R$ -662.00 | R$ 12.50 | R$ 25.00 | R$ -699.50 | R$ 3.00 | R$ -702.50 | R$ 8,662.00 | R$ 8,436.08 | -15.64% |
| 2024-03 | 34 | 67.65% | R$ 425.00 | R$ 17.00 | R$ 34.00 | R$ 374.00 | R$ 9.35 | R$ 364.65 | R$ 9,036.00 | R$ 8,800.73 | -11.99% |
| 2024-04 | 32 | 65.62% | R$ -386.00 | R$ 16.00 | R$ 32.00 | R$ -434.00 | R$ 8.58 | R$ -442.57 | R$ 8,602.00 | R$ 8,358.16 | -16.42% |
| 2024-05 | 33 | 66.67% | R$ 368.00 | R$ 16.50 | R$ 33.00 | R$ 318.50 | R$ 6.46 | R$ 312.04 | R$ 8,920.50 | R$ 8,670.19 | -13.30% |
| 2024-06 | 33 | 69.70% | R$ 620.00 | R$ 16.50 | R$ 33.00 | R$ 570.50 | R$ 9.36 | R$ 561.14 | R$ 9,491.00 | R$ 9,231.34 | -7.69% |
| 2024-07 | 29 | 62.07% | R$ -238.00 | R$ 14.50 | R$ 29.00 | R$ -281.50 | R$ 6.07 | R$ -287.57 | R$ 9,209.50 | R$ 8,943.77 | -10.56% |
| 2024-08 | 37 | 67.57% | R$ -133.00 | R$ 18.50 | R$ 37.00 | R$ -188.50 | R$ 7.53 | R$ -196.03 | R$ 9,021.00 | R$ 8,747.75 | -12.52% |
| 2024-09 | 37 | 67.57% | R$ 323.00 | R$ 18.50 | R$ 37.00 | R$ 267.50 | R$ 9.96 | R$ 257.54 | R$ 9,288.50 | R$ 9,005.28 | -9.95% |
| 2024-10 | 29 | 75.86% | R$ 708.00 | R$ 14.50 | R$ 29.00 | R$ 664.50 | R$ 10.54 | R$ 653.96 | R$ 9,953.00 | R$ 9,659.24 | -3.41% |
| 2024-11 | 24 | 62.50% | R$ 145.00 | R$ 12.00 | R$ 24.00 | R$ 109.00 | R$ 7.74 | R$ 101.26 | R$ 10,062.00 | R$ 9,760.50 | -2.40% |
| 2024-12 | 25 | 60.00% | R$ -634.00 | R$ 12.50 | R$ 25.00 | R$ -671.50 | R$ 7.87 | R$ -679.37 | R$ 9,390.50 | R$ 9,081.14 | -9.19% |

## Charts

### Equity before and after tax

![Equity before and after tax](figures/rsi_w_14_lo_30_up_70_rr/equity.png)

### Drawdown

![Drawdown](figures/rsi_w_14_lo_30_up_70_rr/drawdown.png)

### Net P&L per session

![Net P&L per session](figures/rsi_w_14_lo_30_up_70_rr/daily_pnl.png)

### Net P&L per month

![Net P&L per month](figures/rsi_w_14_lo_30_up_70_rr/monthly_pnl.png)

### Cumulative costs

![Cumulative costs](figures/rsi_w_14_lo_30_up_70_rr/costs.png)

### Distribution of trade results

![Distribution of trade results](figures/rsi_w_14_lo_30_up_70_rr/trade_pnl.png)

### Session of the largest losing trade

![Session of the largest losing trade](figures/rsi_w_14_lo_30_up_70_rr/worst_session.png)

## Notes

- Simulated on OHLC bars: fills at the next bar's open, no order book or partial fills.
- Taxes are an estimate for an individual with no other day-trade results that month; not tax advice.
- Price data is not included in this report (provider terms); rerun with `run_experiment` to reproduce it locally.
