# ema_sw_9_lw_21_rr: WIN$N 5m

|  |  |
| --- | --- |
| Instrument | WIN$N (WIN (mini Ibovespa future)) |
| Data source | MetaTrader 5 terminal (Clear) |
| Timeframe | 5m |
| Period | 2022-01-01 to 2024-12-31 |
| Sessions in the period | 749 (2022-01-03 to 2024-12-30) |
| Strategy | `ema_crossover` (report `ema_sw_9_lw_21_rr`) |
| Net P&L before tax | R$ -9,866.50 |
| Net P&L after tax | R$ -10,383.70 |
| Generated | 2026-12-17 21:39 by `nexus_trade.write_report`, code 40ce6c9 |

## Strategy

    Exponential moving-average crossover on bar closes (trend following): like the SMA
    crossover, but recent closes weigh more, so it reacts faster. EMAs use
    `ewm(span, adjust=False)` and are reported from the `span`-th bar of their segment.
    Short EMA crossing above the long EMA: +1 (go long, reversing a short); crossing below:
    -1 (go short on WIN; exit the long on cash equities). Exit: the opposite cross, or the
    session close. An EMA never forgets old prices completely (weights decay), so results
    depend slightly on how much history precedes the backtest start.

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
| Financial | Final capital | R$ 133.50 | equity at the last bar (positions are flat) |
| Financial | Gross P&L (before execution costs) | R$ -4,957.00 | at raw bar-open prices, before fees and slippage |
| Financial | Total transaction costs (fees) | R$ 1,636.50 |  |
| Financial | Total estimated slippage | R$ 3,273.00 |  |
| Financial | Net P&L (after execution costs) | R$ -9,866.50 | before income tax |
| Financial | Total return | -98.67% | on the initial capital; futures are margined, so this depends on the capital chosen |
| Financial | Annualized return | -76.59% | compounded over 749 sessions, 252 per year |
| Financial | Average daily return | -0.25% | mean over all 749 sessions in the period, including days without trades |
| Trading | Period | 2022-01-03 -> 2024-12-30 |  |
| Trading | Trading days (sessions) | 749 |  |
| Trading | Sessions skipped (incomplete data) | 0 |  |
| Trading | Completed trades | 3,273 | a reversal closes one trade and opens another |
| Trading | Executions (filled orders) | 6,546 | entries + exits; a reversal is one exit and one entry at the same open |
| Trading | Long trades | 1,622 | net R$ -4,832.00 |
| Trading | Short trades | 1,651 | net R$ -5,034.50 |
| Trading | Net P&L long | R$ -4,832.00 | after costs |
| Trading | Net P&L short | R$ -5,034.50 | after costs |
| Trading | Winning trades | 1,026 | net P&L > 0 |
| Trading | Losing trades | 2,247 | net P&L < 0 |
| Trading | Win rate | 31.35% |  |
| Trading | Average winning trade | R$ 97.80 |  |
| Trading | Average losing trade | R$ -49.05 |  |
| Trading | Average net P&L per trade | R$ -3.01 | expectancy per trade, after costs |
| Trading | Payoff ratio | 1.99 | mean win / \|mean loss\| |
| Trading | Largest winning trade | R$ 758.50 |  |
| Trading | Largest losing trade | R$ -500.50 |  |
| Trading | Profit factor | 0.91 | sum of wins / \|sum of losses\| |
| Trading | Average trade duration | 1h 34m | entry fill to exit fill |
| Trading | Exits by reason | signal 2747, session_close 526 |  |
| Risk | Maximum drawdown | R$ 10,950.75 | peak-to-trough on bar-close equity |
| Risk | Maximum drawdown (%) | 98.80% | relative to the running peak |
| Risk | Sharpe ratio | -1.03 | daily P&L over the initial capital (fixed contracts); annualized (sqrt 252), 749 daily returns, risk-free rate 0.00%/yr; short samples are unreliable |
| Risk | Sortino ratio | -1.35 | daily P&L over the initial capital (fixed contracts); annualized (sqrt 252), target 0%, 749 daily returns |
| Risk | Calmar ratio | -0.78 | annualized return / max drawdown (%) |
| Risk | Profitable months | 33.33% | share of the 36 months with data, months without trades included |
| Risk | Profitable trading days | 49.65% | share of the 707 days with at least one trade |
| Risk | Time in market | 74.92% | share of bars ending with an open position |

