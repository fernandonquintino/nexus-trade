# moving_average_sw_9_lw_21_rr: WIN$N 5m

|  |  |
| --- | --- |
| Instrument | WIN$N (WIN (mini Ibovespa future)) |
| Data source | MetaTrader 5 terminal (Clear) |
| Timeframe | 5m |
| Period | 2022-01-01 to 2024-12-31 |
| Sessions in the period | 749 (2022-01-03 to 2024-12-30) |
| Strategy | `moving_average_crossover` (report `moving_average_sw_9_lw_21_rr`) |
| Net P&L before tax | R$ -8,134.00 |
| Net P&L after tax | R$ -8,704.70 |
| Generated | 2026-12-17 21:38 by `nexus_trade.write_report`, code 40ce6c9 |

## Strategy

    Simple moving-average crossover on bar closes (trend following). A short SMA
    (`short_window` bars) and a long SMA (`long_window` bars) are computed on the close.
    When the short SMA crosses above the long SMA the signal is +1 (go long); when it
    crosses below, -1 (go short on instruments that allow it, such as WIN, reversing an
    open long; exit the long on cash equities). Exit: the opposite cross, or the session
    close.

A cross needs both averages defined at the previous and the current bar, in the same
segment. Equality rule (default): the sign of short minus long is tracked and a tie keeps
the last nonzero sign, so only a real change of direction signals (+,0,+ gives nothing).
`legacy_equality` restores the rule used until December 2026, where a tie counted as
"below" (+,0,+ gave a cross down and a cross up).

By default the averages run over consecutive bars across sessions, so bars before the
backtest start warm them up. With `reset_each_session` they restart every session (the first
`long_window` bars of each day give no signal, so overnight gaps cannot create crosses); with
`reset_on_roll` they restart only when a continuous futures series changes contract (needs
roll metadata). Windows count observed bars, not clock time: 9/21 on 5-minute bars is
nominally 45/105 minutes, longer across a session boundary or missing bars.

| Parameter | Value |
| --- | --- |
| `short_window` | `9` |
| `long_window` | `21` |
| `reset_each_session` | `False` |
| `reset_on_roll` | `True` |
| `legacy_equality` | `False` |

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
| Financial | Final capital | R$ 1,866.00 | equity at the last bar (positions are flat) |
| Financial | Gross P&L (before execution costs) | R$ -2,074.00 | at raw bar-open prices, before fees and slippage |
| Financial | Total transaction costs (fees) | R$ 2,020.00 |  |
| Financial | Total estimated slippage | R$ 4,040.00 |  |
| Financial | Net P&L (after execution costs) | R$ -8,134.00 | before income tax |
| Financial | Total return | -81.34% | on the initial capital; futures are margined, so this depends on the capital chosen |
| Financial | Annualized return | -43.15% | compounded over 749 sessions, 252 per year |
| Financial | Average daily return | -0.15% | mean over all 749 sessions in the period, including days without trades |
| Trading | Period | 2022-01-03 -> 2024-12-30 |  |
| Trading | Trading days (sessions) | 749 |  |
| Trading | Sessions skipped (incomplete data) | 0 |  |
| Trading | Completed trades | 4,040 | a reversal closes one trade and opens another |
| Trading | Executions (filled orders) | 8,080 | entries + exits; a reversal is one exit and one entry at the same open |
| Trading | Long trades | 2,023 | net R$ -5,564.50 |
| Trading | Short trades | 2,017 | net R$ -2,569.50 |
| Trading | Net P&L long | R$ -5,564.50 | after costs |
| Trading | Net P&L short | R$ -2,569.50 | after costs |
| Trading | Winning trades | 1,538 | net P&L > 0 |
| Trading | Losing trades | 2,502 | net P&L < 0 |
| Trading | Win rate | 38.07% |  |
| Trading | Average winning trade | R$ 76.17 |  |
| Trading | Average losing trade | R$ -50.07 |  |
| Trading | Average net P&L per trade | R$ -2.01 | expectancy per trade, after costs |
| Trading | Payoff ratio | 1.52 | mean win / \|mean loss\| |
| Trading | Largest winning trade | R$ 678.50 |  |
| Trading | Largest losing trade | R$ -385.50 |  |
| Trading | Profit factor | 0.94 | sum of wins / \|sum of losses\| |
| Trading | Average trade duration | 1h 23m | entry fill to exit fill |
| Trading | Exits by reason | signal 3538, session_close 502 |  |
| Risk | Maximum drawdown | R$ 8,545.50 | peak-to-trough on bar-close equity |
| Risk | Maximum drawdown (%) | 83.36% | relative to the running peak |
| Risk | Sharpe ratio | -0.79 | daily P&L over the initial capital (fixed contracts); annualized (sqrt 252), 749 daily returns, risk-free rate 0.00%/yr; short samples are unreliable |
| Risk | Sortino ratio | -1.05 | daily P&L over the initial capital (fixed contracts); annualized (sqrt 252), target 0%, 749 daily returns |
| Risk | Calmar ratio | -0.52 | annualized return / max drawdown (%) |
| Risk | Profitable months | 50.00% | share of the 36 months with data, months without trades included |
| Risk | Profitable trading days | 51.27% | share of the 749 days with at least one trade |
| Risk | Time in market | 81.95% | share of bars ending with an open position |

