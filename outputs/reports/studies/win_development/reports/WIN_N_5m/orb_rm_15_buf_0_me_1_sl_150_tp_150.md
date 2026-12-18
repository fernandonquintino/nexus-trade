# orb_rm_15_buf_0_me_1_sl_150_tp_150: WIN$N 5m

|  |  |
| --- | --- |
| Instrument | WIN$N (WIN (mini Ibovespa future)) |
| Data source | MetaTrader 5 terminal (Clear) |
| Timeframe | 5m |
| Period | 2022-01-01 to 2024-12-31 |
| Sessions in the period | 749 (2022-01-03 to 2024-12-30) |
| Strategy | `opening_range_breakout` (report `orb_rm_15_buf_0_me_1_sl_150_tp_150`) |
| Net P&L before tax | R$ -2,391.00 |
| Net P&L after tax | R$ -2,548.96 |
| Generated | 2026-12-17 21:41 by `nexus_trade.write_report`, code 40ce6c9 |

## Strategy

Opening range breakout (momentum). The opening range is the high and low of the bars
lying entirely within the first `range_minutes` of the official session (09:00 for WIN),
frozen when the range is complete; no position is opened while it forms. Sessions with
any opening-range bar missing are skipped. Afterwards, a close strictly above the range
high plus `breakout_buffer` goes long, strictly below the range low minus the buffer goes
short. Only a new breakout counts: the close must have been back inside the range (or on
the other side) on the previous bar, so a trend staying outside the range does not
re-enter every bar. Executed at the next bar's open, only while flat, at most
`max_entries_per_session` filled entries (baseline 1). Baseline exits: 150-point stop,
150-point target, session close.

| Parameter | Value |
| --- | --- |
| `range_minutes` | `15` |
| `breakout_buffer` | `0.0` |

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
| Entries | only while flat; at most 1 filled per session | strategy definition |
| Stop loss / take profit | stop 150 points, target 150 points from the entry fill, rounded to the tick away from it; stop first when both are inside one bar | user setting or strategy baseline |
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
| Financial | Final capital | R$ 7,609.00 | equity at the last bar (positions are flat) |
| Financial | Gross P&L (before execution costs) | R$ -1,275.00 | at raw bar-open prices, before fees and slippage |
| Financial | Total transaction costs (fees) | R$ 372.00 |  |
| Financial | Total estimated slippage | R$ 744.00 |  |
| Financial | Net P&L (after execution costs) | R$ -2,391.00 | before income tax |
| Financial | Total return | -23.91% | on the initial capital; futures are margined, so this depends on the capital chosen |
| Financial | Annualized return | -8.78% | compounded over 749 sessions, 252 per year |
| Financial | Average daily return | -0.04% | mean over all 749 sessions in the period, including days without trades |
| Trading | Period | 2022-01-03 -> 2024-12-30 |  |
| Trading | Trading days (sessions) | 749 |  |
| Trading | Sessions skipped (incomplete data) | 0 |  |
| Trading | Completed trades | 744 | a reversal closes one trade and opens another |
| Trading | Executions (filled orders) | 1,488 | entries + exits; a reversal is one exit and one entry at the same open |
| Trading | Long trades | 377 | net R$ -1,139.50 |
| Trading | Short trades | 367 | net R$ -1,251.50 |
| Trading | Net P&L long | R$ -1,139.50 | after costs |
| Trading | Net P&L short | R$ -1,251.50 | after costs |
| Trading | Winning trades | 345 | net P&L > 0 |
| Trading | Losing trades | 399 | net P&L < 0 |
| Trading | Win rate | 46.37% |  |
| Trading | Average winning trade | R$ 29.50 |  |
| Trading | Average losing trade | R$ -31.50 |  |
| Trading | Average net P&L per trade | R$ -3.21 | expectancy per trade, after costs |
| Trading | Payoff ratio | 0.94 | mean win / \|mean loss\| |
| Trading | Largest winning trade | R$ 29.50 |  |
| Trading | Largest losing trade | R$ -31.50 |  |
| Trading | Profit factor | 0.81 | sum of wins / \|sum of losses\| |
| Trading | Average trade duration | 0h 08m | entry fill to exit fill |
| Trading | Exits by reason | stop_loss 399, take_profit 345 |  |
| Trading | Ambiguous stop/target bars | 19 | stop and target both inside one bar: the stop was assumed (worst case) |
| Risk | Maximum drawdown | R$ 2,815.00 | peak-to-trough on bar-close equity |
| Risk | Maximum drawdown (%) | 27.15% | relative to the running peak |
| Risk | Sharpe ratio | -1.67 | daily P&L over the initial capital (fixed contracts); annualized (sqrt 252), 749 daily returns, risk-free rate 0.00%/yr; short samples are unreliable |
| Risk | Sortino ratio | -2.20 | daily P&L over the initial capital (fixed contracts); annualized (sqrt 252), target 0%, 749 daily returns |
| Risk | Calmar ratio | -0.32 | annualized return / max drawdown (%) |
| Risk | Profitable months | 36.11% | share of the 36 months with data, months without trades included |
| Risk | Profitable trading days | 46.37% | share of the 744 days with at least one trade |
| Risk | Time in market | 1.53% | share of bars ending with an open position |

