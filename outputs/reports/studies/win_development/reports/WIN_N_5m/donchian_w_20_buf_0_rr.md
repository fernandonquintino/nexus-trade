# donchian_w_20_buf_0_rr: WIN$N 5m

|  |  |
| --- | --- |
| Instrument | WIN$N (WIN (mini Ibovespa future)) |
| Data source | MetaTrader 5 terminal (Clear) |
| Timeframe | 5m |
| Period | 2022-01-01 to 2024-12-31 |
| Sessions in the period | 749 (2022-01-03 to 2024-12-30) |
| Strategy | `donchian_breakout` (report `donchian_w_20_buf_0_rr`) |
| Net P&L before tax | R$ -4,542.50 |
| Net P&L after tax | R$ -5,177.22 |
| Generated | 2026-12-17 21:39 by `nexus_trade.write_report`, code 40ce6c9 |

## Strategy

Donchian channel breakout (momentum). The channel is the highest high and lowest low of
the previous `window` bars, excluding the current bar. A close above the upper band plus
`breakout_buffer` gives +1 (go long, reversing a short); a close below the lower band
minus the buffer gives -1 (go short on WIN; exit the long on cash equities). Exit: the
opposite breakout, or the session close. The signal repeats while the close stays
outside the channel; repeating the current direction does nothing (no pyramiding), but
after a risk exit (stop, target, holding time) the next bar still outside the channel
re-enters. With `reset_each_session` / `reset_on_roll` the channel restarts at session /
contract boundaries.

| Parameter | Value |
| --- | --- |
| `window` | `20` |
| `breakout_buffer` | `0.0` |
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
| Entries | reversals allowed | strategy definition |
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
| Financial | Final capital | R$ 5,457.50 | equity at the last bar (positions are flat) |
| Financial | Gross P&L (before execution costs) | R$ -1,472.00 | at raw bar-open prices, before fees and slippage |
| Financial | Total transaction costs (fees) | R$ 1,023.50 |  |
| Financial | Total estimated slippage | R$ 2,047.00 |  |
| Financial | Net P&L (after execution costs) | R$ -4,542.50 | before income tax |
| Financial | Total return | -45.42% | on the initial capital; futures are margined, so this depends on the capital chosen |
| Financial | Annualized return | -18.43% | compounded over 749 sessions, 252 per year |
| Financial | Average daily return | -0.01% | mean over all 749 sessions in the period, including days without trades |
| Trading | Period | 2022-01-03 -> 2024-12-30 |  |
| Trading | Trading days (sessions) | 749 |  |
| Trading | Sessions skipped (incomplete data) | 0 |  |
| Trading | Completed trades | 2,047 | a reversal closes one trade and opens another |
| Trading | Executions (filled orders) | 4,094 | entries + exits; a reversal is one exit and one entry at the same open |
| Trading | Long trades | 1,033 | net R$ -4,103.50 |
| Trading | Short trades | 1,014 | net R$ -439.00 |
| Trading | Net P&L long | R$ -4,103.50 | after costs |
| Trading | Net P&L short | R$ -439.00 | after costs |
| Trading | Winning trades | 840 | net P&L > 0 |
| Trading | Losing trades | 1,207 | net P&L < 0 |
| Trading | Win rate | 41.04% |  |
| Trading | Average winning trade | R$ 119.92 |  |
| Trading | Average losing trade | R$ -87.22 |  |
| Trading | Average net P&L per trade | R$ -2.22 | expectancy per trade, after costs |
| Trading | Payoff ratio | 1.37 | mean win / \|mean loss\| |
| Trading | Largest winning trade | R$ 765.50 |  |
| Trading | Largest losing trade | R$ -579.50 |  |
| Trading | Profit factor | 0.96 | sum of wins / \|sum of losses\| |
| Trading | Average trade duration | 3h 01m | entry fill to exit fill |
| Trading | Exits by reason | signal 1377, session_close 670 |  |
| Risk | Maximum drawdown | R$ 8,198.00 | peak-to-trough on bar-close equity |
| Risk | Maximum drawdown (%) | 77.37% | relative to the running peak |
| Risk | Sharpe ratio | -0.42 | daily P&L over the initial capital (fixed contracts); annualized (sqrt 252), 749 daily returns, risk-free rate 0.00%/yr; short samples are unreliable |
| Risk | Sortino ratio | -0.57 | daily P&L over the initial capital (fixed contracts); annualized (sqrt 252), target 0%, 749 daily returns |
| Risk | Calmar ratio | -0.24 | annualized return / max drawdown (%) |
| Risk | Profitable months | 36.11% | share of the 36 months with data, months without trades included |
| Risk | Profitable trading days | 50.20% | share of the 749 days with at least one trade |
| Risk | Time in market | 89.91% | share of bars ending with an open position |