## Results after tax

Day-trade income tax applied month by month to the results above. Cash timing is simplified: IRRF is deducted at the end of each profitable session and the DARF at the end of the month (it is actually due on the last business day of the next month).

| Section | Metric | Value | Note |
| --- | --- | ---: | --- |
| After tax | Income tax due | R$ 85.70 | 20% of monthly taxable day-trade profit |
| After tax | IRRF withheld | R$ 517.21 | 1% of each profitable session's net result |
| After tax | DARF paid | R$ 0.00 | tax due minus IRRF credit |
| After tax | Total tax paid | R$ 517.21 | IRRF + DARF (cash out) |
| After tax | Final capital after tax | R$ -383.70 | cash basis |
| After tax | Net P&L after tax | R$ -10,383.70 |  |
| After tax | Total return after tax | -103.84% |  |
| After tax | Maximum drawdown after tax | R$ 11,379.39 | peak-to-trough on after-tax equity |
| After tax | Maximum drawdown after tax (%) | 103.49% | relative to the running peak |
| After tax | Loss carryforward left | R$ 10,295.00 | offsets future day-trade gains |
| After tax | IRRF credit left | R$ 440.53 | offsets future day-trade tax |
| After tax | DARF deferred (owed) | R$ 9.03 | below the R$ 10 minimum, payable with a later DARF |

### Monthly tax computation