## Results after tax

Day-trade income tax applied month by month to the results above. Cash timing is simplified: IRRF is deducted at the end of each profitable session and the DARF at the end of the month (it is actually due on the last business day of the next month).

| Section | Metric | Value | Note |
| --- | --- | ---: | --- |
| After tax | Income tax due | R$ 0.00 | 20% of monthly taxable day-trade profit |
| After tax | IRRF withheld | R$ 570.70 | 1% of each profitable session's net result |
| After tax | DARF paid | R$ 0.00 | tax due minus IRRF credit |
| After tax | Total tax paid | R$ 570.70 | IRRF + DARF (cash out) |
| After tax | Final capital after tax | R$ 1,295.30 | cash basis |
| After tax | Net P&L after tax | R$ -8,704.70 |  |
| After tax | Total return after tax | -87.05% |  |
| After tax | Maximum drawdown after tax | R$ 9,083.89 | peak-to-trough on after-tax equity |
| After tax | Maximum drawdown after tax (%) | 88.88% | relative to the running peak |
| After tax | Loss carryforward left | R$ 8,134.00 | offsets future day-trade gains |
| After tax | IRRF credit left | R$ 570.70 | offsets future day-trade tax |
| After tax | DARF deferred (owed) | R$ 0.00 | below the R$ 10 minimum, payable with a later DARF |

### Monthly tax computation

