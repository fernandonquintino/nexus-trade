# bollinger_w_20_k_2_rr: WIN$N 5m

|  |  |
| --- | --- |
| Instrument | WIN$N (WIN (mini Ibovespa future)) |
| Data source | MetaTrader 5 terminal (Clear) |
| Timeframe | 5m |
| Period | 2022-01-01 to 2024-12-31 |
| Sessions in the period | 749 (2022-01-03 to 2024-12-30) |
| Strategy | `bollinger_reversion` (report `bollinger_w_20_k_2_rr`) |
| Net P&L before tax | R$ -1,072.00 |
| Net P&L after tax | R$ -1,683.60 |
| Generated | 2026-12-17 21:40 by `nexus_trade.write_report`, code 40ce6c9 |

## Strategy

Bollinger bands mean reversion. Middle band: SMA of the close over `window` bars; upper
and lower bands: middle plus / minus `num_std` population standard deviations (ddof=0)
of the same closes. Entry when the close crosses outside a band: below the lower band
(previous close at or above it) goes long, above the upper band goes short. Exit when the
close is back at the middle band (at or above it for a long, at or below for a short),
or at the session close. Entries happen only while flat; an exit on the same bar as an
opposite entry only closes the position (no reversal). No entry while the bands are
undefined (at the previous or current bar) or the current standard deviation is zero.

| Parameter | Value |
| --- | --- |
| `window` | `20` |
| `num_std` | `2.0` |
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
| Financial | Final capital | R$ 8,928.00 | equity at the last bar (positions are flat) |
| Financial | Gross P&L (before execution costs) | R$ 3,218.00 | at raw bar-open prices, before fees and slippage |
| Financial | Total transaction costs (fees) | R$ 1,430.00 |  |
| Financial | Total estimated slippage | R$ 2,860.00 |  |
| Financial | Net P&L (after execution costs) | R$ -1,072.00 | before income tax |
| Financial | Total return | -10.72% | on the initial capital; futures are margined, so this depends on the capital chosen |
| Financial | Annualized return | -3.74% | compounded over 749 sessions, 252 per year |
| Financial | Average daily return | 0.01% | mean over all 749 sessions in the period, including days without trades |
| Trading | Period | 2022-01-03 -> 2024-12-30 |  |
| Trading | Trading days (sessions) | 749 |  |
| Trading | Sessions skipped (incomplete data) | 0 |  |
| Trading | Completed trades | 2,860 | a reversal closes one trade and opens another |
| Trading | Executions (filled orders) | 5,720 | entries + exits; a reversal is one exit and one entry at the same open |
| Trading | Long trades | 1,456 | net R$ 392.00 |
| Trading | Short trades | 1,404 | net R$ -1,464.00 |
| Trading | Net P&L long | R$ 392.00 | after costs |
| Trading | Net P&L short | R$ -1,464.00 | after costs |
| Trading | Winning trades | 1,840 | net P&L > 0 |
| Trading | Losing trades | 1,020 | net P&L < 0 |
| Trading | Win rate | 64.34% |  |
| Trading | Average winning trade | R$ 47.58 |  |
| Trading | Average losing trade | R$ -86.88 |  |
| Trading | Average net P&L per trade | R$ -0.37 | expectancy per trade, after costs |
| Trading | Payoff ratio | 0.55 | mean win / \|mean loss\| |
| Trading | Largest winning trade | R$ 325.50 |  |
| Trading | Largest losing trade | R$ -635.50 |  |
| Trading | Profit factor | 0.99 | sum of wins / \|sum of losses\| |
| Trading | Average trade duration | 1h 10m | entry fill to exit fill |
| Trading | Exits by reason | exit_signal 2597, session_close 263 |  |
| Risk | Maximum drawdown | R$ 4,445.50 | peak-to-trough on bar-close equity |
| Risk | Maximum drawdown (%) | 39.60% | relative to the running peak |
| Risk | Sharpe ratio | -0.13 | daily P&L over the initial capital (fixed contracts); annualized (sqrt 252), 749 daily returns, risk-free rate 0.00%/yr; short samples are unreliable |
| Risk | Sortino ratio | -0.17 | daily P&L over the initial capital (fixed contracts); annualized (sqrt 252), target 0%, 749 daily returns |
| Risk | Calmar ratio | -0.09 | annualized return / max drawdown (%) |
| Risk | Profitable months | 41.67% | share of the 36 months with data, months without trades included |
| Risk | Profitable trading days | 52.81% | share of the 748 days with at least one trade |
| Risk | Time in market | 48.91% | share of bars ending with an open position |

