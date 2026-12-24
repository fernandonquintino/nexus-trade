# Strategies tested

**None of these rules is a reasonably safe profit.** SMA 50/200, the dollar gap and the first oil winner made money in both periods, but all three could still be luck.

Every rule trades one mini index contract (WIN), opens and closes on the same day, and closes at the latest 25 minutes before the session ends. Results are in R$ after costs of R$ 1.50 per round trip and before tax.

- **Development:** 2022 to 2024, used to choose the settings.
- **Test:** January 2025 to 13 November 2026, where the oil data ends.

| Family | Version | Development, R$ | Test, R$ | Test per month [95% interval] | Months positive |
| --- | --- | ---: | ---: | ---: | ---: |
| [SMA crossover](#1-sma-crossover) | Baseline 9/21 | -8,134 | +2,304 | +104 [-469, 637] | 31 of 59 |
| | **Winner 50/200** | **+3,620** | **+2,124** | +95 [-162, 385] | 31 of 59 |
| [EMA crossover](#2-ema-crossover) | Baseline 9/21 | -10,362 | -2,360 | -106 [-604, 400] | 21 of 59 |
| | Winner 20/50 | -1,659 | -2,819 | -127 [-309, 58] | 25 of 59 |
| [Donchian breakout](#3-donchian-breakout) | Baseline | -4,542 | +1,190 | +53 [-544, 624] | 25 of 59 |
| | Winner | +1,350 | -3,579 | -161 [-640, 332] | 30 of 59 |
| [Opening range](#4-opening-range-breakout) | Baseline | -2,391 | -1,526 | -69 [-126, -14] | 20 of 59 |
| | Winner | -622 | -1,284 | -58 [-115, 1] | 26 of 59 |
| [Bollinger bands](#5-bollinger-bands) | Baseline | -1,072 | -12,140 | -546 [-1,026, -85] | 23 of 59 |
| | Winner | +1,891 | -1,386 | -62 [-528, 376] | 32 of 59 |
| [RSI](#6-rsi) | Baseline | -610 | -2,679 | -120 [-536, 263] | 24 of 59 |
| | Winner | +3,800 | -1,336 | -60 [-432, 298] | 30 of 59 |
| [Opening gap](#7-opening-gap-reversal) | Baseline | -815 | -4,472 | -201 [-408, -77] | 20 of 59 |
| | Winner | -304 | -3,978 | -179 [-383, -62] | 15 of 59 |
| [Oil divergence](#8-oil-divergence) | Original rule | -1,140 | -758 | -34 [-112, 46] | 25 of 59 |
| | **First winner** | **+939** | **+1,316** | +59 [-90, 214] | 28 of 59 |
| | Wider-search winner | +1,888 | -891 | -40 [-134, 54] | 30 of 59 |
| [Dollar gap](#9-dollar-gap) | **Winner** | **+9,238** | **+1,420** | +64 [-207, 335] | 40 of 59 |
| [Candle momentum](#10-candle-momentum) | Original rule | -1,755 | +1,485 | +67 [-48, 190] | 20 of 59 |
| | Winner | +1,221 | -273 | -12 [-88, 64] | 29 of 59 |

Bold: positive in both periods. "Winner" means the best settings on the development years, not a rule that works. Source: [comparison study](../outputs/reports/studies/comparison/summary.md).

**How to read the charts.** Blue bars add up the winning trades of each month, red bars the losing ones, and the line joins the net results. The dashed line separates development from test. The money scale is the same inside each chart but changes from one family to another. November 2026 is a partial month. In the charts, "Your rule" is the original rule.

Unless stated, rules use 5-minute candles, decide when a candle closes and trade at the next candle's opening price.

## 1. SMA crossover

- **Idea:** follow the trend. A fast average crossing a slow one marks a change of direction.
- **Buy** when the short simple average crosses above the long one. **Sell** when it crosses below.
- **Exit:** the opposite cross, which also reverses the position, or the end of the day. No stop or target.
- **Settings tested:** 87 pairs of averages, restarting each day or not, on 1- and 5-minute candles.

![SMA crossover](../outputs/reports/studies/comparison/figures/gains_losses_sma.png)

**Verdict: the best of the classic indicators, not proven.** The 50/200 version trades about 12 times a month instead of 110, so it pays about R$ 19 a month in costs instead of R$ 165. Being followed on paper.

## 2. EMA crossover

- **Idea and rules:** as above, with exponential averages, which react faster to recent prices.
- **Winner:** 20/50, restarting each day.

![EMA crossover](../outputs/reports/studies/comparison/figures/gains_losses_ema.png)

**Verdict: no.** Both versions lost in both periods.

## 3. Donchian breakout

- **Idea:** a new high or low starts a move.
- **Buy** when a candle closes above the highest price of the previous 20 candles. **Sell** when it closes below the lowest.
- **Exit:** the opposite breakout, which reverses the position, or the end of the day.
- **Winner:** 100 candles, with the close at least 20 points beyond the level.

![Donchian breakout](../outputs/reports/studies/comparison/figures/gains_losses_donchian.png)

**Verdict: no.** The winner made 1,350 and then lost 3,579.

## 4. Opening range breakout

- **Idea:** the first minutes set a range, and leaving it shows the day's direction.
- **Buy** when a candle closes above the range of the first 15 minutes. **Sell** when it closes below. One trade a day.
- **Exit:** 150-point stop, 150-point target, or the end of the day.
- **Winner:** a range of 5 minutes.

![Opening range breakout](../outputs/reports/studies/comparison/figures/gains_losses_opening_range.png)

**Verdict: no.** Small, steady losses in both periods.

## 5. Bollinger bands

- **Idea:** prices far from their average tend to come back.
- **Buy** when a candle closes below the lower band. **Sell** when it closes above the upper band. The bands are the 20-candle average plus and minus 2 standard deviations.
- **Exit:** return to the average, or the end of the day.
- **Winner:** an average of 50 candles.

![Bollinger bands](../outputs/reports/studies/comparison/figures/gains_losses_bollinger.png)

**Verdict: no.** The baseline had the worst result of all: -12,140 in the test period.

## 6. RSI

- **Idea:** as with Bollinger, using an indicator of recent strength from 0 to 100.
- **Buy** when the 14-candle RSI rises back above 30. **Sell** when it falls back below 70.
- **Exit:** RSI reaches 50, or the end of the day.
- **Winner:** 21 candles, with levels 40 and 60.

![RSI](../outputs/reports/studies/comparison/figures/gains_losses_rsi.png)

**Verdict: no.** The winner won 67% of its test trades and still lost money: its losing trades were larger than its winning ones.

## 7. Opening gap reversal

- **Idea:** when the market opens far from yesterday's close, it tends to return.
- **Buy** after an opening at least 300 points below the previous close. **Sell** after one at least 300 points above. One trade a day, entered after the first candle.
- **Exit:** 150-point stop, 150-point target, or the end of the day.
- **Winner:** gaps of at least 500 points.

![Opening gap reversal](../outputs/reports/studies/comparison/figures/gains_losses_opening_gap.png)

**Verdict: no, and a warning about stops.** More than half of the winner's test loss came in one month, October 2026. On the 26th the market halted and reopened far lower, and a trade with a R$ 30 stop lost R$ 2,087.

## 8. Oil divergence

- **Idea:** the index should follow oil, so trade when it lags behind.
- **Measure at 09:59, on 1-minute candles:** Brent's change over 24 hours minus WIN's change since the open.
- **Buy** above +1.5 points. **Sell** below -1.5 points.
- **Exit:** stop at 0.15% of the index, target at 1.5 times the stop, or the end of the day.
- **First winner:** threshold 2.5, stop and target both 0.50%.
- **Wider-search winner:** decide at 09:30 against the previous close, threshold 1.5, stop 0.30%, target 0.15%.

![Oil divergence](../outputs/reports/studies/comparison/figures/gains_losses_oil.png)

**Verdict: no reliable edge.** Without the days on which Brent probably changed contract, the first winner's test result falls from 1,317 to 276. Details: [oil study](../outputs/reports/studies/oil/summary.md).

## 9. Dollar gap

- **Idea:** the dollar and the index usually move in opposite directions. The dollar's overnight move implies a move for the index, and WIN is expected to return to that value.
- **Measure at 09:59, on 1-minute candles:** WIN's move since the previous close against the move implied by the dollar over the last 60 sessions.
- **Buy** when WIN is more than one typical error below the implied value. **Sell** when it is above.
- **Exit:** stop and target both at 1% of the index, or the end of the day.

![Dollar gap](../outputs/reports/studies/comparison/figures/gains_losses_dollar.png)

**Verdict: the most interesting, not proven.** It was positive in every year, but its monthly result fell by three quarters in the test period. It lost about 1,500 in each of three months in a row, from December 2025 to February 2026, against an average result of +181 a month. Being followed on paper. Details: [wider search](../outputs/reports/studies/oil/comparison.md).

## 10. Candle momentum

- **Idea:** three candles in the same direction, in line with the trend, tend to continue.
- **Buy** when the last 3 candles are positive, the latest closes above the 9 average, and the 50 average is above the 200. **Sell** on the mirror image. One entry a day, from 10:00 to 11:00.
- **Exit:** 400-point stop, 400-point target, or the end of the day.
- **Winner:** exponential averages, trend pair 100/400, and all 3 candles entirely beyond the fast average.
- **Entry from 10:30 to 11:00:** the best of five windows for the original rule: -544 in development and +2,192 from January 2025 to 16 December 2026. The chart shows +2,284 because it stops on 13 November.

![Candle momentum](../outputs/reports/studies/comparison/figures/gains_losses_candles.png)

**Verdict: not proven.** The original rule lost in development in every window. The 10:30-11:00 version is being followed on paper. Details: [candle study](../outputs/reports/studies/candles/summary.md).

## What was added on top

| Addition | What was tried | Result |
| --- | --- | --- |
| Market type | Trade only in certain conditions of volatility, trend, gap or volume | The best filter changed from one period to the next ([details](../outputs/reports/studies/win/regimes.md)) |
| Risk rules | Daily loss limits, stopping after losing trades, pausing after a bad stretch, stops that follow volatility | Nothing helped consistently ([details](../outputs/reports/studies/win/risk_rules.md)) |
| Ensembles | Several strategies at once | No ensemble made money in the test period ([details](../outputs/reports/studies/win/ensembles.md)) |
| Faster candles | The seven indicator strategies on 1-minute candles | Costs took everything: every baseline lost ([details](../outputs/reports/studies/win/summary.md)) |
| Other references | S&P 500, Brent and large stocks in place of the dollar | All weaker than the dollar ([details](../outputs/reports/studies/oil/comparison.md)) |
| Pairs | Mini against full index, PETR4 against PETR3, ITUB4 against BBDC4 | Costs took most or all of the gain ([details](../outputs/reports/studies/oil/comparison.md#pairs-with-two-legs)) |

## What this taught

- **The best settings of the past rarely stay best.** Eight of 11 winners made money on the years they were chosen from. Three did in the test period.
- **Winning often is not winning.** What matters is how large the losses are next to the gains.
- **Fewer trades help.** Fixed costs are small per trade and large per month.
- **Gains and losses are both large.** SMA 50/200 won about 770 a month and lost about 670 on average. The profit is the small difference between the two, so a small change in costs or in the market can erase it.