| Month | Net result | Loss carried in | Taxable | Tax due (20%) | IRRF withheld | IRRF credit used | DARF paid | DARF deferred | Loss carried out | IRRF credit left |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2022-01 | R$ -923.00 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 16.18 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 923.00 | R$ 16.18 |
| 2022-02 | R$ 619.50 | R$ 923.00 | R$ 0.00 | R$ 0.00 | R$ 15.96 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 303.50 | R$ 32.13 |
| 2022-03 | R$ -1,083.50 | R$ 303.50 | R$ 0.00 | R$ 0.00 | R$ 14.98 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 1,387.00 | R$ 47.11 |
| 2022-04 | R$ 981.50 | R$ 1,387.00 | R$ 0.00 | R$ 0.00 | R$ 18.79 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 405.50 | R$ 65.90 |
| 2022-05 | R$ -805.50 | R$ 405.50 | R$ 0.00 | R$ 0.00 | R$ 20.43 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 1,211.00 | R$ 86.33 |
| 2022-06 | R$ -1,769.00 | R$ 1,211.00 | R$ 0.00 | R$ 0.00 | R$ 16.43 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 2,980.00 | R$ 102.75 |
| 2022-07 | R$ -1,674.00 | R$ 2,980.00 | R$ 0.00 | R$ 0.00 | R$ 8.17 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 4,654.00 | R$ 110.92 |
| 2022-08 | R$ 1,377.00 | R$ 4,654.00 | R$ 0.00 | R$ 0.00 | R$ 31.00 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 3,277.00 | R$ 141.92 |
| 2022-09 | R$ -839.50 | R$ 3,277.00 | R$ 0.00 | R$ 0.00 | R$ 21.46 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 4,116.50 | R$ 163.38 |
| 2022-10 | R$ 415.00 | R$ 4,116.50 | R$ 0.00 | R$ 0.00 | R$ 26.70 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 3,701.50 | R$ 190.07 |
| 2022-11 | R$ -308.00 | R$ 3,701.50 | R$ 0.00 | R$ 0.00 | R$ 30.46 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 4,009.50 | R$ 220.54 |
| 2022-12 | R$ -1,057.50 | R$ 4,009.50 | R$ 0.00 | R$ 0.00 | R$ 10.63 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 5,067.00 | R$ 231.17 |
| 2023-01 | R$ 685.00 | R$ 5,067.00 | R$ 0.00 | R$ 0.00 | R$ 21.21 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 4,382.00 | R$ 252.38 |
| 2023-02 | R$ 432.00 | R$ 4,382.00 | R$ 0.00 | R$ 0.00 | R$ 21.05 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 3,950.00 | R$ 273.43 |
| 2023-03 | R$ 365.50 | R$ 3,950.00 | R$ 0.00 | R$ 0.00 | R$ 20.72 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 3,584.50 | R$ 294.15 |
| 2023-04 | R$ -1,655.50 | R$ 3,584.50 | R$ 0.00 | R$ 0.00 | R$ 12.53 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 5,240.00 | R$ 306.68 |
| 2023-05 | R$ 565.00 | R$ 5,240.00 | R$ 0.00 | R$ 0.00 | R$ 19.87 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 4,675.00 | R$ 326.55 |
| 2023-06 | R$ 428.50 | R$ 4,675.00 | R$ 0.00 | R$ 0.00 | R$ 11.18 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 4,246.50 | R$ 337.73 |
| 2023-07 | R$ 1,386.00 | R$ 4,246.50 | R$ 0.00 | R$ 0.00 | R$ 21.74 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 2,860.50 | R$ 359.47 |
| 2023-08 | R$ 841.50 | R$ 2,860.50 | R$ 0.00 | R$ 0.00 | R$ 18.75 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 2,019.00 | R$ 378.21 |
| 2023-09 | R$ 229.00 | R$ 2,019.00 | R$ 0.00 | R$ 0.00 | R$ 12.67 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 1,790.00 | R$ 390.88 |
| 2023-10 | R$ 12.00 | R$ 1,790.00 | R$ 0.00 | R$ 0.00 | R$ 18.06 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 1,778.00 | R$ 408.94 |
| 2023-11 | R$ -1,723.00 | R$ 1,778.00 | R$ 0.00 | R$ 0.00 | R$ 3.48 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 3,501.00 | R$ 412.43 |
| 2023-12 | R$ 387.50 | R$ 3,501.00 | R$ 0.00 | R$ 0.00 | R$ 13.97 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 3,113.50 | R$ 426.40 |
| 2024-01 | R$ -2,181.50 | R$ 3,113.50 | R$ 0.00 | R$ 0.00 | R$ 7.32 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 5,295.00 | R$ 433.72 |
| 2024-02 | R$ 1,212.00 | R$ 5,295.00 | R$ 0.00 | R$ 0.00 | R$ 19.75 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 4,083.00 | R$ 453.47 |
| 2024-03 | R$ -1,285.00 | R$ 4,083.00 | R$ 0.00 | R$ 0.00 | R$ 3.97 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 5,368.00 | R$ 457.44 |
| 2024-04 | R$ 1,335.50 | R$ 5,368.00 | R$ 0.00 | R$ 0.00 | R$ 21.05 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 4,032.50 | R$ 478.48 |
| 2024-05 | R$ -542.50 | R$ 4,032.50 | R$ 0.00 | R$ 0.00 | R$ 8.02 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 4,575.00 | R$ 486.50 |
| 2024-06 | R$ -115.50 | R$ 4,575.00 | R$ 0.00 | R$ 0.00 | R$ 12.36 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 4,690.50 | R$ 498.86 |
| 2024-07 | R$ -178.00 | R$ 4,690.50 | R$ 0.00 | R$ 0.00 | R$ 12.16 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 4,868.50 | R$ 511.01 |
| 2024-08 | R$ 596.50 | R$ 4,868.50 | R$ 0.00 | R$ 0.00 | R$ 16.35 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 4,272.00 | R$ 527.36 |
| 2024-09 | R$ 304.00 | R$ 4,272.00 | R$ 0.00 | R$ 0.00 | R$ 16.27 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 3,968.00 | R$ 543.64 |
| 2024-10 | R$ -2,296.50 | R$ 3,968.00 | R$ 0.00 | R$ 0.00 | R$ 5.29 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 6,264.50 | R$ 548.93 |
| 2024-11 | R$ -745.00 | R$ 6,264.50 | R$ 0.00 | R$ 0.00 | R$ 13.07 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 7,009.50 | R$ 562.00 |
| 2024-12 | R$ -1,124.50 | R$ 7,009.50 | R$ 0.00 | R$ 0.00 | R$ 8.70 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 8,134.00 | R$ 570.70 |