## Results after tax

Day-trade income tax applied month by month to the results above. Cash timing is simplified: IRRF is deducted at the end of each profitable session and the DARF at the end of the month (it is actually due on the last business day of the next month).

| Section | Metric | Value | Note |
| --- | --- | ---: | --- |
| After tax | Income tax due | R$ 134.20 | 20% of monthly taxable day-trade profit |
| After tax | IRRF withheld | R$ 509.55 | 1% of each profitable session's net result |
| After tax | DARF paid | R$ 102.06 | tax due minus IRRF credit |
| After tax | Total tax paid | R$ 611.61 | IRRF + DARF (cash out) |
| After tax | Final capital after tax | R$ 8,316.40 | cash basis |
| After tax | Net P&L after tax | R$ -1,683.60 |  |
| After tax | Total return after tax | -16.84% |  |
| After tax | Maximum drawdown after tax | R$ 4,626.03 | peak-to-trough on after-tax equity |
| After tax | Maximum drawdown after tax (%) | 41.46% | relative to the running peak |
| After tax | Loss carryforward left | R$ 1,743.00 | offsets future day-trade gains |
| After tax | IRRF credit left | R$ 477.40 | offsets future day-trade tax |
| After tax | DARF deferred (owed) | R$ 0.00 | below the R$ 10 minimum, payable with a later DARF |

### Monthly tax computation

