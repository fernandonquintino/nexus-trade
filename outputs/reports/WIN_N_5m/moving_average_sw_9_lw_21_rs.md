# moving_average_sw_9_lw_21_rs: WIN$N 5m

|  |  |
| --- | --- |
| Instrument | WIN$N (WIN (mini Ibovespa future)) |
| Data source | MetaTrader 5 terminal (Clear) |
| Timeframe | 5m |
| Period | 2026-06-01 to 2026-12-16 |
| Sessions in the period | 138 (2026-06-01 to 2026-12-16) |
| Strategy | `moving_average_crossover` (report `moving_average_sw_9_lw_21_rs`) |
| Net P&L before tax | R$ -2,420.50 |
| Net P&L after tax | R$ -2,712.31 |
| Generated | 2026-12-17 21:42 by `nexus_trade.write_report`, code 40ce6c9 |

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
| `reset_each_session` | `True` |
| `reset_on_roll` | `False` |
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
Rows received: 15,776 | clean rows: 15,775 | timeframe: 0 days 00:05:00
Sessions: 140 (2026-05-28 -> 2026-12-16)
Rows removed:
  - exact duplicate timestamps: 0
  - missing OHLCV values: 0
  - non-positive prices / negative volume: 0
  - inconsistent OHLC (high/low outside open/close): 0
  - zero volume (no trades: prices not executable): 0
  - outside official session hours: 1  e.g. 2026-10-28 18:25:00-03:00
