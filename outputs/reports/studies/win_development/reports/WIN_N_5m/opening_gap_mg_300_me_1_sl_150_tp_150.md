# opening_gap_mg_300_me_1_sl_150_tp_150: WIN$N 5m

|  |  |
| --- | --- |
| Instrument | WIN$N (WIN (mini Ibovespa future)) |
| Data source | MetaTrader 5 terminal (Clear) |
| Timeframe | 5m |
| Period | 2022-01-01 to 2024-12-31 |
| Sessions in the period | 749 (2022-01-03 to 2024-12-30) |
| Strategy | `opening_gap_reversal` (report `opening_gap_mg_300_me_1_sl_150_tp_150`) |
| Net P&L before tax | R$ -815.00 |
| Net P&L after tax | R$ -870.17 |
| Generated | 2026-12-17 21:41 by `nexus_trade.write_report`, code 40ce6c9 |

## Strategy

Opening gap reversal. Gap = open of the session's first bar minus the last traded close of
the previous session (not the settlement price). A gap of at least `min_gap` points is
faded: an up gap goes short, a down gap goes long. The decision needs the opening price,
so it is taken at the close of the first bar and executed at the next bar's open (never
at the opening price itself). One entry per session; baseline exits: 150-point stop,
150-point target, session close. A session is skipped (column `gap_status`) when there
is no previous session in the data, the previous session's data ends before its official
close, the current session's data starts after the official open, the previous session is
more than 4 days earlier (possible missing data), or a futures contract roll lies between
the two closes (needs the `contract` column; without roll metadata every gap is skipped,
since a roll gap is not a trading opportunity).

| Parameter | Value |
| --- | --- |
| `min_gap` | `300.0` |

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
| Financial | Final capital | R$ 9,185.00 | equity at the last bar (positions are flat) |
| Financial | Gross P&L (before execution costs) | R$ -233.00 | at raw bar-open prices, before fees and slippage |
| Financial | Total transaction costs (fees) | R$ 194.00 |  |
| Financial | Total estimated slippage | R$ 388.00 |  |
| Financial | Net P&L (after execution costs) | R$ -815.00 | before income tax |
| Financial | Total return | -8.15% | on the initial capital; futures are margined, so this depends on the capital chosen |
| Financial | Annualized return | -2.82% | compounded over 749 sessions, 252 per year |
| Financial | Average daily return | -0.01% | mean over all 749 sessions in the period, including days without trades |
| Trading | Period | 2022-01-03 -> 2024-12-30 |  |
| Trading | Trading days (sessions) | 749 |  |
| Trading | Sessions skipped (incomplete data) | 0 |  |
| Trading | Completed trades | 388 | a reversal closes one trade and opens another |
| Trading | Executions (filled orders) | 776 | entries + exits; a reversal is one exit and one entry at the same open |
| Trading | Long trades | 191 | net R$ -282.50 |
| Trading | Short trades | 197 | net R$ -532.50 |
| Trading | Net P&L long | R$ -282.50 | after costs |
| Trading | Net P&L short | R$ -532.50 | after costs |
| Trading | Winning trades | 187 | net P&L > 0 |
| Trading | Losing trades | 201 | net P&L < 0 |
| Trading | Win rate | 48.20% |  |
| Trading | Average winning trade | R$ 29.50 |  |
| Trading | Average losing trade | R$ -31.50 |  |
| Trading | Average net P&L per trade | R$ -2.10 | expectancy per trade, after costs |
| Trading | Payoff ratio | 0.94 | mean win / \|mean loss\| |
| Trading | Largest winning trade | R$ 29.50 |  |
| Trading | Largest losing trade | R$ -31.50 |  |
| Trading | Profit factor | 0.87 | sum of wins / \|sum of losses\| |
| Trading | Average trade duration | 0h 04m | entry fill to exit fill |
| Trading | Exits by reason | stop_loss 201, take_profit 187 |  |
| Trading | Ambiguous stop/target bars | 13 | stop and target both inside one bar: the stop was assumed (worst case) |
| Risk | Maximum drawdown | R$ 1,426.50 | peak-to-trough on bar-close equity |
| Risk | Maximum drawdown (%) | 14.10% | relative to the running peak |
| Risk | Sharpe ratio | -0.79 | daily P&L over the initial capital (fixed contracts); annualized (sqrt 252), 749 daily returns, risk-free rate 0.00%/yr; short samples are unreliable |
| Risk | Sortino ratio | -1.06 | daily P&L over the initial capital (fixed contracts); annualized (sqrt 252), target 0%, 749 daily returns |
| Risk | Calmar ratio | -0.20 | annualized return / max drawdown (%) |
| Risk | Profitable months | 44.44% | share of the 36 months with data, months without trades included |
| Risk | Profitable trading days | 48.20% | share of the 388 days with at least one trade |
| Risk | Time in market | 0.41% | share of bars ending with an open position |