| Month | Net result | Loss carried in | Taxable | Tax due (20%) | IRRF withheld | IRRF credit used | DARF paid | DARF deferred | Loss carried out | IRRF credit left |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2022-01 | R$ -258.00 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 17.53 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 258.00 | R$ 17.53 |
| 2022-02 | R$ -211.00 | R$ 258.00 | R$ 0.00 | R$ 0.00 | R$ 16.21 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 469.00 | R$ 33.74 |
| 2022-03 | R$ -27.50 | R$ 469.00 | R$ 0.00 | R$ 0.00 | R$ 20.64 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 496.50 | R$ 54.38 |
| 2022-04 | R$ 925.00 | R$ 496.50 | R$ 428.50 | R$ 85.70 | R$ 22.30 | R$ 76.67 | R$ 0.00 | R$ 9.03 | R$ 0.00 | R$ 0.00 |
| 2022-05 | R$ -725.50 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 18.52 | R$ 0.00 | R$ 0.00 | R$ 9.03 | R$ 725.50 | R$ 18.52 |
| 2022-06 | R$ -1,727.50 | R$ 725.50 | R$ 0.00 | R$ 0.00 | R$ 9.00 | R$ 0.00 | R$ 0.00 | R$ 9.03 | R$ 2,453.00 | R$ 27.52 |
| 2022-07 | R$ -755.50 | R$ 2,453.00 | R$ 0.00 | R$ 0.00 | R$ 8.04 | R$ 0.00 | R$ 0.00 | R$ 9.03 | R$ 3,208.50 | R$ 35.56 |
| 2022-08 | R$ -584.50 | R$ 3,208.50 | R$ 0.00 | R$ 0.00 | R$ 16.15 | R$ 0.00 | R$ 0.00 | R$ 9.03 | R$ 3,793.00 | R$ 51.71 |
| 2022-09 | R$ -1,017.00 | R$ 3,793.00 | R$ 0.00 | R$ 0.00 | R$ 27.71 | R$ 0.00 | R$ 0.00 | R$ 9.03 | R$ 4,810.00 | R$ 79.42 |
| 2022-10 | R$ -215.50 | R$ 4,810.00 | R$ 0.00 | R$ 0.00 | R$ 24.89 | R$ 0.00 | R$ 0.00 | R$ 9.03 | R$ 5,025.50 | R$ 104.31 |
| 2022-11 | R$ 332.50 | R$ 5,025.50 | R$ 0.00 | R$ 0.00 | R$ 19.48 | R$ 0.00 | R$ 0.00 | R$ 9.03 | R$ 4,693.00 | R$ 123.80 |
| 2022-12 | R$ -583.50 | R$ 4,693.00 | R$ 0.00 | R$ 0.00 | R$ 16.63 | R$ 0.00 | R$ 0.00 | R$ 9.03 | R$ 5,276.50 | R$ 140.43 |
| 2023-01 | R$ -150.00 | R$ 5,276.50 | R$ 0.00 | R$ 0.00 | R$ 16.68 | R$ 0.00 | R$ 0.00 | R$ 9.03 | R$ 5,426.50 | R$ 157.11 |
| 2023-02 | R$ 832.00 | R$ 5,426.50 | R$ 0.00 | R$ 0.00 | R$ 20.35 | R$ 0.00 | R$ 0.00 | R$ 9.03 | R$ 4,594.50 | R$ 177.46 |
| 2023-03 | R$ -364.00 | R$ 4,594.50 | R$ 0.00 | R$ 0.00 | R$ 15.30 | R$ 0.00 | R$ 0.00 | R$ 9.03 | R$ 4,958.50 | R$ 192.76 |
| 2023-04 | R$ -1,691.50 | R$ 4,958.50 | R$ 0.00 | R$ 0.00 | R$ 4.33 | R$ 0.00 | R$ 0.00 | R$ 9.03 | R$ 6,650.00 | R$ 197.08 |
| 2023-05 | R$ -1,265.00 | R$ 6,650.00 | R$ 0.00 | R$ 0.00 | R$ 11.37 | R$ 0.00 | R$ 0.00 | R$ 9.03 | R$ 7,915.00 | R$ 208.45 |
| 2023-06 | R$ 274.50 | R$ 7,915.00 | R$ 0.00 | R$ 0.00 | R$ 16.06 | R$ 0.00 | R$ 0.00 | R$ 9.03 | R$ 7,640.50 | R$ 224.51 |
| 2023-07 | R$ 1,012.50 | R$ 7,640.50 | R$ 0.00 | R$ 0.00 | R$ 24.53 | R$ 0.00 | R$ 0.00 | R$ 9.03 | R$ 6,628.00 | R$ 249.04 |
| 2023-08 | R$ 515.00 | R$ 6,628.00 | R$ 0.00 | R$ 0.00 | R$ 16.23 | R$ 0.00 | R$ 0.00 | R$ 9.03 | R$ 6,113.00 | R$ 265.27 |
| 2023-09 | R$ 284.50 | R$ 6,113.00 | R$ 0.00 | R$ 0.00 | R$ 12.15 | R$ 0.00 | R$ 0.00 | R$ 9.03 | R$ 5,828.50 | R$ 277.42 |
| 2023-10 | R$ 1,243.00 | R$ 5,828.50 | R$ 0.00 | R$ 0.00 | R$ 24.02 | R$ 0.00 | R$ 0.00 | R$ 9.03 | R$ 4,585.50 | R$ 301.44 |
| 2023-11 | R$ 153.50 | R$ 4,585.50 | R$ 0.00 | R$ 0.00 | R$ 10.54 | R$ 0.00 | R$ 0.00 | R$ 9.03 | R$ 4,432.00 | R$ 311.99 |
| 2023-12 | R$ 72.00 | R$ 4,432.00 | R$ 0.00 | R$ 0.00 | R$ 11.42 | R$ 0.00 | R$ 0.00 | R$ 9.03 | R$ 4,360.00 | R$ 323.40 |
| 2024-01 | R$ -804.50 | R$ 4,360.00 | R$ 0.00 | R$ 0.00 | R$ 12.00 | R$ 0.00 | R$ 0.00 | R$ 9.03 | R$ 5,164.50 | R$ 335.40 |
| 2024-02 | R$ -119.00 | R$ 5,164.50 | R$ 0.00 | R$ 0.00 | R$ 11.85 | R$ 0.00 | R$ 0.00 | R$ 9.03 | R$ 5,283.50 | R$ 347.25 |
| 2024-03 | R$ -528.00 | R$ 5,283.50 | R$ 0.00 | R$ 0.00 | R$ 8.71 | R$ 0.00 | R$ 0.00 | R$ 9.03 | R$ 5,811.50 | R$ 355.96 |
| 2024-04 | R$ 248.50 | R$ 5,811.50 | R$ 0.00 | R$ 0.00 | R$ 20.87 | R$ 0.00 | R$ 0.00 | R$ 9.03 | R$ 5,563.00 | R$ 376.82 |
| 2024-05 | R$ -356.50 | R$ 5,563.00 | R$ 0.00 | R$ 0.00 | R$ 7.37 | R$ 0.00 | R$ 0.00 | R$ 9.03 | R$ 5,919.50 | R$ 384.19 |
| 2024-06 | R$ -665.50 | R$ 5,919.50 | R$ 0.00 | R$ 0.00 | R$ 7.84 | R$ 0.00 | R$ 0.00 | R$ 9.03 | R$ 6,585.00 | R$ 392.04 |
| 2024-07 | R$ -1,515.50 | R$ 6,585.00 | R$ 0.00 | R$ 0.00 | R$ 6.92 | R$ 0.00 | R$ 0.00 | R$ 9.03 | R$ 8,100.50 | R$ 398.96 |
| 2024-08 | R$ 279.50 | R$ 8,100.50 | R$ 0.00 | R$ 0.00 | R$ 13.57 | R$ 0.00 | R$ 0.00 | R$ 9.03 | R$ 7,821.00 | R$ 412.53 |
| 2024-09 | R$ -372.50 | R$ 7,821.00 | R$ 0.00 | R$ 0.00 | R$ 8.49 | R$ 0.00 | R$ 0.00 | R$ 9.03 | R$ 8,193.50 | R$ 421.02 |
| 2024-10 | R$ -1,831.50 | R$ 8,193.50 | R$ 0.00 | R$ 0.00 | R$ 11.66 | R$ 0.00 | R$ 0.00 | R$ 9.03 | R$ 10,025.00 | R$ 432.68 |
| 2024-11 | R$ -270.00 | R$ 10,025.00 | R$ 0.00 | R$ 0.00 | R$ 7.85 | R$ 0.00 | R$ 0.00 | R$ 9.03 | R$ 10,295.00 | R$ 440.53 |
| 2024-12 | R$ 0.00 | R$ 10,295.00 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 9.03 | R$ 10,295.00 | R$ 440.53 |