## Monthly evolution

| Month | Trades | Win rate | Gross P&L | Fees | Slippage | Net before tax | Tax paid | Net after tax | Equity (before tax) | Equity (after tax) | Cum. return after tax |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2022-01 | 124 | 34.68% | R$ -737.00 | R$ 62.00 | R$ 124.00 | R$ -923.00 | R$ 16.18 | R$ -939.17 | R$ 9,077.00 | R$ 9,060.83 | -9.39% |
| 2022-02 | 105 | 40.95% | R$ 777.00 | R$ 52.50 | R$ 105.00 | R$ 619.50 | R$ 15.96 | R$ 603.54 | R$ 9,696.50 | R$ 9,664.37 | -3.36% |
| 2022-03 | 117 | 29.06% | R$ -908.00 | R$ 58.50 | R$ 117.00 | R$ -1,083.50 | R$ 14.98 | R$ -1,098.48 | R$ 8,613.00 | R$ 8,565.89 | -14.34% |
| 2022-04 | 89 | 39.33% | R$ 1,115.00 | R$ 44.50 | R$ 89.00 | R$ 981.50 | R$ 18.79 | R$ 962.71 | R$ 9,594.50 | R$ 9,528.60 | -4.71% |
| 2022-05 | 125 | 36.80% | R$ -618.00 | R$ 62.50 | R$ 125.00 | R$ -805.50 | R$ 20.43 | R$ -825.92 | R$ 8,789.00 | R$ 8,702.67 | -12.97% |
| 2022-06 | 104 | 35.58% | R$ -1,613.00 | R$ 52.00 | R$ 104.00 | R$ -1,769.00 | R$ 16.43 | R$ -1,785.43 | R$ 7,020.00 | R$ 6,917.24 | -30.83% |
| 2022-07 | 102 | 39.22% | R$ -1,521.00 | R$ 51.00 | R$ 102.00 | R$ -1,674.00 | R$ 8.17 | R$ -1,682.17 | R$ 5,346.00 | R$ 5,235.07 | -47.65% |
| 2022-08 | 108 | 44.44% | R$ 1,539.00 | R$ 54.00 | R$ 108.00 | R$ 1,377.00 | R$ 31.00 | R$ 1,346.01 | R$ 6,723.00 | R$ 6,581.08 | -34.19% |
| 2022-09 | 117 | 35.90% | R$ -664.00 | R$ 58.50 | R$ 117.00 | R$ -839.50 | R$ 21.46 | R$ -860.96 | R$ 5,883.50 | R$ 5,720.12 | -42.80% |
| 2022-10 | 106 | 34.91% | R$ 574.00 | R$ 53.00 | R$ 106.00 | R$ 415.00 | R$ 26.70 | R$ 388.30 | R$ 6,298.50 | R$ 6,108.43 | -38.92% |
| 2022-11 | 104 | 43.27% | R$ -152.00 | R$ 52.00 | R$ 104.00 | R$ -308.00 | R$ 30.46 | R$ -338.46 | R$ 5,990.50 | R$ 5,769.96 | -42.30% |
| 2022-12 | 129 | 31.78% | R$ -864.00 | R$ 64.50 | R$ 129.00 | R$ -1,057.50 | R$ 10.63 | R$ -1,068.13 | R$ 4,933.00 | R$ 4,701.82 | -52.98% |
| 2023-01 | 110 | 42.73% | R$ 850.00 | R$ 55.00 | R$ 110.00 | R$ 685.00 | R$ 21.21 | R$ 663.79 | R$ 5,618.00 | R$ 5,365.61 | -46.34% |
| 2023-02 | 96 | 39.58% | R$ 576.00 | R$ 48.00 | R$ 96.00 | R$ 432.00 | R$ 21.05 | R$ 410.95 | R$ 6,050.00 | R$ 5,776.57 | -42.23% |
| 2023-03 | 109 | 39.45% | R$ 529.00 | R$ 54.50 | R$ 109.00 | R$ 365.50 | R$ 20.72 | R$ 344.78 | R$ 6,415.50 | R$ 6,121.35 | -38.79% |
| 2023-04 | 107 | 33.64% | R$ -1,495.00 | R$ 53.50 | R$ 107.00 | R$ -1,655.50 | R$ 12.53 | R$ -1,668.03 | R$ 4,760.00 | R$ 4,453.32 | -55.47% |
| 2023-05 | 112 | 47.32% | R$ 733.00 | R$ 56.00 | R$ 112.00 | R$ 565.00 | R$ 19.87 | R$ 545.13 | R$ 5,325.00 | R$ 4,998.45 | -50.02% |
| 2023-06 | 101 | 45.54% | R$ 580.00 | R$ 50.50 | R$ 101.00 | R$ 428.50 | R$ 11.18 | R$ 417.32 | R$ 5,753.50 | R$ 5,415.77 | -45.84% |
| 2023-07 | 100 | 40.00% | R$ 1,536.00 | R$ 50.00 | R$ 100.00 | R$ 1,386.00 | R$ 21.74 | R$ 1,364.26 | R$ 7,139.50 | R$ 6,780.03 | -32.20% |
| 2023-08 | 113 | 46.90% | R$ 1,011.00 | R$ 56.50 | R$ 113.00 | R$ 841.50 | R$ 18.75 | R$ 822.75 | R$ 7,981.00 | R$ 7,602.78 | -23.97% |
| 2023-09 | 106 | 41.51% | R$ 388.00 | R$ 53.00 | R$ 106.00 | R$ 229.00 | R$ 12.67 | R$ 216.34 | R$ 8,210.00 | R$ 7,819.12 | -21.81% |
| 2023-10 | 110 | 38.18% | R$ 177.00 | R$ 55.00 | R$ 110.00 | R$ 12.00 | R$ 18.06 | R$ -6.06 | R$ 8,222.00 | R$ 7,813.06 | -21.87% |
| 2023-11 | 110 | 31.82% | R$ -1,558.00 | R$ 55.00 | R$ 110.00 | R$ -1,723.00 | R$ 3.48 | R$ -1,726.48 | R$ 6,499.00 | R$ 6,086.57 | -39.13% |
| 2023-12 | 105 | 45.71% | R$ 545.00 | R$ 52.50 | R$ 105.00 | R$ 387.50 | R$ 13.97 | R$ 373.52 | R$ 6,886.50 | R$ 6,460.10 | -35.40% |
| 2024-01 | 145 | 30.34% | R$ -1,964.00 | R$ 72.50 | R$ 145.00 | R$ -2,181.50 | R$ 7.32 | R$ -2,188.82 | R$ 4,705.00 | R$ 4,271.28 | -57.29% |
| 2024-02 | 94 | 45.74% | R$ 1,353.00 | R$ 47.00 | R$ 94.00 | R$ 1,212.00 | R$ 19.75 | R$ 1,192.25 | R$ 5,917.00 | R$ 5,463.53 | -45.36% |
| 2024-03 | 116 | 30.17% | R$ -1,111.00 | R$ 58.00 | R$ 116.00 | R$ -1,285.00 | R$ 3.97 | R$ -1,288.97 | R$ 4,632.00 | R$ 4,174.56 | -58.25% |
| 2024-04 | 121 | 43.80% | R$ 1,517.00 | R$ 60.50 | R$ 121.00 | R$ 1,335.50 | R$ 21.05 | R$ 1,314.45 | R$ 5,967.50 | R$ 5,489.02 | -45.11% |
| 2024-05 | 123 | 38.21% | R$ -358.00 | R$ 61.50 | R$ 123.00 | R$ -542.50 | R$ 8.02 | R$ -550.52 | R$ 5,425.00 | R$ 4,938.50 | -50.62% |
| 2024-06 | 119 | 35.29% | R$ 63.00 | R$ 59.50 | R$ 119.00 | R$ -115.50 | R$ 12.36 | R$ -127.86 | R$ 5,309.50 | R$ 4,810.64 | -51.89% |
| 2024-07 | 132 | 42.42% | R$ 20.00 | R$ 66.00 | R$ 132.00 | R$ -178.00 | R$ 12.16 | R$ -190.16 | R$ 5,131.50 | R$ 4,620.49 | -53.80% |
| 2024-08 | 109 | 38.53% | R$ 760.00 | R$ 54.50 | R$ 109.00 | R$ 596.50 | R$ 16.35 | R$ 580.15 | R$ 5,728.00 | R$ 5,200.64 | -47.99% |
| 2024-09 | 112 | 37.50% | R$ 472.00 | R$ 56.00 | R$ 112.00 | R$ 304.00 | R$ 16.27 | R$ 287.73 | R$ 6,032.00 | R$ 5,488.36 | -45.12% |
| 2024-10 | 155 | 34.19% | R$ -2,064.00 | R$ 77.50 | R$ 155.00 | R$ -2,296.50 | R$ 5.29 | R$ -2,301.80 | R$ 3,735.50 | R$ 3,186.57 | -68.13% |
| 2024-11 | 100 | 34.00% | R$ -595.00 | R$ 50.00 | R$ 100.00 | R$ -745.00 | R$ 13.07 | R$ -758.07 | R$ 2,990.50 | R$ 2,428.50 | -75.72% |
| 2024-12 | 105 | 29.52% | R$ -967.00 | R$ 52.50 | R$ 105.00 | R$ -1,124.50 | R$ 8.70 | R$ -1,133.20 | R$ 1,866.00 | R$ 1,295.30 | -87.05% |

## Charts

### Equity before and after tax

![Equity before and after tax](figures/moving_average_sw_9_lw_21_rr/equity.png)

### Drawdown

![Drawdown](figures/moving_average_sw_9_lw_21_rr/drawdown.png)

### Net P&L per session

![Net P&L per session](figures/moving_average_sw_9_lw_21_rr/daily_pnl.png)

### Net P&L per month

![Net P&L per month](figures/moving_average_sw_9_lw_21_rr/monthly_pnl.png)

### Cumulative costs

![Cumulative costs](figures/moving_average_sw_9_lw_21_rr/costs.png)

### Distribution of trade results

![Distribution of trade results](figures/moving_average_sw_9_lw_21_rr/trade_pnl.png)

### Session of the largest losing trade

![Session of the largest losing trade](figures/moving_average_sw_9_lw_21_rr/worst_session.png)

## Notes

- Simulated on OHLC bars: fills at the next bar's open, no order book or partial fills.
- Taxes are an estimate for an individual with no other day-trade results that month; not tax advice.
- Price data is not included in this report (provider terms); rerun with `run_experiment` to reproduce it locally.