## Results after tax

Day-trade income tax applied month by month to the results above. Cash timing is simplified: IRRF is deducted at the end of each profitable session and the DARF at the end of the month (it is actually due on the last business day of the next month).

| Section | Metric | Value | Note |
| --- | --- | ---: | --- |
| After tax | Income tax due | R$ 12.00 | 20% of monthly taxable day-trade profit |
| After tax | IRRF withheld | R$ 55.16 | 1% of each profitable session's net result |
| After tax | DARF paid | R$ 0.00 | tax due minus IRRF credit |
| After tax | Total tax paid | R$ 55.16 | IRRF + DARF (cash out) |
| After tax | Final capital after tax | R$ 9,129.83 | cash basis |
| After tax | Net P&L after tax | R$ -870.17 |  |
| After tax | Total return after tax | -8.70% |  |
| After tax | Maximum drawdown after tax | R$ 1,459.24 | peak-to-trough on after-tax equity |
| After tax | Maximum drawdown after tax (%) | 14.44% | relative to the running peak |
| After tax | Loss carryforward left | R$ 875.00 | offsets future day-trade gains |
| After tax | IRRF credit left | R$ 45.43 | offsets future day-trade tax |
| After tax | DARF deferred (owed) | R$ 2.27 | below the R$ 10 minimum, payable with a later DARF |

### Monthly tax computation