## Monthly evolution

| Month | Trades | Win rate | Gross P&L | Fees | Slippage | Net before tax | Tax paid | Net after tax | Equity (before tax) | Equity (after tax) | Cum. return after tax |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2022-01 | 104 | 27.88% | R$ -102.00 | R$ 52.00 | R$ 104.00 | R$ -258.00 | R$ 17.53 | R$ -275.53 | R$ 9,742.00 | R$ 9,724.47 | -2.76% |
| 2022-02 | 92 | 31.52% | R$ -73.00 | R$ 46.00 | R$ 92.00 | R$ -211.00 | R$ 16.21 | R$ -227.21 | R$ 9,531.00 | R$ 9,497.26 | -5.03% |
| 2022-03 | 99 | 26.26% | R$ 121.00 | R$ 49.50 | R$ 99.00 | R$ -27.50 | R$ 20.64 | R$ -48.14 | R$ 9,503.50 | R$ 9,449.12 | -5.51% |
| 2022-04 | 78 | 34.62% | R$ 1,042.00 | R$ 39.00 | R$ 78.00 | R$ 925.00 | R$ 22.30 | R$ 902.70 | R$ 10,428.50 | R$ 10,351.83 | 3.52% |
| 2022-05 | 109 | 31.19% | R$ -562.00 | R$ 54.50 | R$ 109.00 | R$ -725.50 | R$ 18.52 | R$ -744.02 | R$ 9,703.00 | R$ 9,607.81 | -3.92% |
| 2022-06 | 95 | 27.37% | R$ -1,585.00 | R$ 47.50 | R$ 95.00 | R$ -1,727.50 | R$ 9.00 | R$ -1,736.50 | R$ 7,975.50 | R$ 7,871.31 | -21.29% |
| 2022-07 | 83 | 33.73% | R$ -631.00 | R$ 41.50 | R$ 83.00 | R$ -755.50 | R$ 8.04 | R$ -763.54 | R$ 7,220.00 | R$ 7,107.77 | -28.92% |
| 2022-08 | 99 | 29.29% | R$ -436.00 | R$ 49.50 | R$ 99.00 | R$ -584.50 | R$ 16.15 | R$ -600.65 | R$ 6,635.50 | R$ 6,507.11 | -34.93% |
| 2022-09 | 98 | 26.53% | R$ -870.00 | R$ 49.00 | R$ 98.00 | R$ -1,017.00 | R$ 27.71 | R$ -1,044.71 | R$ 5,618.50 | R$ 5,462.40 | -45.38% |
| 2022-10 | 87 | 33.33% | R$ -85.00 | R$ 43.50 | R$ 87.00 | R$ -215.50 | R$ 24.89 | R$ -240.38 | R$ 5,403.00 | R$ 5,222.02 | -47.78% |
| 2022-11 | 85 | 32.94% | R$ 460.00 | R$ 42.50 | R$ 85.00 | R$ 332.50 | R$ 19.48 | R$ 313.01 | R$ 5,735.50 | R$ 5,535.03 | -44.65% |
| 2022-12 | 91 | 31.87% | R$ -447.00 | R$ 45.50 | R$ 91.00 | R$ -583.50 | R$ 16.63 | R$ -600.13 | R$ 5,152.00 | R$ 4,934.90 | -50.65% |
| 2023-01 | 94 | 28.72% | R$ -9.00 | R$ 47.00 | R$ 94.00 | R$ -150.00 | R$ 16.68 | R$ -166.68 | R$ 5,002.00 | R$ 4,768.22 | -52.32% |
| 2023-02 | 64 | 37.50% | R$ 928.00 | R$ 32.00 | R$ 64.00 | R$ 832.00 | R$ 20.35 | R$ 811.65 | R$ 5,834.00 | R$ 5,579.87 | -44.20% |
| 2023-03 | 122 | 27.05% | R$ -181.00 | R$ 61.00 | R$ 122.00 | R$ -364.00 | R$ 15.30 | R$ -379.30 | R$ 5,470.00 | R$ 5,200.57 | -47.99% |
| 2023-04 | 89 | 26.97% | R$ -1,558.00 | R$ 44.50 | R$ 89.00 | R$ -1,691.50 | R$ 4.33 | R$ -1,695.83 | R$ 3,778.50 | R$ 3,504.74 | -64.95% |
| 2023-05 | 106 | 30.19% | R$ -1,106.00 | R$ 53.00 | R$ 106.00 | R$ -1,265.00 | R$ 11.37 | R$ -1,276.37 | R$ 2,513.50 | R$ 2,228.38 | -77.72% |
| 2023-06 | 77 | 41.56% | R$ 390.00 | R$ 38.50 | R$ 77.00 | R$ 274.50 | R$ 16.06 | R$ 258.44 | R$ 2,788.00 | R$ 2,486.82 | -75.13% |
| 2023-07 | 87 | 35.63% | R$ 1,143.00 | R$ 43.50 | R$ 87.00 | R$ 1,012.50 | R$ 24.53 | R$ 987.97 | R$ 3,800.50 | R$ 3,474.79 | -65.25% |
| 2023-08 | 100 | 38.00% | R$ 665.00 | R$ 50.00 | R$ 100.00 | R$ 515.00 | R$ 16.23 | R$ 498.76 | R$ 4,315.50 | R$ 3,973.55 | -60.26% |
| 2023-09 | 93 | 31.18% | R$ 424.00 | R$ 46.50 | R$ 93.00 | R$ 284.50 | R$ 12.15 | R$ 272.35 | R$ 4,600.00 | R$ 4,245.90 | -57.54% |
| 2023-10 | 78 | 41.03% | R$ 1,360.00 | R$ 39.00 | R$ 78.00 | R$ 1,243.00 | R$ 24.02 | R$ 1,218.98 | R$ 5,843.00 | R$ 5,464.89 | -45.35% |
| 2023-11 | 87 | 32.18% | R$ 284.00 | R$ 43.50 | R$ 87.00 | R$ 153.50 | R$ 10.54 | R$ 142.96 | R$ 5,996.50 | R$ 5,607.84 | -43.92% |
| 2023-12 | 106 | 31.13% | R$ 231.00 | R$ 53.00 | R$ 106.00 | R$ 72.00 | R$ 11.42 | R$ 60.59 | R$ 6,068.50 | R$ 5,668.43 | -43.32% |
| 2024-01 | 111 | 30.63% | R$ -638.00 | R$ 55.50 | R$ 111.00 | R$ -804.50 | R$ 12.00 | R$ -816.50 | R$ 5,264.00 | R$ 4,851.93 | -51.48% |
| 2024-02 | 76 | 32.89% | R$ -5.00 | R$ 38.00 | R$ 76.00 | R$ -119.00 | R$ 11.85 | R$ -130.85 | R$ 5,145.00 | R$ 4,721.07 | -52.79% |
| 2024-03 | 94 | 27.66% | R$ -387.00 | R$ 47.00 | R$ 94.00 | R$ -528.00 | R$ 8.71 | R$ -536.71 | R$ 4,617.00 | R$ 4,184.37 | -58.16% |
| 2024-04 | 113 | 33.63% | R$ 418.00 | R$ 56.50 | R$ 113.00 | R$ 248.50 | R$ 20.87 | R$ 227.63 | R$ 4,865.50 | R$ 4,412.01 | -55.88% |
| 2024-05 | 105 | 29.52% | R$ -199.00 | R$ 52.50 | R$ 105.00 | R$ -356.50 | R$ 7.37 | R$ -363.87 | R$ 4,509.00 | R$ 4,048.14 | -59.52% |
| 2024-06 | 95 | 31.58% | R$ -523.00 | R$ 47.50 | R$ 95.00 | R$ -665.50 | R$ 7.84 | R$ -673.35 | R$ 3,843.50 | R$ 3,374.79 | -66.25% |
| 2024-07 | 119 | 27.73% | R$ -1,337.00 | R$ 59.50 | R$ 119.00 | R$ -1,515.50 | R$ 6.92 | R$ -1,522.42 | R$ 2,328.00 | R$ 1,852.37 | -81.48% |
| 2024-08 | 83 | 39.76% | R$ 404.00 | R$ 41.50 | R$ 83.00 | R$ 279.50 | R$ 13.57 | R$ 265.93 | R$ 2,607.50 | R$ 2,118.30 | -78.82% |
| 2024-09 | 93 | 34.41% | R$ -233.00 | R$ 46.50 | R$ 93.00 | R$ -372.50 | R$ 8.49 | R$ -380.99 | R$ 2,235.00 | R$ 1,737.31 | -82.63% |
| 2024-10 | 117 | 24.79% | R$ -1,656.00 | R$ 58.50 | R$ 117.00 | R$ -1,831.50 | R$ 11.66 | R$ -1,843.16 | R$ 403.50 | R$ -105.85 | -101.06% |
| 2024-11 | 44 | 27.27% | R$ -204.00 | R$ 22.00 | R$ 44.00 | R$ -270.00 | R$ 7.85 | R$ -277.85 | R$ 133.50 | R$ -383.70 | -103.84% |
| 2024-12 | 0 | n/a | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 133.50 | R$ -383.70 | -103.84% |

## Charts

### Equity before and after tax

![Equity before and after tax](figures/ema_sw_9_lw_21_rr/equity.png)

### Drawdown

![Drawdown](figures/ema_sw_9_lw_21_rr/drawdown.png)

### Net P&L per session

![Net P&L per session](figures/ema_sw_9_lw_21_rr/daily_pnl.png)

### Net P&L per month

![Net P&L per month](figures/ema_sw_9_lw_21_rr/monthly_pnl.png)

### Cumulative costs

![Cumulative costs](figures/ema_sw_9_lw_21_rr/costs.png)

### Distribution of trade results

![Distribution of trade results](figures/ema_sw_9_lw_21_rr/trade_pnl.png)

### Session of the largest losing trade

![Session of the largest losing trade](figures/ema_sw_9_lw_21_rr/worst_session.png)

## Notes

- Simulated on OHLC bars: fills at the next bar's open, no order book or partial fills.
- Taxes are an estimate for an individual with no other day-trade results that month; not tax advice.
- Price data is not included in this report (provider terms); rerun with `run_experiment` to reproduce it locally.