## Results after tax

Day-trade income tax applied month by month to the results above. Cash timing is simplified: IRRF is deducted at the end of each profitable session and the DARF at the end of the month (it is actually due on the last business day of the next month).

| Section | Metric | Value | Note |
| --- | --- | ---: | --- |
| After tax | Income tax due | R$ 67.10 | 20% of monthly taxable day-trade profit |
| After tax | IRRF withheld | R$ 101.78 | 1% of each profitable session's net result |
| After tax | DARF paid | R$ 56.19 | tax due minus IRRF credit |
| After tax | Total tax paid | R$ 157.96 | IRRF + DARF (cash out) |
| After tax | Final capital after tax | R$ 7,451.04 | cash basis |
| After tax | Net P&L after tax | R$ -2,548.96 |  |
| After tax | Total return after tax | -25.49% |  |
| After tax | Maximum drawdown after tax | R$ 2,961.45 | peak-to-trough on after-tax equity |
| After tax | Maximum drawdown after tax (%) | 28.60% | relative to the running peak |
| After tax | Loss carryforward left | R$ 2,726.50 | offsets future day-trade gains |
| After tax | IRRF credit left | R$ 90.86 | offsets future day-trade tax |
| After tax | DARF deferred (owed) | R$ 0.00 | below the R$ 10 minimum, payable with a later DARF |

### Monthly tax computation