| Month | Net result | Loss carried in | Taxable | Tax due (20%) | IRRF withheld | IRRF credit used | DARF paid | DARF deferred | Loss carried out | IRRF credit left |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2022-01 | R$ 273.00 | R$ 0.00 | R$ 273.00 | R$ 54.60 | R$ 16.96 | R$ 16.96 | R$ 37.64 | R$ 0.00 | R$ 0.00 | R$ 0.00 |
| 2022-02 | R$ 398.00 | R$ 0.00 | R$ 398.00 | R$ 79.60 | R$ 15.19 | R$ 15.19 | R$ 64.42 | R$ 0.00 | R$ 0.00 | R$ 0.00 |
| 2022-03 | R$ -808.50 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 10.72 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 808.50 | R$ 10.72 |
| 2022-04 | R$ -1,081.00 | R$ 808.50 | R$ 0.00 | R$ 0.00 | R$ 8.48 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 1,889.50 | R$ 19.20 |
| 2022-05 | R$ -159.00 | R$ 1,889.50 | R$ 0.00 | R$ 0.00 | R$ 16.68 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 2,048.50 | R$ 35.88 |
| 2022-06 | R$ -105.00 | R$ 2,048.50 | R$ 0.00 | R$ 0.00 | R$ 17.14 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 2,153.50 | R$ 53.03 |
| 2022-07 | R$ 991.00 | R$ 2,153.50 | R$ 0.00 | R$ 0.00 | R$ 16.19 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 1,162.50 | R$ 69.22 |
| 2022-08 | R$ -545.50 | R$ 1,162.50 | R$ 0.00 | R$ 0.00 | R$ 15.63 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 1,708.00 | R$ 84.86 |
| 2022-09 | R$ -489.00 | R$ 1,708.00 | R$ 0.00 | R$ 0.00 | R$ 20.34 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 2,197.00 | R$ 105.20 |
| 2022-10 | R$ -865.50 | R$ 2,197.00 | R$ 0.00 | R$ 0.00 | R$ 17.66 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 3,062.50 | R$ 122.86 |
| 2022-11 | R$ -47.00 | R$ 3,062.50 | R$ 0.00 | R$ 0.00 | R$ 20.81 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 3,109.50 | R$ 143.67 |
| 2022-12 | R$ 635.50 | R$ 3,109.50 | R$ 0.00 | R$ 0.00 | R$ 22.42 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 2,474.00 | R$ 166.09 |
| 2023-01 | R$ -444.00 | R$ 2,474.00 | R$ 0.00 | R$ 0.00 | R$ 14.09 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 2,918.00 | R$ 180.17 |
| 2023-02 | R$ 473.50 | R$ 2,918.00 | R$ 0.00 | R$ 0.00 | R$ 17.64 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 2,444.50 | R$ 197.81 |
| 2023-03 | R$ -519.00 | R$ 2,444.50 | R$ 0.00 | R$ 0.00 | R$ 13.57 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 2,963.50 | R$ 211.38 |
| 2023-04 | R$ 872.50 | R$ 2,963.50 | R$ 0.00 | R$ 0.00 | R$ 19.43 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 2,091.00 | R$ 230.80 |
| 2023-05 | R$ -174.00 | R$ 2,091.00 | R$ 0.00 | R$ 0.00 | R$ 14.52 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 2,265.00 | R$ 245.32 |
| 2023-06 | R$ 522.00 | R$ 2,265.00 | R$ 0.00 | R$ 0.00 | R$ 13.92 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 1,743.00 | R$ 259.24 |
| 2023-07 | R$ -104.00 | R$ 1,743.00 | R$ 0.00 | R$ 0.00 | R$ 15.17 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 1,847.00 | R$ 274.41 |
| 2023-08 | R$ 0.00 | R$ 1,847.00 | R$ 0.00 | R$ 0.00 | R$ 12.27 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 1,847.00 | R$ 286.68 |
| 2023-09 | R$ -681.00 | R$ 1,847.00 | R$ 0.00 | R$ 0.00 | R$ 7.21 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 2,528.00 | R$ 293.89 |
| 2023-10 | R$ 222.00 | R$ 2,528.00 | R$ 0.00 | R$ 0.00 | R$ 11.60 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 2,306.00 | R$ 305.49 |
| 2023-11 | R$ -192.50 | R$ 2,306.00 | R$ 0.00 | R$ 0.00 | R$ 8.56 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 2,498.50 | R$ 314.06 |
| 2023-12 | R$ -103.00 | R$ 2,498.50 | R$ 0.00 | R$ 0.00 | R$ 10.32 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 2,601.50 | R$ 324.38 |
| 2024-01 | R$ 605.00 | R$ 2,601.50 | R$ 0.00 | R$ 0.00 | R$ 15.02 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 1,996.50 | R$ 339.39 |
| 2024-02 | R$ -799.00 | R$ 1,996.50 | R$ 0.00 | R$ 0.00 | R$ 4.43 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 2,795.50 | R$ 343.82 |
| 2024-03 | R$ 126.00 | R$ 2,795.50 | R$ 0.00 | R$ 0.00 | R$ 8.59 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 2,669.50 | R$ 352.41 |
| 2024-04 | R$ -392.00 | R$ 2,669.50 | R$ 0.00 | R$ 0.00 | R$ 14.77 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 3,061.50 | R$ 367.18 |
| 2024-05 | R$ 334.50 | R$ 3,061.50 | R$ 0.00 | R$ 0.00 | R$ 12.44 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 2,727.00 | R$ 379.62 |
| 2024-06 | R$ 638.50 | R$ 2,727.00 | R$ 0.00 | R$ 0.00 | R$ 13.12 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 2,088.50 | R$ 392.74 |
| 2024-07 | R$ 491.50 | R$ 2,088.50 | R$ 0.00 | R$ 0.00 | R$ 15.50 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 1,597.00 | R$ 408.24 |
| 2024-08 | R$ -691.00 | R$ 1,597.00 | R$ 0.00 | R$ 0.00 | R$ 8.09 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 2,288.00 | R$ 416.33 |
| 2024-09 | R$ 13.50 | R$ 2,288.00 | R$ 0.00 | R$ 0.00 | R$ 13.34 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 2,274.50 | R$ 429.67 |
| 2024-10 | R$ 1,032.50 | R$ 2,274.50 | R$ 0.00 | R$ 0.00 | R$ 18.87 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 1,242.00 | R$ 448.54 |
| 2024-11 | R$ -133.00 | R$ 1,242.00 | R$ 0.00 | R$ 0.00 | R$ 13.28 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 1,375.00 | R$ 461.82 |
| 2024-12 | R$ -368.00 | R$ 1,375.00 | R$ 0.00 | R$ 0.00 | R$ 15.59 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 1,743.00 | R$ 477.40 |