| Month | Net result | Loss carried in | Taxable | Tax due (20%) | IRRF withheld | IRRF credit used | DARF paid | DARF deferred | Loss carried out | IRRF credit left |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2022-01 | R$ -73.00 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 1.48 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 73.00 | R$ 1.48 |
| 2022-02 | R$ 51.00 | R$ 73.00 | R$ 0.00 | R$ 0.00 | R$ 1.77 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 22.00 | R$ 3.25 |
| 2022-03 | R$ 19.50 | R$ 22.00 | R$ 0.00 | R$ 0.00 | R$ 1.77 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 2.50 | R$ 5.02 |
| 2022-04 | R$ -12.00 | R$ 2.50 | R$ 0.00 | R$ 0.00 | R$ 1.77 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 14.50 | R$ 6.79 |
| 2022-05 | R$ 74.50 | R$ 14.50 | R$ 60.00 | R$ 12.00 | R$ 2.95 | R$ 9.73 | R$ 0.00 | R$ 2.27 | R$ 0.00 | R$ 0.00 |
| 2022-06 | R$ -106.50 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 1.77 | R$ 0.00 | R$ 0.00 | R$ 2.27 | R$ 106.50 | R$ 1.77 |
| 2022-07 | R$ -167.50 | R$ 106.50 | R$ 0.00 | R$ 0.00 | R$ 1.48 | R$ 0.00 | R$ 0.00 | R$ 2.27 | R$ 274.00 | R$ 3.25 |
| 2022-08 | R$ 21.50 | R$ 274.00 | R$ 0.00 | R$ 0.00 | R$ 1.48 | R$ 0.00 | R$ 0.00 | R$ 2.27 | R$ 252.50 | R$ 4.72 |
| 2022-09 | R$ -138.00 | R$ 252.50 | R$ 0.00 | R$ 0.00 | R$ 1.77 | R$ 0.00 | R$ 0.00 | R$ 2.27 | R$ 390.50 | R$ 6.49 |
| 2022-10 | R$ -45.50 | R$ 390.50 | R$ 0.00 | R$ 0.00 | R$ 2.06 | R$ 0.00 | R$ 0.00 | R$ 2.27 | R$ 436.00 | R$ 8.55 |
| 2022-11 | R$ 104.00 | R$ 436.00 | R$ 0.00 | R$ 0.00 | R$ 3.25 | R$ 0.00 | R$ 0.00 | R$ 2.27 | R$ 332.00 | R$ 11.80 |
| 2022-12 | R$ 21.50 | R$ 332.00 | R$ 0.00 | R$ 0.00 | R$ 1.48 | R$ 0.00 | R$ 0.00 | R$ 2.27 | R$ 310.50 | R$ 13.28 |
| 2023-01 | R$ -14.00 | R$ 310.50 | R$ 0.00 | R$ 0.00 | R$ 2.06 | R$ 0.00 | R$ 0.00 | R$ 2.27 | R$ 324.50 | R$ 15.34 |
| 2023-02 | R$ -41.50 | R$ 324.50 | R$ 0.00 | R$ 0.00 | R$ 1.48 | R$ 0.00 | R$ 0.00 | R$ 2.27 | R$ 366.00 | R$ 16.82 |
| 2023-03 | R$ -12.00 | R$ 366.00 | R$ 0.00 | R$ 0.00 | R$ 1.77 | R$ 0.00 | R$ 0.00 | R$ 2.27 | R$ 378.00 | R$ 18.59 |
| 2023-04 | R$ -161.50 | R$ 378.00 | R$ 0.00 | R$ 0.00 | R$ 0.59 | R$ 0.00 | R$ 0.00 | R$ 2.27 | R$ 539.50 | R$ 19.18 |
| 2023-05 | R$ -163.50 | R$ 539.50 | R$ 0.00 | R$ 0.00 | R$ 0.89 | R$ 0.00 | R$ 0.00 | R$ 2.27 | R$ 703.00 | R$ 20.06 |
| 2023-06 | R$ 51.00 | R$ 703.00 | R$ 0.00 | R$ 0.00 | R$ 1.77 | R$ 0.00 | R$ 0.00 | R$ 2.27 | R$ 652.00 | R$ 21.83 |
| 2023-07 | R$ -256.00 | R$ 652.00 | R$ 0.00 | R$ 0.00 | R$ 0.59 | R$ 0.00 | R$ 0.00 | R$ 2.27 | R$ 908.00 | R$ 22.42 |
| 2023-08 | R$ -134.00 | R$ 908.00 | R$ 0.00 | R$ 0.00 | R$ 1.18 | R$ 0.00 | R$ 0.00 | R$ 2.27 | R$ 1,042.00 | R$ 23.60 |
| 2023-09 | R$ -12.00 | R$ 1,042.00 | R$ 0.00 | R$ 0.00 | R$ 1.77 | R$ 0.00 | R$ 0.00 | R$ 2.27 | R$ 1,054.00 | R$ 25.37 |
| 2023-10 | R$ 19.50 | R$ 1,054.00 | R$ 0.00 | R$ 0.00 | R$ 1.77 | R$ 0.00 | R$ 0.00 | R$ 2.27 | R$ 1,034.50 | R$ 27.14 |
| 2023-11 | R$ -96.50 | R$ 1,034.50 | R$ 0.00 | R$ 0.00 | R$ 0.29 | R$ 0.00 | R$ 0.00 | R$ 2.27 | R$ 1,131.00 | R$ 27.44 |
| 2023-12 | R$ -96.50 | R$ 1,131.00 | R$ 0.00 | R$ 0.00 | R$ 0.29 | R$ 0.00 | R$ 0.00 | R$ 2.27 | R$ 1,227.50 | R$ 27.73 |
| 2024-01 | R$ 17.50 | R$ 1,227.50 | R$ 0.00 | R$ 0.00 | R$ 2.06 | R$ 0.00 | R$ 0.00 | R$ 2.27 | R$ 1,210.00 | R$ 29.80 |
| 2024-02 | R$ -71.00 | R$ 1,210.00 | R$ 0.00 | R$ 0.00 | R$ 1.18 | R$ 0.00 | R$ 0.00 | R$ 2.27 | R$ 1,281.00 | R$ 30.98 |
| 2024-03 | R$ 25.50 | R$ 1,281.00 | R$ 0.00 | R$ 0.00 | R$ 0.89 | R$ 0.00 | R$ 0.00 | R$ 2.27 | R$ 1,255.50 | R$ 31.86 |
| 2024-04 | R$ 139.50 | R$ 1,255.50 | R$ 0.00 | R$ 0.00 | R$ 2.66 | R$ 0.00 | R$ 0.00 | R$ 2.27 | R$ 1,116.00 | R$ 34.52 |
| 2024-05 | R$ -100.50 | R$ 1,116.00 | R$ 0.00 | R$ 0.00 | R$ 0.89 | R$ 0.00 | R$ 0.00 | R$ 2.27 | R$ 1,216.50 | R$ 35.40 |
| 2024-06 | R$ 147.50 | R$ 1,216.50 | R$ 0.00 | R$ 0.00 | R$ 1.48 | R$ 0.00 | R$ 0.00 | R$ 2.27 | R$ 1,069.00 | R$ 36.88 |
| 2024-07 | R$ 82.50 | R$ 1,069.00 | R$ 0.00 | R$ 0.00 | R$ 1.77 | R$ 0.00 | R$ 0.00 | R$ 2.27 | R$ 986.50 | R$ 38.65 |
| 2024-08 | R$ 23.50 | R$ 986.50 | R$ 0.00 | R$ 0.00 | R$ 1.18 | R$ 0.00 | R$ 0.00 | R$ 2.27 | R$ 963.00 | R$ 39.83 |
| 2024-09 | R$ 141.50 | R$ 963.00 | R$ 0.00 | R$ 0.00 | R$ 2.36 | R$ 0.00 | R$ 0.00 | R$ 2.27 | R$ 821.50 | R$ 42.19 |
| 2024-10 | R$ -6.00 | R$ 821.50 | R$ 0.00 | R$ 0.00 | R$ 0.89 | R$ 0.00 | R$ 0.00 | R$ 2.27 | R$ 827.50 | R$ 43.07 |
| 2024-11 | R$ -71.00 | R$ 827.50 | R$ 0.00 | R$ 0.00 | R$ 1.18 | R$ 0.00 | R$ 0.00 | R$ 2.27 | R$ 898.50 | R$ 44.25 |
| 2024-12 | R$ 23.50 | R$ 898.50 | R$ 0.00 | R$ 0.00 | R$ 1.18 | R$ 0.00 | R$ 0.00 | R$ 2.27 | R$ 875.00 | R$ 45.43 |

