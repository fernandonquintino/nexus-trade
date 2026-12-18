# moving_average_sw_9_lw_21: PETR4 5m

|  |  |
| --- | --- |
| Instrument | PETR4 (B3 cash equity) |
| Data source | Yahoo Finance |
| Timeframe | 5m |
| Period | 2026-09-15 to 2026-12-16 |
| Sessions in the period | 64 (2026-09-15 to 2026-12-16) |
| Strategy | `moving_average_crossover` (report `moving_average_sw_9_lw_21`) |
| Net P&L before tax | R$ -1,381.07 |
| Net P&L after tax | R$ -1,388.40 |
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
| `reset_each_session` | `False` |
| `reset_on_roll` | `False` |
| `legacy_equality` | `False` |

## Assumptions

| Item | Value | Status / source |
| --- | --- | --- |
| Instrument | B3 cash equity | spec in `nexus_trade.market` |
| Initial capital | R$ 10,000.00 | user setting |
| Lot size | 100 | verified: B3 standard lot |
| Capital allocation | 95.00% | user setting |
| Fixed cost per order | R$ 0.00 | unverified: Clear stock brokerage reported as zero |
| Proportional fees | 2.3 bps per side | verified: B3 cash-equity day-trade fee, lowest tier |
| Slippage per side | 2 bps | illustrative assumption |
| Entry cutoff / forced flatten | 16:30 / 16:45 | user setting |
| Broker forced close (zeragem) | off | Clear cost table: R$ 20.00 per contract |
| Fills | next bar open, slippage against the trade | engine rule (no look-ahead) |
| Entries | reversals allowed | strategy definition |
| Stop loss / take profit | off | user setting or strategy baseline |
| Maximum holding time | off | user setting |
| Income tax | 20% of monthly net day-trade profit, losses carried | IN RFB 1.585/2015 |
| IRRF (withheld) | 1% of each profitable session, credited | IN RFB 1.585/2015 |

## Data quality

```text
Source: yahoo:PETR4.SA:5m
Rows received: 5,462 | clean rows: 5,429 | timeframe: 0 days 00:05:00
Sessions: 66 (2026-09-11 -> 2026-12-16)
Rows removed:
  - exact duplicate timestamps: 0
  - missing OHLCV values: 0
  - non-positive prices / negative volume: 0
  - inconsistent OHLC (high/low outside open/close): 0
  - zero volume (no trades: prices not executable): 33  e.g. 2026-09-11 10:00:00-03:00, 2026-09-14 10:00:00-03:00, 2026-09-18 10:00:00-03:00
  - outside official session hours: 0
Missing bars vs official schedule: 487 in 65 of 66 sessions (never filled).
Sessions whose data starts after the official open: 50.
Sessions whose data ends before the official close: 65 of 66
  - official close 17:00: 34 sessions (2026-09-11 -> 2026-10-30), data typically ends 16:55
  - official close 18:00: 31 sessions (2026-11-03 -> 2026-12-16), data typically ends 17:00
Note: Yahoo serves 5m bars only for roughly the last 60 sessions; older sessions can only come from the local cache.
Note: Yahoo intraday prices are not dividend-adjusted ('Adj Close' equals 'Close'); split handling by Yahoo is not guaranteed - check corporate actions in the period.
Note: Served from the local cache; no download needed.
Note: Local cache PETR4.SA_5m.parquet: 5,462 bars, 2026-09-11 -> 2026-12-16.

Requested period: 2026-09-15 -> 2026-12-16
Sessions with data in the period: 64 (2026-09-15 -> 2026-12-16)
Warm-up sessions before the start (indicators only, no trading): 2
Weekdays without data inside the period: 3 (2026-10-12, 2026-11-02, 2026-11-20) - B3 holidays or provider gaps; check them against the B3 calendar.
```

Look-ahead check passed at 25 truncation points.

## Results before tax

| Section | Metric | Value | Note |
| --- | --- | ---: | --- |
| Financial | Initial capital | R$ 10,000.00 |  |
| Financial | Final capital | R$ 8,618.93 | equity at the last bar (positions are flat) |
| Financial | Gross P&L (before execution costs) | R$ -714.00 | at raw bar-open prices, before fees and slippage |
| Financial | Total transaction costs (fees) | R$ 356.80 |  |
| Financial | Total estimated slippage | R$ 310.26 |  |
| Financial | Net P&L (after execution costs) | R$ -1,381.07 | before income tax |
| Financial | Total return | -13.81% | on the initial capital; futures are margined, so this depends on the capital chosen |
| Financial | Annualized return | -44.30% | compounded over 64 sessions, 252 per year |
| Financial | Average daily return | -0.23% | mean over all 64 sessions in the period, including days without trades |
| Trading | Period | 2026-09-15 -> 2026-12-16 |  |
| Trading | Trading days (sessions) | 64 |  |
| Trading | Sessions skipped (incomplete data) | 0 |  |
| Trading | Completed trades | 117 | a reversal closes one trade and opens another |
| Trading | Executions (filled orders) | 234 | entries + exits; a reversal is one exit and one entry at the same open |
| Trading | Winning trades | 39 | net P&L > 0 |
| Trading | Losing trades | 78 | net P&L < 0 |
| Trading | Win rate | 33.33% |  |
| Trading | Average winning trade | R$ 36.38 |  |
| Trading | Average losing trade | R$ -35.90 |  |
| Trading | Average net P&L per trade | R$ -11.80 | expectancy per trade, after costs |
| Trading | Payoff ratio | 1.01 | mean win / \|mean loss\| |
| Trading | Largest winning trade | R$ 146.45 |  |
| Trading | Largest losing trade | R$ -395.44 |  |
| Trading | Profit factor | 0.51 | sum of wins / \|sum of losses\| |
| Trading | Average trade duration | 1h 21m | entry fill to exit fill |
| Trading | Exits by reason | signal 89, session_close 28 |  |
| Risk | Maximum drawdown | R$ 1,506.28 | peak-to-trough on bar-close equity |
| Risk | Maximum drawdown (%) | 14.91% | relative to the running peak |
| Risk | Sharpe ratio | -5.03 | daily returns on equity; annualized (sqrt 252), 64 daily returns, risk-free rate 0.00%/yr; short samples are unreliable |
| Risk | Sortino ratio | -5.23 | daily returns on equity; annualized (sqrt 252), target 0%, 64 daily returns |
| Risk | Calmar ratio | -2.97 | annualized return / max drawdown (%) |
| Risk | Profitable months | 0.00% | share of the 4 months with data, months without trades included |
| Risk | Profitable trading days | 36.51% | share of the 63 days with at least one trade |
| Risk | Time in market | 36.33% | share of bars ending with an open position |