| Month | Net result | Loss carried in | Taxable | Tax due (20%) | IRRF withheld | IRRF credit used | DARF paid | DARF deferred | Loss carried out | IRRF credit left |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2022-01 | R$ -51.50 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 2.95 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 51.50 | R$ 2.95 |
| 2022-02 | R$ 133.50 | R$ 51.50 | R$ 82.00 | R$ 16.40 | R$ 3.54 | R$ 6.49 | R$ 0.00 | R$ 9.91 | R$ 0.00 | R$ 0.00 |
| 2022-03 | R$ 253.50 | R$ 0.00 | R$ 253.50 | R$ 50.70 | R$ 4.42 | R$ 4.42 | R$ 56.19 | R$ 0.00 | R$ 0.00 | R$ 0.00 |
| 2022-04 | R$ -110.50 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 2.36 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 110.50 | R$ 2.36 |
| 2022-05 | R$ -22.00 | R$ 110.50 | R$ 0.00 | R$ 0.00 | R$ 3.25 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 132.50 | R$ 5.61 |
| 2022-06 | R$ 70.50 | R$ 132.50 | R$ 0.00 | R$ 0.00 | R$ 3.54 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 62.00 | R$ 9.14 |
| 2022-07 | R$ -173.50 | R$ 62.00 | R$ 0.00 | R$ 0.00 | R$ 2.36 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 235.50 | R$ 11.50 |
| 2022-08 | R$ -297.50 | R$ 235.50 | R$ 0.00 | R$ 0.00 | R$ 2.06 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 533.00 | R$ 13.57 |
| 2022-09 | R$ -173.50 | R$ 533.00 | R$ 0.00 | R$ 0.00 | R$ 2.36 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 706.50 | R$ 15.93 |
| 2022-10 | R$ 102.00 | R$ 706.50 | R$ 0.00 | R$ 0.00 | R$ 3.54 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 604.50 | R$ 19.47 |
| 2022-11 | R$ -142.00 | R$ 604.50 | R$ 0.00 | R$ 0.00 | R$ 2.36 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 746.50 | R$ 21.83 |
| 2022-12 | R$ -112.50 | R$ 746.50 | R$ 0.00 | R$ 0.00 | R$ 2.66 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 859.00 | R$ 24.48 |
| 2023-01 | R$ -112.50 | R$ 859.00 | R$ 0.00 | R$ 0.00 | R$ 2.66 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 971.50 | R$ 27.14 |
| 2023-02 | R$ 74.50 | R$ 971.50 | R$ 0.00 | R$ 0.00 | R$ 2.95 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 897.00 | R$ 30.09 |
| 2023-03 | R$ 7.50 | R$ 897.00 | R$ 0.00 | R$ 0.00 | R$ 3.54 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 889.50 | R$ 33.63 |
| 2023-04 | R$ -201.00 | R$ 889.50 | R$ 0.00 | R$ 0.00 | R$ 1.77 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 1,090.50 | R$ 35.40 |
| 2023-05 | R$ -205.00 | R$ 1,090.50 | R$ 0.00 | R$ 0.00 | R$ 2.36 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 1,295.50 | R$ 37.76 |
| 2023-06 | R$ 9.50 | R$ 1,295.50 | R$ 0.00 | R$ 0.00 | R$ 3.25 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 1,286.00 | R$ 41.01 |
| 2023-07 | R$ 192.50 | R$ 1,286.00 | R$ 0.00 | R$ 0.00 | R$ 4.13 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 1,093.50 | R$ 45.14 |
| 2023-08 | R$ -175.50 | R$ 1,093.50 | R$ 0.00 | R$ 0.00 | R$ 2.66 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 1,269.00 | R$ 47.79 |
| 2023-09 | R$ 41.00 | R$ 1,269.00 | R$ 0.00 | R$ 0.00 | R$ 3.25 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 1,228.00 | R$ 51.04 |
| 2023-10 | R$ -417.50 | R$ 1,228.00 | R$ 0.00 | R$ 0.00 | R$ 1.18 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 1,645.50 | R$ 52.22 |
| 2023-11 | R$ 224.00 | R$ 1,645.50 | R$ 0.00 | R$ 0.00 | R$ 4.13 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 1,421.50 | R$ 56.35 |
| 2023-12 | R$ 255.50 | R$ 1,421.50 | R$ 0.00 | R$ 0.00 | R$ 4.13 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 1,166.00 | R$ 60.48 |
| 2024-01 | R$ -83.00 | R$ 1,166.00 | R$ 0.00 | R$ 0.00 | R$ 2.95 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 1,249.00 | R$ 63.43 |
| 2024-02 | R$ -18.00 | R$ 1,249.00 | R$ 0.00 | R$ 0.00 | R$ 2.66 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 1,267.00 | R$ 66.08 |
| 2024-03 | R$ -354.50 | R$ 1,267.00 | R$ 0.00 | R$ 0.00 | R$ 1.18 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 1,621.50 | R$ 67.26 |
| 2024-04 | R$ 39.00 | R$ 1,621.50 | R$ 0.00 | R$ 0.00 | R$ 3.54 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 1,582.50 | R$ 70.80 |
| 2024-05 | R$ -112.50 | R$ 1,582.50 | R$ 0.00 | R$ 0.00 | R$ 2.66 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 1,695.00 | R$ 73.46 |
| 2024-06 | R$ -264.00 | R$ 1,695.00 | R$ 0.00 | R$ 0.00 | R$ 1.77 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 1,959.00 | R$ 75.23 |
| 2024-07 | R$ -236.50 | R$ 1,959.00 | R$ 0.00 | R$ 0.00 | R$ 2.36 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 2,195.50 | R$ 77.59 |
| 2024-08 | R$ -83.00 | R$ 2,195.50 | R$ 0.00 | R$ 0.00 | R$ 2.95 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 2,278.50 | R$ 80.54 |
| 2024-09 | R$ -51.50 | R$ 2,278.50 | R$ 0.00 | R$ 0.00 | R$ 2.95 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 2,330.00 | R$ 83.49 |
| 2024-10 | R$ -297.50 | R$ 2,330.00 | R$ 0.00 | R$ 0.00 | R$ 2.06 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 2,627.50 | R$ 85.55 |
| 2024-11 | R$ -110.50 | R$ 2,627.50 | R$ 0.00 | R$ 0.00 | R$ 2.36 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 2,738.00 | R$ 87.91 |
| 2024-12 | R$ 11.50 | R$ 2,738.00 | R$ 0.00 | R$ 0.00 | R$ 2.95 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 2,726.50 | R$ 90.86 |