## Monthly evolution

| Month | Trades | Win rate | Gross P&L | Fees | Slippage | Net before tax | Tax paid | Net after tax | Equity (before tax) | Equity (after tax) | Cum. return after tax |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2022-01 | 12 | 41.67% | R$ -55.00 | R$ 6.00 | R$ 12.00 | R$ -73.00 | R$ 1.48 | R$ -74.47 | R$ 9,927.00 | R$ 9,925.52 | -0.74% |
| 2022-02 | 10 | 60.00% | R$ 66.00 | R$ 5.00 | R$ 10.00 | R$ 51.00 | R$ 1.77 | R$ 49.23 | R$ 9,978.00 | R$ 9,974.75 | -0.25% |
| 2022-03 | 11 | 54.55% | R$ 36.00 | R$ 5.50 | R$ 11.00 | R$ 19.50 | R$ 1.77 | R$ 17.73 | R$ 9,997.50 | R$ 9,992.49 | -0.08% |
| 2022-04 | 12 | 50.00% | R$ 6.00 | R$ 6.00 | R$ 12.00 | R$ -12.00 | R$ 1.77 | R$ -13.77 | R$ 9,985.50 | R$ 9,978.72 | -0.21% |
| 2022-05 | 17 | 58.82% | R$ 100.00 | R$ 8.50 | R$ 17.00 | R$ 74.50 | R$ 2.95 | R$ 71.55 | R$ 10,060.00 | R$ 10,050.26 | 0.50% |
| 2022-06 | 15 | 40.00% | R$ -84.00 | R$ 7.50 | R$ 15.00 | R$ -106.50 | R$ 1.77 | R$ -108.27 | R$ 9,953.50 | R$ 9,942.00 | -0.58% |
| 2022-07 | 15 | 33.33% | R$ -145.00 | R$ 7.50 | R$ 15.00 | R$ -167.50 | R$ 1.48 | R$ -168.97 | R$ 9,786.00 | R$ 9,773.02 | -2.27% |
| 2022-08 | 9 | 55.56% | R$ 35.00 | R$ 4.50 | R$ 9.00 | R$ 21.50 | R$ 1.48 | R$ 20.02 | R$ 9,807.50 | R$ 9,793.05 | -2.07% |
| 2022-09 | 16 | 37.50% | R$ -114.00 | R$ 8.00 | R$ 16.00 | R$ -138.00 | R$ 1.77 | R$ -139.77 | R$ 9,669.50 | R$ 9,653.27 | -3.47% |
| 2022-10 | 15 | 46.67% | R$ -23.00 | R$ 7.50 | R$ 15.00 | R$ -45.50 | R$ 2.06 | R$ -47.56 | R$ 9,624.00 | R$ 9,605.71 | -3.94% |
| 2022-11 | 18 | 61.11% | R$ 131.00 | R$ 9.00 | R$ 18.00 | R$ 104.00 | R$ 3.25 | R$ 100.75 | R$ 9,728.00 | R$ 9,706.47 | -2.94% |
| 2022-12 | 9 | 55.56% | R$ 35.00 | R$ 4.50 | R$ 9.00 | R$ 21.50 | R$ 1.48 | R$ 20.02 | R$ 9,749.50 | R$ 9,726.49 | -2.74% |
| 2023-01 | 14 | 50.00% | R$ 7.00 | R$ 7.00 | R$ 14.00 | R$ -14.00 | R$ 2.06 | R$ -16.07 | R$ 9,735.50 | R$ 9,710.42 | -2.90% |
| 2023-02 | 11 | 45.45% | R$ -25.00 | R$ 5.50 | R$ 11.00 | R$ -41.50 | R$ 1.48 | R$ -42.98 | R$ 9,694.00 | R$ 9,667.45 | -3.33% |
| 2023-03 | 12 | 50.00% | R$ 6.00 | R$ 6.00 | R$ 12.00 | R$ -12.00 | R$ 1.77 | R$ -13.77 | R$ 9,682.00 | R$ 9,653.68 | -3.46% |
| 2023-04 | 9 | 22.22% | R$ -148.00 | R$ 4.50 | R$ 9.00 | R$ -161.50 | R$ 0.59 | R$ -162.09 | R$ 9,520.50 | R$ 9,491.59 | -5.08% |
| 2023-05 | 11 | 27.27% | R$ -147.00 | R$ 5.50 | R$ 11.00 | R$ -163.50 | R$ 0.89 | R$ -164.38 | R$ 9,357.00 | R$ 9,327.20 | -6.73% |
| 2023-06 | 10 | 60.00% | R$ 66.00 | R$ 5.00 | R$ 10.00 | R$ 51.00 | R$ 1.77 | R$ 49.23 | R$ 9,408.00 | R$ 9,376.43 | -6.24% |
| 2023-07 | 12 | 16.67% | R$ -238.00 | R$ 6.00 | R$ 12.00 | R$ -256.00 | R$ 0.59 | R$ -256.59 | R$ 9,152.00 | R$ 9,119.84 | -8.80% |
| 2023-08 | 12 | 33.33% | R$ -116.00 | R$ 6.00 | R$ 12.00 | R$ -134.00 | R$ 1.18 | R$ -135.18 | R$ 9,018.00 | R$ 8,984.66 | -10.15% |
| 2023-09 | 12 | 50.00% | R$ 6.00 | R$ 6.00 | R$ 12.00 | R$ -12.00 | R$ 1.77 | R$ -13.77 | R$ 9,006.00 | R$ 8,970.90 | -10.29% |
| 2023-10 | 11 | 54.55% | R$ 36.00 | R$ 5.50 | R$ 11.00 | R$ 19.50 | R$ 1.77 | R$ 17.73 | R$ 9,025.50 | R$ 8,988.62 | -10.11% |
| 2023-11 | 5 | 20.00% | R$ -89.00 | R$ 2.50 | R$ 5.00 | R$ -96.50 | R$ 0.29 | R$ -96.80 | R$ 8,929.00 | R$ 8,891.83 | -11.08% |
| 2023-12 | 5 | 20.00% | R$ -89.00 | R$ 2.50 | R$ 5.00 | R$ -96.50 | R$ 0.29 | R$ -96.80 | R$ 8,832.50 | R$ 8,795.03 | -12.05% |
| 2024-01 | 13 | 53.85% | R$ 37.00 | R$ 6.50 | R$ 13.00 | R$ 17.50 | R$ 2.06 | R$ 15.44 | R$ 8,850.00 | R$ 8,810.47 | -11.90% |
| 2024-02 | 10 | 40.00% | R$ -56.00 | R$ 5.00 | R$ 10.00 | R$ -71.00 | R$ 1.18 | R$ -72.18 | R$ 8,779.00 | R$ 8,738.29 | -12.62% |
| 2024-03 | 5 | 60.00% | R$ 33.00 | R$ 2.50 | R$ 5.00 | R$ 25.50 | R$ 0.89 | R$ 24.61 | R$ 8,804.50 | R$ 8,762.91 | -12.37% |
| 2024-04 | 13 | 69.23% | R$ 159.00 | R$ 6.50 | R$ 13.00 | R$ 139.50 | R$ 2.66 | R$ 136.84 | R$ 8,944.00 | R$ 8,899.75 | -11.00% |
| 2024-05 | 9 | 33.33% | R$ -87.00 | R$ 4.50 | R$ 9.00 | R$ -100.50 | R$ 0.89 | R$ -101.39 | R$ 8,843.50 | R$ 8,798.36 | -12.02% |
| 2024-06 | 5 | 100.00% | R$ 155.00 | R$ 2.50 | R$ 5.00 | R$ 147.50 | R$ 1.48 | R$ 146.03 | R$ 8,991.00 | R$ 8,944.39 | -10.56% |
| 2024-07 | 9 | 66.67% | R$ 96.00 | R$ 4.50 | R$ 9.00 | R$ 82.50 | R$ 1.77 | R$ 80.73 | R$ 9,073.50 | R$ 9,025.12 | -9.75% |
| 2024-08 | 7 | 57.14% | R$ 34.00 | R$ 3.50 | R$ 7.00 | R$ 23.50 | R$ 1.18 | R$ 22.32 | R$ 9,097.00 | R$ 9,047.44 | -9.53% |
| 2024-09 | 11 | 72.73% | R$ 158.00 | R$ 5.50 | R$ 11.00 | R$ 141.50 | R$ 2.36 | R$ 139.14 | R$ 9,238.50 | R$ 9,186.58 | -8.13% |
| 2024-10 | 6 | 50.00% | R$ 3.00 | R$ 3.00 | R$ 6.00 | R$ -6.00 | R$ 0.89 | R$ -6.88 | R$ 9,232.50 | R$ 9,179.69 | -8.20% |
| 2024-11 | 10 | 40.00% | R$ -56.00 | R$ 5.00 | R$ 10.00 | R$ -71.00 | R$ 1.18 | R$ -72.18 | R$ 9,161.50 | R$ 9,107.51 | -8.92% |
| 2024-12 | 7 | 57.14% | R$ 34.00 | R$ 3.50 | R$ 7.00 | R$ 23.50 | R$ 1.18 | R$ 22.32 | R$ 9,185.00 | R$ 9,129.83 | -8.70% |

## Charts

### Equity before and after tax

![Equity before and after tax](figures/opening_gap_mg_300_me_1_sl_150_tp_150/equity.png)

### Drawdown

![Drawdown](figures/opening_gap_mg_300_me_1_sl_150_tp_150/drawdown.png)

### Net P&L per session

![Net P&L per session](figures/opening_gap_mg_300_me_1_sl_150_tp_150/daily_pnl.png)

### Net P&L per month

![Net P&L per month](figures/opening_gap_mg_300_me_1_sl_150_tp_150/monthly_pnl.png)

### Cumulative costs

![Cumulative costs](figures/opening_gap_mg_300_me_1_sl_150_tp_150/costs.png)

### Distribution of trade results

![Distribution of trade results](figures/opening_gap_mg_300_me_1_sl_150_tp_150/trade_pnl.png)

### Session of the largest losing trade

![Session of the largest losing trade](figures/opening_gap_mg_300_me_1_sl_150_tp_150/worst_session.png)

## Notes

- Simulated on OHLC bars: fills at the next bar's open, no order book or partial fills.
- Taxes are an estimate for an individual with no other day-trade results that month; not tax advice.
- Price data is not included in this report (provider terms); rerun with `run_experiment` to reproduce it locally.