## Results after tax

Day-trade income tax applied month by month to the results above. Cash timing is simplified: IRRF is deducted at the end of each profitable session and the DARF at the end of the month (it is actually due on the last business day of the next month).

| Section | Metric | Value | Note |
| --- | --- | ---: | --- |
| After tax | Income tax due | R$ 0.00 | 20% of monthly taxable day-trade profit |
| After tax | IRRF withheld | R$ 7.33 | 1% of each profitable session's net result |
| After tax | DARF paid | R$ 0.00 | tax due minus IRRF credit |
| After tax | Total tax paid | R$ 7.33 | IRRF + DARF (cash out) |
| After tax | Final capital after tax | R$ 8,611.60 | cash basis |
| After tax | Net P&L after tax | R$ -1,388.40 |  |
| After tax | Total return after tax | -13.88% |  |
| After tax | Maximum drawdown after tax | R$ 1,509.82 | peak-to-trough on after-tax equity |
| After tax | Maximum drawdown after tax (%) | 14.96% | relative to the running peak |
| After tax | Loss carryforward left | R$ 1,381.07 | offsets future day-trade gains |
| After tax | IRRF credit left | R$ 7.33 | offsets future day-trade tax |
| After tax | DARF deferred (owed) | R$ 0.00 | below the R$ 10 minimum, payable with a later DARF |

### Monthly tax computation

| Month | Net result | Loss carried in | Taxable | Tax due (20%) | IRRF withheld | IRRF credit used | DARF paid | DARF deferred | Loss carried out | IRRF credit left |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2026-09 | R$ -98.75 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 0.97 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 98.75 | R$ 0.97 |
| 2026-10 | R$ -81.13 | R$ 98.75 | R$ 0.00 | R$ 0.00 | R$ 4.07 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 179.88 | R$ 5.04 |
| 2026-11 | R$ -762.46 | R$ 179.88 | R$ 0.00 | R$ 0.00 | R$ 1.55 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 942.34 | R$ 6.59 |
| 2026-12 | R$ -438.73 | R$ 942.34 | R$ 0.00 | R$ 0.00 | R$ 0.74 | R$ 0.00 | R$ 0.00 | R$ 0.00 | R$ 1,381.07 | R$ 7.33 |

## Monthly evolution

| Month | Trades | Win rate | Gross P&L | Fees | Slippage | Net before tax | Tax paid | Net after tax | Equity (before tax) | Equity (after tax) | Cum. return after tax |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2026-09 | 18 | 38.89% | R$ -23.00 | R$ 40.52 | R$ 35.23 | R$ -98.75 | R$ 0.97 | R$ -99.72 | R$ 9,901.25 | R$ 9,900.28 | -1.00% |
| 2026-10 | 41 | 31.71% | R$ 114.00 | R$ 104.37 | R$ 90.76 | R$ -81.13 | R$ 4.07 | R$ -85.19 | R$ 9,820.12 | R$ 9,815.09 | -1.85% |
| 2026-11 | 34 | 38.24% | R$ -521.00 | R$ 129.15 | R$ 112.31 | R$ -762.46 | R$ 1.55 | R$ -764.01 | R$ 9,057.66 | R$ 9,051.07 | -9.49% |
| 2026-12 | 24 | 25.00% | R$ -284.00 | R$ 82.76 | R$ 71.97 | R$ -438.73 | R$ 0.74 | R$ -439.47 | R$ 8,618.93 | R$ 8,611.60 | -13.88% |

## Charts

### Equity before and after tax

![Equity before and after tax](figures/moving_average_sw_9_lw_21/equity.png)

### Drawdown

![Drawdown](figures/moving_average_sw_9_lw_21/drawdown.png)

### Net P&L per session

![Net P&L per session](figures/moving_average_sw_9_lw_21/daily_pnl.png)

### Net P&L per month

![Net P&L per month](figures/moving_average_sw_9_lw_21/monthly_pnl.png)

### Cumulative costs

![Cumulative costs](figures/moving_average_sw_9_lw_21/costs.png)

### Distribution of trade results

![Distribution of trade results](figures/moving_average_sw_9_lw_21/trade_pnl.png)

### Session of the largest losing trade

![Session of the largest losing trade](figures/moving_average_sw_9_lw_21/worst_session.png)

## Notes

- Simulated on OHLC bars: fills at the next bar's open, no order book or partial fills.
- Taxes are an estimate for an individual with no other day-trade results that month; not tax advice.
- Price data is not included in this report (provider terms); rerun with `run_experiment` to reproduce it locally.