## Monthly evolution

| Month | Trades | Win rate | Gross P&L | Fees | Slippage | Net before tax | Tax paid | Net after tax | Equity (before tax) | Equity (after tax) | Cum. return after tax |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2022-01 | 21 | 47.62% | R$ -20.00 | R$ 10.50 | R$ 21.00 | R$ -51.50 | R$ 2.95 | R$ -54.45 | R$ 9,948.50 | R$ 9,945.55 | -0.54% |
| 2022-02 | 19 | 63.16% | R$ 162.00 | R$ 9.50 | R$ 19.00 | R$ 133.50 | R$ 3.54 | R$ 129.96 | R$ 10,082.00 | R$ 10,075.51 | 0.76% |
| 2022-03 | 21 | 71.43% | R$ 285.00 | R$ 10.50 | R$ 21.00 | R$ 253.50 | R$ 60.61 | R$ 192.89 | R$ 10,335.50 | R$ 10,268.40 | 2.68% |
| 2022-04 | 19 | 42.11% | R$ -82.00 | R$ 9.50 | R$ 19.00 | R$ -110.50 | R$ 2.36 | R$ -112.86 | R$ 10,225.00 | R$ 10,155.54 | 1.56% |
| 2022-05 | 22 | 50.00% | R$ 11.00 | R$ 11.00 | R$ 22.00 | R$ -22.00 | R$ 3.25 | R$ -25.25 | R$ 10,203.00 | R$ 10,130.30 | 1.30% |
| 2022-06 | 21 | 57.14% | R$ 102.00 | R$ 10.50 | R$ 21.00 | R$ 70.50 | R$ 3.54 | R$ 66.96 | R$ 10,273.50 | R$ 10,197.25 | 1.97% |
| 2022-07 | 21 | 38.10% | R$ -142.00 | R$ 10.50 | R$ 21.00 | R$ -173.50 | R$ 2.36 | R$ -175.86 | R$ 10,100.00 | R$ 10,021.40 | 0.21% |
| 2022-08 | 23 | 30.43% | R$ -263.00 | R$ 11.50 | R$ 23.00 | R$ -297.50 | R$ 2.06 | R$ -299.56 | R$ 9,802.50 | R$ 9,721.83 | -2.78% |
| 2022-09 | 21 | 38.10% | R$ -142.00 | R$ 10.50 | R$ 21.00 | R$ -173.50 | R$ 2.36 | R$ -175.86 | R$ 9,629.00 | R$ 9,545.97 | -4.54% |
| 2022-10 | 20 | 60.00% | R$ 132.00 | R$ 10.00 | R$ 20.00 | R$ 102.00 | R$ 3.54 | R$ 98.46 | R$ 9,731.00 | R$ 9,644.43 | -3.56% |
| 2022-11 | 20 | 40.00% | R$ -112.00 | R$ 10.00 | R$ 20.00 | R$ -142.00 | R$ 2.36 | R$ -144.36 | R$ 9,589.00 | R$ 9,500.07 | -5.00% |
| 2022-12 | 21 | 42.86% | R$ -81.00 | R$ 10.50 | R$ 21.00 | R$ -112.50 | R$ 2.66 | R$ -115.16 | R$ 9,476.50 | R$ 9,384.91 | -6.15% |
| 2023-01 | 21 | 42.86% | R$ -81.00 | R$ 10.50 | R$ 21.00 | R$ -112.50 | R$ 2.66 | R$ -115.16 | R$ 9,364.00 | R$ 9,269.76 | -7.30% |
| 2023-02 | 17 | 58.82% | R$ 100.00 | R$ 8.50 | R$ 17.00 | R$ 74.50 | R$ 2.95 | R$ 71.55 | R$ 9,438.50 | R$ 9,341.31 | -6.59% |
| 2023-03 | 23 | 52.17% | R$ 42.00 | R$ 11.50 | R$ 23.00 | R$ 7.50 | R$ 3.54 | R$ 3.96 | R$ 9,446.00 | R$ 9,345.27 | -6.55% |
| 2023-04 | 18 | 33.33% | R$ -174.00 | R$ 9.00 | R$ 18.00 | R$ -201.00 | R$ 1.77 | R$ -202.77 | R$ 9,245.00 | R$ 9,142.50 | -8.57% |
| 2023-05 | 22 | 36.36% | R$ -172.00 | R$ 11.00 | R$ 22.00 | R$ -205.00 | R$ 2.36 | R$ -207.36 | R$ 9,040.00 | R$ 8,935.14 | -10.65% |
| 2023-06 | 21 | 52.38% | R$ 41.00 | R$ 10.50 | R$ 21.00 | R$ 9.50 | R$ 3.25 | R$ 6.25 | R$ 9,049.50 | R$ 8,941.40 | -10.59% |
| 2023-07 | 21 | 66.67% | R$ 224.00 | R$ 10.50 | R$ 21.00 | R$ 192.50 | R$ 4.13 | R$ 188.37 | R$ 9,242.00 | R$ 9,129.76 | -8.70% |
| 2023-08 | 23 | 39.13% | R$ -141.00 | R$ 11.50 | R$ 23.00 | R$ -175.50 | R$ 2.66 | R$ -178.16 | R$ 9,066.50 | R$ 8,951.61 | -10.48% |
| 2023-09 | 20 | 55.00% | R$ 71.00 | R$ 10.00 | R$ 20.00 | R$ 41.00 | R$ 3.25 | R$ 37.76 | R$ 9,107.50 | R$ 8,989.36 | -10.11% |
| 2023-10 | 21 | 19.05% | R$ -386.00 | R$ 10.50 | R$ 21.00 | R$ -417.50 | R$ 1.18 | R$ -418.68 | R$ 8,690.00 | R$ 8,570.68 | -14.29% |
| 2023-11 | 20 | 70.00% | R$ 254.00 | R$ 10.00 | R$ 20.00 | R$ 224.00 | R$ 4.13 | R$ 219.87 | R$ 8,914.00 | R$ 8,790.56 | -12.09% |
| 2023-12 | 19 | 73.68% | R$ 284.00 | R$ 9.50 | R$ 19.00 | R$ 255.50 | R$ 4.13 | R$ 251.37 | R$ 9,169.50 | R$ 9,041.92 | -9.58% |
| 2024-01 | 22 | 45.45% | R$ -50.00 | R$ 11.00 | R$ 22.00 | R$ -83.00 | R$ 2.95 | R$ -85.95 | R$ 9,086.50 | R$ 8,955.98 | -10.44% |
| 2024-02 | 18 | 50.00% | R$ 9.00 | R$ 9.00 | R$ 18.00 | R$ -18.00 | R$ 2.66 | R$ -20.66 | R$ 9,068.50 | R$ 8,935.32 | -10.65% |
| 2024-03 | 19 | 21.05% | R$ -326.00 | R$ 9.50 | R$ 19.00 | R$ -354.50 | R$ 1.18 | R$ -355.68 | R$ 8,714.00 | R$ 8,579.64 | -14.20% |
| 2024-04 | 22 | 54.55% | R$ 72.00 | R$ 11.00 | R$ 22.00 | R$ 39.00 | R$ 3.54 | R$ 35.46 | R$ 8,753.00 | R$ 8,615.10 | -13.85% |
| 2024-05 | 21 | 42.86% | R$ -81.00 | R$ 10.50 | R$ 21.00 | R$ -112.50 | R$ 2.66 | R$ -115.16 | R$ 8,640.50 | R$ 8,499.94 | -15.00% |
| 2024-06 | 20 | 30.00% | R$ -234.00 | R$ 10.00 | R$ 20.00 | R$ -264.00 | R$ 1.77 | R$ -265.77 | R$ 8,376.50 | R$ 8,234.18 | -17.66% |
| 2024-07 | 23 | 34.78% | R$ -202.00 | R$ 11.50 | R$ 23.00 | R$ -236.50 | R$ 2.36 | R$ -238.86 | R$ 8,140.00 | R$ 7,995.32 | -20.05% |
| 2024-08 | 22 | 45.45% | R$ -50.00 | R$ 11.00 | R$ 22.00 | R$ -83.00 | R$ 2.95 | R$ -85.95 | R$ 8,057.00 | R$ 7,909.37 | -20.91% |
| 2024-09 | 21 | 47.62% | R$ -20.00 | R$ 10.50 | R$ 21.00 | R$ -51.50 | R$ 2.95 | R$ -54.45 | R$ 8,005.50 | R$ 7,854.92 | -21.45% |
| 2024-10 | 23 | 30.43% | R$ -263.00 | R$ 11.50 | R$ 23.00 | R$ -297.50 | R$ 2.06 | R$ -299.56 | R$ 7,708.00 | R$ 7,555.35 | -24.45% |
| 2024-11 | 19 | 42.11% | R$ -82.00 | R$ 9.50 | R$ 19.00 | R$ -110.50 | R$ 2.36 | R$ -112.86 | R$ 7,597.50 | R$ 7,442.49 | -25.58% |
| 2024-12 | 19 | 52.63% | R$ 40.00 | R$ 9.50 | R$ 19.00 | R$ 11.50 | R$ 2.95 | R$ 8.55 | R$ 7,609.00 | R$ 7,451.04 | -25.49% |