## Results after tax

Day-trade income tax applied month by month to the results above. Cash timing is simplified: IRRF is deducted at the end of each profitable session and the DARF at the end of the month (it is actually due on the last business day of the next month).

| Section | Metric | Value | Note |
| --- | --- | ---: | --- |
| After tax | Income tax due | R$ 0.00 | 20% of monthly taxable day-trade profit |
| After tax | IRRF withheld | R$ 634.72 | 1% of each profitable session's net result |
| After tax | DARF paid | R$ 0.00 | tax due minus IRRF credit |
| After tax | Total tax paid | R$ 634.72 | IRRF + DARF (cash out) |
| After tax | Final capital after tax | R$ 4,822.78 | cash basis |
| After tax | Net P&L after tax | R$ -5,177.22 |  |
| After tax | Total return after tax | -51.77% |  |
| After tax | Maximum drawdown after tax | R$ 8,651.31 | peak-to-trough on after-tax equity |
| After tax | Maximum drawdown after tax (%) | 82.22% | relative to the running peak |
| After tax | Loss carryforward left | R$ 4,542.50 | offsets future day-trade gains |
| After tax | IRRF credit left | R$ 634.73 | offsets future day-trade tax |
| After tax | DARF deferred (owed) | R$ 0.00 | below the R$ 10 minimum, payable with a later DARF |

### Monthly tax computation