## Monthly evolution

| Month | Trades | Win rate | Gross P&L | Fees | Slippage | Net before tax | Tax paid | Net after tax | Equity (before tax) | Equity (after tax) | Cum. return after tax |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2022-01 | 90 | 65.56% | R$ 408.00 | R$ 45.00 | R$ 90.00 | R$ 273.00 | R$ 54.60 | R$ 218.40 | R$ 10,273.00 | R$ 10,218.40 | 2.18% |
| 2022-02 | 78 | 64.10% | R$ 515.00 | R$ 39.00 | R$ 78.00 | R$ 398.00 | R$ 79.60 | R$ 318.40 | R$ 10,671.00 | R$ 10,536.80 | 5.37% |
| 2022-03 | 75 | 60.00% | R$ -696.00 | R$ 37.50 | R$ 75.00 | R$ -808.50 | R$ 10.72 | R$ -819.22 | R$ 9,862.50 | R$ 9,717.58 | -2.82% |
| 2022-04 | 70 | 57.14% | R$ -976.00 | R$ 35.00 | R$ 70.00 | R$ -1,081.00 | R$ 8.48 | R$ -1,089.48 | R$ 8,781.50 | R$ 8,628.09 | -13.72% |
| 2022-05 | 88 | 61.36% | R$ -27.00 | R$ 44.00 | R$ 88.00 | R$ -159.00 | R$ 16.68 | R$ -175.68 | R$ 8,622.50 | R$ 8,452.42 | -15.48% |
| 2022-06 | 78 | 60.26% | R$ 12.00 | R$ 39.00 | R$ 78.00 | R$ -105.00 | R$ 17.14 | R$ -122.14 | R$ 8,517.50 | R$ 8,330.27 | -16.70% |
| 2022-07 | 78 | 65.38% | R$ 1,108.00 | R$ 39.00 | R$ 78.00 | R$ 991.00 | R$ 16.19 | R$ 974.81 | R$ 9,508.50 | R$ 9,305.08 | -6.95% |
| 2022-08 | 87 | 60.92% | R$ -415.00 | R$ 43.50 | R$ 87.00 | R$ -545.50 | R$ 15.63 | R$ -561.13 | R$ 8,963.00 | R$ 8,743.94 | -12.56% |
| 2022-09 | 76 | 67.11% | R$ -375.00 | R$ 38.00 | R$ 76.00 | R$ -489.00 | R$ 20.34 | R$ -509.35 | R$ 8,474.00 | R$ 8,234.60 | -17.65% |
| 2022-10 | 71 | 59.15% | R$ -759.00 | R$ 35.50 | R$ 71.00 | R$ -865.50 | R$ 17.66 | R$ -883.16 | R$ 7,608.50 | R$ 7,351.44 | -26.49% |
| 2022-11 | 80 | 63.75% | R$ 73.00 | R$ 40.00 | R$ 80.00 | R$ -47.00 | R$ 20.81 | R$ -67.81 | R$ 7,561.50 | R$ 7,283.63 | -27.16% |
| 2022-12 | 87 | 72.41% | R$ 766.00 | R$ 43.50 | R$ 87.00 | R$ 635.50 | R$ 22.42 | R$ 613.08 | R$ 8,197.00 | R$ 7,896.71 | -21.03% |
| 2023-01 | 88 | 62.50% | R$ -312.00 | R$ 44.00 | R$ 88.00 | R$ -444.00 | R$ 14.09 | R$ -458.08 | R$ 7,753.00 | R$ 7,438.62 | -25.61% |
| 2023-02 | 73 | 63.01% | R$ 583.00 | R$ 36.50 | R$ 73.00 | R$ 473.50 | R$ 17.64 | R$ 455.87 | R$ 8,226.50 | R$ 7,894.49 | -21.06% |
| 2023-03 | 82 | 60.98% | R$ -396.00 | R$ 41.00 | R$ 82.00 | R$ -519.00 | R$ 13.57 | R$ -532.57 | R$ 7,707.50 | R$ 7,361.92 | -26.38% |
| 2023-04 | 63 | 71.43% | R$ 967.00 | R$ 31.50 | R$ 63.00 | R$ 872.50 | R$ 19.43 | R$ 853.08 | R$ 8,580.00 | R$ 8,215.00 | -17.85% |
| 2023-05 | 80 | 63.75% | R$ -54.00 | R$ 40.00 | R$ 80.00 | R$ -174.00 | R$ 14.52 | R$ -188.51 | R$ 8,406.00 | R$ 8,026.48 | -19.74% |
| 2023-06 | 84 | 61.90% | R$ 648.00 | R$ 42.00 | R$ 84.00 | R$ 522.00 | R$ 13.92 | R$ 508.08 | R$ 8,928.00 | R$ 8,534.56 | -14.65% |
| 2023-07 | 80 | 62.50% | R$ 16.00 | R$ 40.00 | R$ 80.00 | R$ -104.00 | R$ 15.17 | R$ -119.17 | R$ 8,824.00 | R$ 8,415.39 | -15.85% |
| 2023-08 | 92 | 68.48% | R$ 138.00 | R$ 46.00 | R$ 92.00 | R$ 0.00 | R$ 12.27 | R$ -12.27 | R$ 8,824.00 | R$ 8,403.12 | -15.97% |
| 2023-09 | 74 | 56.76% | R$ -570.00 | R$ 37.00 | R$ 74.00 | R$ -681.00 | R$ 7.21 | R$ -688.22 | R$ 8,143.00 | R$ 7,714.91 | -22.85% |
| 2023-10 | 84 | 66.67% | R$ 348.00 | R$ 42.00 | R$ 84.00 | R$ 222.00 | R$ 11.60 | R$ 210.40 | R$ 8,365.00 | R$ 7,925.31 | -20.75% |
| 2023-11 | 79 | 62.03% | R$ -74.00 | R$ 39.50 | R$ 79.00 | R$ -192.50 | R$ 8.56 | R$ -201.06 | R$ 8,172.50 | R$ 7,724.24 | -22.76% |
| 2023-12 | 78 | 65.38% | R$ 14.00 | R$ 39.00 | R$ 78.00 | R$ -103.00 | R$ 10.32 | R$ -113.32 | R$ 8,069.50 | R$ 7,610.93 | -23.89% |
| 2024-01 | 88 | 64.77% | R$ 737.00 | R$ 44.00 | R$ 88.00 | R$ 605.00 | R$ 15.02 | R$ 589.99 | R$ 8,674.50 | R$ 8,200.91 | -17.99% |
| 2024-02 | 66 | 60.61% | R$ -700.00 | R$ 33.00 | R$ 66.00 | R$ -799.00 | R$ 4.43 | R$ -803.43 | R$ 7,875.50 | R$ 7,397.48 | -26.03% |
| 2024-03 | 78 | 60.26% | R$ 243.00 | R$ 39.00 | R$ 78.00 | R$ 126.00 | R$ 8.59 | R$ 117.41 | R$ 8,001.50 | R$ 7,514.89 | -24.85% |
| 2024-04 | 88 | 63.64% | R$ -260.00 | R$ 44.00 | R$ 88.00 | R$ -392.00 | R$ 14.77 | R$ -406.77 | R$ 7,609.50 | R$ 7,108.12 | -28.92% |
| 2024-05 | 85 | 62.35% | R$ 462.00 | R$ 42.50 | R$ 85.00 | R$ 334.50 | R$ 12.44 | R$ 322.06 | R$ 7,944.00 | R$ 7,430.18 | -25.70% |
| 2024-06 | 83 | 69.88% | R$ 763.00 | R$ 41.50 | R$ 83.00 | R$ 638.50 | R$ 13.12 | R$ 625.38 | R$ 8,582.50 | R$ 8,055.55 | -19.44% |
| 2024-07 | 81 | 72.84% | R$ 613.00 | R$ 40.50 | R$ 81.00 | R$ 491.50 | R$ 15.50 | R$ 476.00 | R$ 9,074.00 | R$ 8,531.56 | -14.68% |
| 2024-08 | 84 | 60.71% | R$ -565.00 | R$ 42.00 | R$ 84.00 | R$ -691.00 | R$ 8.09 | R$ -699.09 | R$ 8,383.00 | R$ 7,832.47 | -21.68% |
| 2024-09 | 75 | 62.67% | R$ 126.00 | R$ 37.50 | R$ 75.00 | R$ 13.50 | R$ 13.34 | R$ 0.16 | R$ 8,396.50 | R$ 7,832.63 | -21.67% |
| 2024-10 | 85 | 75.29% | R$ 1,160.00 | R$ 42.50 | R$ 85.00 | R$ 1,032.50 | R$ 18.87 | R$ 1,013.63 | R$ 9,429.00 | R$ 8,846.26 | -11.54% |
| 2024-11 | 66 | 69.70% | R$ -34.00 | R$ 33.00 | R$ 66.00 | R$ -133.00 | R$ 13.28 | R$ -146.28 | R$ 9,296.00 | R$ 8,699.98 | -13.00% |
| 2024-12 | 66 | 69.70% | R$ -269.00 | R$ 33.00 | R$ 66.00 | R$ -368.00 | R$ 15.59 | R$ -383.58 | R$ 8,928.00 | R$ 8,316.40 | -16.84% |

## Charts

### Equity before and after tax

![Equity before and after tax](figures/bollinger_w_20_k_2_rr/equity.png)

### Drawdown

![Drawdown](figures/bollinger_w_20_k_2_rr/drawdown.png)

### Net P&L per session

![Net P&L per session](figures/bollinger_w_20_k_2_rr/daily_pnl.png)

### Net P&L per month

![Net P&L per month](figures/bollinger_w_20_k_2_rr/monthly_pnl.png)

### Cumulative costs

![Cumulative costs](figures/bollinger_w_20_k_2_rr/costs.png)

### Distribution of trade results

![Distribution of trade results](figures/bollinger_w_20_k_2_rr/trade_pnl.png)

### Session of the largest losing trade

![Session of the largest losing trade](figures/bollinger_w_20_k_2_rr/worst_session.png)

## Notes

- Simulated on OHLC bars: fills at the next bar's open, no order book or partial fills.
- Taxes are an estimate for an individual with no other day-trade results that month; not tax advice.
- Price data is not included in this report (provider terms); rerun with `run_experiment` to reproduce it locally.