## Charts

### Equity before and after tax

![Equity before and after tax](figures/orb_rm_15_buf_0_me_1_sl_150_tp_150/equity.png)

### Drawdown

![Drawdown](figures/orb_rm_15_buf_0_me_1_sl_150_tp_150/drawdown.png)

### Net P&L per session

![Net P&L per session](figures/orb_rm_15_buf_0_me_1_sl_150_tp_150/daily_pnl.png)

### Net P&L per month

![Net P&L per month](figures/orb_rm_15_buf_0_me_1_sl_150_tp_150/monthly_pnl.png)

### Cumulative costs

![Cumulative costs](figures/orb_rm_15_buf_0_me_1_sl_150_tp_150/costs.png)

### Distribution of trade results

![Distribution of trade results](figures/orb_rm_15_buf_0_me_1_sl_150_tp_150/trade_pnl.png)

### Session of the largest losing trade

![Session of the largest losing trade](figures/orb_rm_15_buf_0_me_1_sl_150_tp_150/worst_session.png)

## Notes

- Simulated on OHLC bars: fills at the next bar's open, no order book or partial fills.
- Taxes are an estimate for an individual with no other day-trade results that month; not tax advice.
- Price data is not included in this report (provider terms); rerun with `run_experiment` to reproduce it locally.