| Month | Net result | Loss carried in | Taxable | Tax due (20%) | IRRF withheld | IRRF credit used | DARF paid | DARF deferred | Loss carried out | IRRF credit left |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2022-01 | R$ -635.00 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 16.88 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 635.00 | R$ 16.88 |
| 2022-02 | R$ -1,024.50 | R$ 635.00 | R$ 0.00 | R$ 0.00 | R$ 9.15 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 1,659.50 | R$ 26.02 |
| 2022-03 | R$ 1,025.00 | R$ 1,659.50 | R$ 0.00 | R$ 0.00 | R$ 22.67 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 634.50 | R$ 48.70 |
| 2022-04 | R$ 399.50 | R$ 634.50 | R$ 0.00 | R$ 0.00 | R$ 19.30 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 235.00 | R$ 68.00 |
| 2022-05 | R$ 36.50 | R$ 235.00 | R$ 0.00 | R$ 0.00 | R$ 24.00 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 198.50 | R$ 92.00 |
| 2022-06 | R$ -1,069.50 | R$ 198.50 | R$ 0.00 | R$ 0.00 | R$ 10.59 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 1,268.00 | R$ 102.59 |
| 2022-07 | R$ -691.50 | R$ 1,268.00 | R$ 0.00 | R$ 0.00 | R$ 13.91 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 1,959.50 | R$ 116.49 |
| 2022-08 | R$ -130.50 | R$ 1,959.50 | R$ 0.00 | R$ 0.00 | R$ 24.57 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 2,090.00 | R$ 141.06 |
| 2022-09 | R$ -208.50 | R$ 2,090.00 | R$ 0.00 | R$ 0.00 | R$ 28.30 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 2,298.50 | R$ 169.36 |
| 2022-10 | R$ 950.00 | R$ 2,298.50 | R$ 0.00 | R$ 0.00 | R$ 27.35 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 1,348.50 | R$ 196.71 |
| 2022-11 | R$ -1,345.50 | R$ 1,348.50 | R$ 0.00 | R$ 0.00 | R$ 22.77 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 2,694.00 | R$ 219.48 |
| 2022-12 | R$ -1,066.00 | R$ 2,694.00 | R$ 0.00 | R$ 0.00 | R$ 24.31 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 3,760.00 | R$ 243.79 |
| 2023-01 | R$ -23.00 | R$ 3,760.00 | R$ 0.00 | R$ 0.00 | R$ 25.13 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 3,783.00 | R$ 268.92 |
| 2023-02 | R$ -911.50 | R$ 3,783.00 | R$ 0.00 | R$ 0.00 | R$ 15.54 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 4,694.50 | R$ 284.46 |
| 2023-03 | R$ 585.50 | R$ 4,694.50 | R$ 0.00 | R$ 0.00 | R$ 21.50 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 4,109.00 | R$ 305.96 |
| 2023-04 | R$ -765.00 | R$ 4,109.00 | R$ 0.00 | R$ 0.00 | R$ 15.75 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 4,874.00 | R$ 321.71 |
| 2023-05 | R$ -283.00 | R$ 4,874.00 | R$ 0.00 | R$ 0.00 | R$ 14.78 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 5,157.00 | R$ 336.48 |
| 2023-06 | R$ 306.50 | R$ 5,157.00 | R$ 0.00 | R$ 0.00 | R$ 20.93 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 4,850.50 | R$ 357.41 |
| 2023-07 | R$ 1,803.50 | R$ 4,850.50 | R$ 0.00 | R$ 0.00 | R$ 28.68 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 3,047.00 | R$ 386.09 |
| 2023-08 | R$ 561.00 | R$ 3,047.00 | R$ 0.00 | R$ 0.00 | R$ 15.95 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 2,486.00 | R$ 402.04 |
| 2023-09 | R$ 653.50 | R$ 2,486.00 | R$ 0.00 | R$ 0.00 | R$ 14.45 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 1,832.50 | R$ 416.49 |
| 2023-10 | R$ -1,099.50 | R$ 1,832.50 | R$ 0.00 | R$ 0.00 | R$ 7.85 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 2,932.00 | R$ 424.34 |
| 2023-11 | R$ 24.00 | R$ 2,932.00 | R$ 0.00 | R$ 0.00 | R$ 18.15 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 2,908.00 | R$ 442.49 |
| 2023-12 | R$ -1,172.00 | R$ 2,908.00 | R$ 0.00 | R$ 0.00 | R$ 7.62 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 4,080.00 | R$ 450.11 |
| 2024-01 | R$ -317.00 | R$ 4,080.00 | R$ 0.00 | R$ 0.00 | R$ 12.97 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 4,397.00 | R$ 463.08 |
| 2024-02 | R$ -188.50 | R$ 4,397.00 | R$ 0.00 | R$ 0.00 | R$ 15.01 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 4,585.50 | R$ 478.09 |
| 2024-03 | R$ -82.00 | R$ 4,585.50 | R$ 0.00 | R$ 0.00 | R$ 11.42 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 4,667.50 | R$ 489.51 |
| 2024-04 | R$ -177.50 | R$ 4,667.50 | R$ 0.00 | R$ 0.00 | R$ 19.79 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 4,845.00 | R$ 509.29 |
| 2024-05 | R$ -874.00 | R$ 4,845.00 | R$ 0.00 | R$ 0.00 | R$ 8.63 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 5,719.00 | R$ 517.92 |
| 2024-06 | R$ -912.50 | R$ 5,719.00 | R$ 0.00 | R$ 0.00 | R$ 6.45 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 6,631.50 | R$ 524.37 |
| 2024-07 | R$ -40.50 | R$ 6,631.50 | R$ 0.00 | R$ 0.00 | R$ 14.89 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 6,672.00 | R$ 539.26 |
| 2024-08 | R$ 1,776.00 | R$ 6,672.00 | R$ 0.00 | R$ 0.00 | R$ 27.02 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 4,896.00 | R$ 566.28 |
| 2024-09 | R$ -788.50 | R$ 4,896.00 | R$ 0.00 | R$ 0.00 | R$ 11.26 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 5,684.50 | R$ 577.53 |
| 2024-10 | R$ -250.50 | R$ 5,684.50 | R$ 0.00 | R$ 0.00 | R$ 13.55 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 5,935.00 | R$ 591.09 |
| 2024-11 | R$ 218.00 | R$ 5,935.00 | R$ 0.00 | R$ 0.00 | R$ 21.90 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 5,717.00 | R$ 612.99 |
| 2024-12 | R$ 1,174.50 | R$ 5,717.00 | R$ 0.00 | R$ 0.00 | R$ 21.74 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 4,542.50 | R$ 634.73 |

