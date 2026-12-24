# Nexus-Trade documentation

What was tested, what could be tested next, what is in the way, and what trading really costs. Written in December 2026.

| Page | What it answers |
| --- | --- |
| [Strategies](strategies.md) | Which rules were tested, how they trade, and how each one did |
| [Ideas](ideas.md) | What can be evaluated next: CDI mix, swing trading, gold, machine learning and others |
| [Bottlenecks](bottlenecks.md) | What limits the project and how to solve each problem |
| [Data sources](data-sources.md) | Where to get more market data, and what it costs |
| [Trading costs](trading-costs.md) | Fees, spread, margin and tax for the index, dollar, gold, stocks and ETFs |

To install and run the project, see the [main README](../README.md). Full results are in the [study pages](../outputs/reports/studies/comparison/summary.md).

## Where the project stands

- **No day-trade strategy is a reasonably safe profit yet.** Ten families of rules were tested on the mini index future (WIN), with about 12,000 combinations of settings.
- **Three versions of 20 made money in both periods:** SMA 50/200, the dollar gap and the first oil winner. None is proven: luck could explain all three.
- **Cash is hard to beat.** R$ 10,000 in CDI earned about R$ 127 a month in 2025-2026, before tax. The best single strategy made R$ 104.
- **Three frozen rules are being followed on new sessions** in the [paper-trading page](../outputs/reports/studies/paper/summary.md).
- **The two most useful next steps** are a proper study of a CDI-based mix, and WIN data from before 2022, which would give the first untouched test period in a long time.

## Words used in these pages

| Term | Meaning |
| --- | --- |
| WIN, WDO | Mini index future and mini dollar future on B3. One WIN point is worth R$ 0.20; one WDO point is worth R$ 10. |
| Development period | 2022 to 2024. Settings were chosen on these years, so good results here are expected. |
| Test period | January 2025 onwards. Not used to choose settings, but looked at many times since, so it is no longer a clean test. |
| Baseline, winner | The rule with its starting settings, and the best settings found on the development period. |
| 95% interval | The range of monthly results that the data cannot rule out. If it includes zero, the result may be luck. |
| Drawdown | The fall from the best point so far to the lowest point after it. |
| Sharpe | Average result divided by its variation, per year. Below 1 is weak. |
| CDI | Brazil's interbank rate, close to what cash earns. It was 13.65% a year on 22 December 2026 ([central bank, series 4389](https://api.bcb.gov.br/dados/serie/bcdata.sgs.4389/dados/ultimos/1?formato=json)). |
| Round trip | Opening and closing one position. |

Nothing here is investment or tax advice.