Missing bars vs official schedule: 45 in 4 of 140 sessions (never filled).
Sessions whose data starts after the official open: 3.
Note: MetaTrader 5 data: history depth depends on the broker server and on the terminal's 'Max bars in chart' setting.
Note: Stock history on broker MT5 servers can be dividend-adjusted (Clear's is): bars before the latest ex-date are scaled below the prices actually traded, and the scale changes at each new ex-date. Intraday % returns are unaffected; lot sizing and fixed BRL costs are. Futures series such as WIN$N are unadjusted.
Note: Fetched 15,889 bars from the MT5 terminal (server_tz='America/Sao_Paulo', volume='real').
Note: Symbol WIN$N: IBOVESPA MINI - Por Liquidez (WING27) - Sem Ajustes; lot (volume_min/step) 1/1; digits 0; currency BRL.
Note: Local cache WIN$N_5m.parquet: 138,641 bars, 2021-12-17 -> 2026-12-16.

Requested period: 2026-06-01 -> 2026-12-16
Sessions with data in the period: 138 (2026-06-01 -> 2026-12-16)
Warm-up sessions before the start (indicators only, no trading): 2
Weekdays without data inside the period: 5 (2026-06-04, 2026-09-07, 2026-10-12, 2026-11-02, 2026-11-20) - B3 holidays or provider gaps; check them against the B3 calendar.
```

Look-ahead check passed at 25 truncation points.

Contract rolls of the continuous series in the loaded window (positions are flat overnight, so no trade crosses a roll):

| Session | Offset before | Offset after | Price jump (points) |
| --- | ---: | ---: | ---: |
| 2026-06-17 | 14,235 | 10,880 | 3,355 |
| 2026-08-12 | 10,880 | 7,430 | 3,450 |
| 2026-10-14 | 7,430 | 2,970 | 4,460 |
| 2026-12-16 | 2,970 | 0 | 2,970 |

## Results before tax

| Section | Metric | Value | Note |
| --- | --- | ---: | --- |
| Financial | Initial capital | R$ 10,000.00 |  |
| Financial | Final capital | R$ 7,579.50 | equity at the last bar (positions are flat) |
| Financial | Gross P&L (before execution costs) | R$ -1,558.00 | at raw bar-open prices, before fees and slippage |
| Financial | Total transaction costs (fees) | R$ 287.50 |  |
| Financial | Total estimated slippage | R$ 575.00 |  |
| Financial | Net P&L (after execution costs) | R$ -2,420.50 | before income tax |
| Financial | Total return | -24.20% | on the initial capital; futures are margined, so this depends on the capital chosen |
| Financial | Annualized return | -39.71% | compounded over 138 sessions, 252 per year |
| Financial | Average daily return | -0.16% | mean over all 138 sessions in the period, including days without trades |
| Trading | Period | 2026-06-01 -> 2026-12-16 |  |
| Trading | Trading days (sessions) | 138 |  |
| Trading | Sessions skipped (incomplete data) | 0 |  |
| Trading | Completed trades | 575 | a reversal closes one trade and opens another |
| Trading | Executions (filled orders) | 1,150 | entries + exits; a reversal is one exit and one entry at the same open |
| Trading | Long trades | 283 | net R$ -1,387.50 |
| Trading | Short trades | 292 | net R$ -1,033.00 |
| Trading | Net P&L long | R$ -1,387.50 | after costs |
| Trading | Net P&L short | R$ -1,033.00 | after costs |
| Trading | Winning trades | 228 | net P&L > 0 |
| Trading | Losing trades | 347 | net P&L < 0 |
| Trading | Win rate | 39.65% |  |
| Trading | Average winning trade | R$ 98.87 |  |
| Trading | Average losing trade | R$ -71.94 |  |
| Trading | Average net P&L per trade | R$ -4.21 | expectancy per trade, after costs |
| Trading | Payoff ratio | 1.37 | mean win / \|mean loss\| |
| Trading | Largest winning trade | R$ 1,082.50 |  |
| Trading | Largest losing trade | R$ -682.50 |  |
| Trading | Profit factor | 0.90 | sum of wins / \|sum of losses\| |
| Trading | Average trade duration | 1h 22m | entry fill to exit fill |
| Trading | Exits by reason | signal 485, session_close 90 |  |
| Risk | Maximum drawdown | R$ 6,009.50 | peak-to-trough on bar-close equity |
| Risk | Maximum drawdown (%) | 44.55% | relative to the running peak |
| Risk | Sharpe ratio | -0.91 | daily P&L over the initial capital (fixed contracts); annualized (sqrt 252), 138 daily returns, risk-free rate 0.00%/yr; short samples are unreliable |
| Risk | Sortino ratio | -1.16 | daily P&L over the initial capital (fixed contracts); annualized (sqrt 252), target 0%, 138 daily returns |
| Risk | Calmar ratio | -0.89 | annualized return / max drawdown (%) |
| Risk | Profitable months | 42.86% | share of the 7 months with data, months without trades included |
| Risk | Profitable trading days | 48.55% | share of the 138 days with at least one trade |
| Risk | Time in market | 61.06% | share of bars ending with an open position |

## Results after tax

Day-trade income tax applied month by month to the results above. Cash timing is simplified: IRRF is deducted at the end of each profitable session and the DARF at the end of the month (it is actually due on the last business day of the next month).

| Section | Metric | Value | Note |
| --- | --- | ---: | --- |
| After tax | Income tax due | R$ 211.40 | 20% of monthly taxable day-trade profit |
| After tax | IRRF withheld | R$ 135.29 | 1% of each profitable session's net result |
| After tax | DARF paid | R$ 156.51 | tax due minus IRRF credit |
| After tax | Total tax paid | R$ 291.81 | IRRF + DARF (cash out) |
| After tax | Final capital after tax | R$ 7,287.69 | cash basis |
| After tax | Net P&L after tax | R$ -2,712.31 |  |
| After tax | Total return after tax | -27.12% |  |
| After tax | Maximum drawdown after tax | R$ 6,040.09 | peak-to-trough on after-tax equity |
| After tax | Maximum drawdown after tax (%) | 45.66% | relative to the running peak |
| After tax | Loss carryforward left | R$ 3,477.50 | offsets future day-trade gains |
| After tax | IRRF credit left | R$ 80.41 | offsets future day-trade tax |
| After tax | DARF deferred (owed) | R$ 0.00 | below the R$ 10 minimum, payable with a later DARF |

### Monthly tax computation

| Month | Net result | Loss carried in | Taxable | Tax due (20%) | IRRF withheld | IRRF credit used | DARF paid | DARF deferred | Loss carried out | IRRF credit left |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2026-06 | R$ -51.00 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 19.54 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 51.00 | R$ 19.54 |
| 2026-07 | R$ 304.50 | R$ 51.00 | R$ 253.50 | R$ 50.70 | R$ 15.17 | R$ 34.70 | R$ 16.00 | R$ 0.00 | R$ 0.00 | R$ 0.00 |
| 2026-08 | R$ 803.50 | R$ 0.00 | R$ 803.50 | R$ 160.70 | R$ 20.19 | R$ 20.19 | R$ 140.51 | R$ 0.00 | R$ 0.00 | R$ 0.00 |
| 2026-09 | R$ -285.00 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 19.41 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 285.00 | R$ 19.41 |
| 2026-10 | R$ -935.00 | R$ 285.00 | R$ 0.00 | R$ 0.00 | R$ 30.60 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 1,220.00 | R$ 50.01 |
| 2026-11 | R$ 6.00 | R$ 1,220.00 | R$ 0.00 | R$ 0.00 | R$ 23.29 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 1,214.00 | R$ 73.30 |
| 2026-12 | R$ -2,263.50 | R$ 1,214.00 | R$ 0.00 | R$ 0.00 | R$ 7.11 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 3,477.50 | R$ 80.41 |

## Monthly evolution

| Month | Trades | Win rate | Gross P&L | Fees | Slippage | Net before tax | Tax paid | Net after tax | Equity (before tax) | Equity (after tax) | Cum. return after tax |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2026-06 | 92 | 33.70% | R$ 87.00 | R$ 46.00 | R$ 92.00 | R$ -51.00 | R$ 19.54 | R$ -70.53 | R$ 9,949.00 | R$ 9,929.47 | -0.71% |
| 2026-07 | 91 | 40.66% | R$ 441.00 | R$ 45.50 | R$ 91.00 | R$ 304.50 | R$ 31.16 | R$ 273.33 | R$ 10,253.50 | R$ 10,202.80 | 2.03% |
| 2026-08 | 79 | 46.84% | R$ 922.00 | R$ 39.50 | R$ 79.00 | R$ 803.50 | R$ 160.70 | R$ 642.80 | R$ 11,057.00 | R$ 10,845.60 | 8.46% |
| 2026-09 | 84 | 42.86% | R$ -159.00 | R$ 42.00 | R$ 84.00 | R$ -285.00 | R$ 19.41 | R$ -304.41 | R$ 10,772.00 | R$ 10,541.19 | 5.41% |
| 2026-10 | 102 | 42.16% | R$ -782.00 | R$ 51.00 | R$ 102.00 | R$ -935.00 | R$ 30.60 | R$ -965.60 | R$ 9,837.00 | R$ 9,575.59 | -4.24% |
| 2026-11 | 70 | 38.57% | R$ 111.00 | R$ 35.00 | R$ 70.00 | R$ 6.00 | R$ 23.29 | R$ -17.29 | R$ 9,843.00 | R$ 9,558.30 | -4.42% |
| 2026-12 | 57 | 29.82% | R$ -2,178.00 | R$ 28.50 | R$ 57.00 | R$ -2,263.50 | R$ 7.11 | R$ -2,270.61 | R$ 7,579.50 | R$ 7,287.69 | -27.12% |

## Charts

### Equity before and after tax

![Equity before and after tax](figures/moving_average_sw_9_lw_21_rs/equity.png)

### Drawdown

![Drawdown](figures/moving_average_sw_9_lw_21_rs/drawdown.png)

### Net P&L per session

![Net P&L per session](figures/moving_average_sw_9_lw_21_rs/daily_pnl.png)

### Net P&L per month

![Net P&L per month](figures/moving_average_sw_9_lw_21_rs/monthly_pnl.png)

### Cumulative costs

![Cumulative costs](figures/moving_average_sw_9_lw_21_rs/costs.png)

### Distribution of trade results

![Distribution of trade results](figures/moving_average_sw_9_lw_21_rs/trade_pnl.png)

### Session of the largest losing trade

![Session of the largest losing trade](figures/moving_average_sw_9_lw_21_rs/worst_session.png)

## Notes

- Simulated on OHLC bars: fills at the next bar's open, no order book or partial fills.
- Taxes are an estimate for an individual with no other day-trade results that month; not tax advice.
- Price data is not included in this report (provider terms); rerun with `run_experiment` to reproduce it locally.