## Monthly evolution

| Month | Trades | Win rate | Gross P&L | Fees | Slippage | Net before tax | Tax paid | Net after tax | Equity (before tax) | Equity (after tax) | Cum. return after tax |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2022-01 | 62 | 41.94% | R$ -542.00 | R$ 31.00 | R$ 62.00 | R$ -635.00 | R$ 16.88 | R$ -651.88 | R$ 9,365.00 | R$ 9,348.12 | -6.52% |
| 2022-02 | 59 | 37.29% | R$ -936.00 | R$ 29.50 | R$ 59.00 | R$ -1,024.50 | R$ 9.15 | R$ -1,033.65 | R$ 8,340.50 | R$ 8,314.48 | -16.86% |
| 2022-03 | 56 | 42.86% | R$ 1,109.00 | R$ 28.00 | R$ 56.00 | R$ 1,025.00 | R$ 22.67 | R$ 1,002.33 | R$ 9,365.50 | R$ 9,316.81 | -6.83% |
| 2022-04 | 49 | 46.94% | R$ 473.00 | R$ 24.50 | R$ 49.00 | R$ 399.50 | R$ 19.30 | R$ 380.20 | R$ 9,765.00 | R$ 9,697.00 | -3.03% |
| 2022-05 | 63 | 41.27% | R$ 131.00 | R$ 31.50 | R$ 63.00 | R$ 36.50 | R$ 24.00 | R$ 12.50 | R$ 9,801.50 | R$ 9,709.50 | -2.90% |
| 2022-06 | 59 | 37.29% | R$ -981.00 | R$ 29.50 | R$ 59.00 | R$ -1,069.50 | R$ 10.59 | R$ -1,080.09 | R$ 8,732.00 | R$ 8,629.42 | -13.71% |
| 2022-07 | 55 | 40.00% | R$ -609.00 | R$ 27.50 | R$ 55.00 | R$ -691.50 | R$ 13.91 | R$ -705.40 | R$ 8,040.50 | R$ 7,924.01 | -20.76% |
| 2022-08 | 63 | 38.10% | R$ -36.00 | R$ 31.50 | R$ 63.00 | R$ -130.50 | R$ 24.57 | R$ -155.07 | R$ 7,910.00 | R$ 7,768.94 | -22.31% |
| 2022-09 | 59 | 37.29% | R$ -120.00 | R$ 29.50 | R$ 59.00 | R$ -208.50 | R$ 28.30 | R$ -236.80 | R$ 7,701.50 | R$ 7,532.14 | -24.68% |
| 2022-10 | 48 | 45.83% | R$ 1,022.00 | R$ 24.00 | R$ 48.00 | R$ 950.00 | R$ 27.35 | R$ 922.65 | R$ 8,651.50 | R$ 8,454.79 | -15.45% |
| 2022-11 | 59 | 35.59% | R$ -1,257.00 | R$ 29.50 | R$ 59.00 | R$ -1,345.50 | R$ 22.77 | R$ -1,368.27 | R$ 7,306.00 | R$ 7,086.52 | -29.13% |
| 2022-12 | 58 | 34.48% | R$ -979.00 | R$ 29.00 | R$ 58.00 | R$ -1,066.00 | R$ 24.31 | R$ -1,090.31 | R$ 6,240.00 | R$ 5,996.21 | -40.04% |
| 2023-01 | 64 | 43.75% | R$ 73.00 | R$ 32.00 | R$ 64.00 | R$ -23.00 | R$ 25.13 | R$ -48.13 | R$ 6,217.00 | R$ 5,948.08 | -40.52% |
| 2023-02 | 53 | 47.17% | R$ -832.00 | R$ 26.50 | R$ 53.00 | R$ -911.50 | R$ 15.54 | R$ -927.03 | R$ 5,305.50 | R$ 5,021.05 | -49.79% |
| 2023-03 | 59 | 49.15% | R$ 674.00 | R$ 29.50 | R$ 59.00 | R$ 585.50 | R$ 21.50 | R$ 564.00 | R$ 5,891.00 | R$ 5,585.05 | -44.15% |
| 2023-04 | 50 | 34.00% | R$ -690.00 | R$ 25.00 | R$ 50.00 | R$ -765.00 | R$ 15.75 | R$ -780.75 | R$ 5,126.00 | R$ 4,804.30 | -51.96% |
| 2023-05 | 58 | 34.48% | R$ -196.00 | R$ 29.00 | R$ 58.00 | R$ -283.00 | R$ 14.78 | R$ -297.77 | R$ 4,843.00 | R$ 4,506.52 | -54.93% |
| 2023-06 | 49 | 46.94% | R$ 380.00 | R$ 24.50 | R$ 49.00 | R$ 306.50 | R$ 20.93 | R$ 285.57 | R$ 5,149.50 | R$ 4,792.10 | -52.08% |
| 2023-07 | 53 | 49.06% | R$ 1,883.00 | R$ 26.50 | R$ 53.00 | R$ 1,803.50 | R$ 28.68 | R$ 1,774.82 | R$ 6,953.00 | R$ 6,566.91 | -34.33% |
| 2023-08 | 62 | 50.00% | R$ 654.00 | R$ 31.00 | R$ 62.00 | R$ 561.00 | R$ 15.95 | R$ 545.05 | R$ 7,514.00 | R$ 7,111.97 | -28.88% |
| 2023-09 | 53 | 50.94% | R$ 733.00 | R$ 26.50 | R$ 53.00 | R$ 653.50 | R$ 14.45 | R$ 639.05 | R$ 8,167.50 | R$ 7,751.02 | -22.49% |
| 2023-10 | 61 | 39.34% | R$ -1,008.00 | R$ 30.50 | R$ 61.00 | R$ -1,099.50 | R$ 7.85 | R$ -1,107.35 | R$ 7,068.00 | R$ 6,643.66 | -33.56% |
| 2023-11 | 56 | 37.50% | R$ 108.00 | R$ 28.00 | R$ 56.00 | R$ 24.00 | R$ 18.15 | R$ 5.85 | R$ 7,092.00 | R$ 6,649.52 | -33.50% |
| 2023-12 | 66 | 37.88% | R$ -1,073.00 | R$ 33.00 | R$ 66.00 | R$ -1,172.00 | R$ 7.62 | R$ -1,179.62 | R$ 5,920.00 | R$ 5,469.90 | -45.30% |
| 2024-01 | 62 | 45.16% | R$ -224.00 | R$ 31.00 | R$ 62.00 | R$ -317.00 | R$ 12.97 | R$ -329.98 | R$ 5,603.00 | R$ 5,139.92 | -48.60% |
| 2024-02 | 53 | 39.62% | R$ -109.00 | R$ 26.50 | R$ 53.00 | R$ -188.50 | R$ 15.01 | R$ -203.51 | R$ 5,414.50 | R$ 4,936.41 | -50.64% |
| 2024-03 | 52 | 42.31% | R$ -4.00 | R$ 26.00 | R$ 52.00 | R$ -82.00 | R$ 11.42 | R$ -93.42 | R$ 5,332.50 | R$ 4,843.00 | -51.57% |
| 2024-04 | 69 | 42.03% | R$ -74.00 | R$ 34.50 | R$ 69.00 | R$ -177.50 | R$ 19.79 | R$ -197.28 | R$ 5,155.00 | R$ 4,645.71 | -53.54% |
| 2024-05 | 64 | 31.25% | R$ -778.00 | R$ 32.00 | R$ 64.00 | R$ -874.00 | R$ 8.63 | R$ -882.63 | R$ 4,281.00 | R$ 3,763.08 | -62.37% |
| 2024-06 | 59 | 37.29% | R$ -824.00 | R$ 29.50 | R$ 59.00 | R$ -912.50 | R$ 6.45 | R$ -918.95 | R$ 3,368.50 | R$ 2,844.14 | -71.56% |
| 2024-07 | 55 | 36.36% | R$ 42.00 | R$ 27.50 | R$ 55.00 | R$ -40.50 | R$ 14.89 | R$ -55.39 | R$ 3,328.00 | R$ 2,788.74 | -72.11% |
| 2024-08 | 52 | 51.92% | R$ 1,854.00 | R$ 26.00 | R$ 52.00 | R$ 1,776.00 | R$ 27.02 | R$ 1,748.98 | R$ 5,104.00 | R$ 4,537.73 | -54.62% |
| 2024-09 | 63 | 38.10% | R$ -694.00 | R$ 31.50 | R$ 63.00 | R$ -788.50 | R$ 11.26 | R$ -799.75 | R$ 4,315.50 | R$ 3,737.97 | -62.62% |
| 2024-10 | 53 | 41.51% | R$ -171.00 | R$ 26.50 | R$ 53.00 | R$ -250.50 | R$ 13.55 | R$ -264.06 | R$ 4,065.00 | R$ 3,473.91 | -65.26% |
| 2024-11 | 54 | 37.04% | R$ 299.00 | R$ 27.00 | R$ 54.00 | R$ 218.00 | R$ 21.90 | R$ 196.10 | R$ 4,283.00 | R$ 3,670.02 | -63.30% |
| 2024-12 | 37 | 40.54% | R$ 1,230.00 | R$ 18.50 | R$ 37.00 | R$ 1,174.50 | R$ 21.74 | R$ 1,152.76 | R$ 5,457.50 | R$ 4,822.78 | -51.77% |

## Charts

### Equity before and after tax

![Equity before and after tax](figures/donchian_w_20_buf_0_rr/equity.png)

### Drawdown

![Drawdown](figures/donchian_w_20_buf_0_rr/drawdown.png)

### Net P&L per session

![Net P&L per session](figures/donchian_w_20_buf_0_rr/daily_pnl.png)

### Net P&L per month

![Net P&L per month](figures/donchian_w_20_buf_0_rr/monthly_pnl.png)

### Cumulative costs

![Cumulative costs](figures/donchian_w_20_buf_0_rr/costs.png)

### Distribution of trade results

![Distribution of trade results](figures/donchian_w_20_buf_0_rr/trade_pnl.png)

### Session of the largest losing trade

![Session of the largest losing trade](figures/donchian_w_20_buf_0_rr/worst_session.png)

## Notes

- Simulated on OHLC bars: fills at the next bar's open, no order book or partial fills.
- Taxes are an estimate for an individual with no other day-trade results that month; not tax advice.
- Price data is not included in this report (provider terms); rerun with `run_experiment` to reproduce it locally.
