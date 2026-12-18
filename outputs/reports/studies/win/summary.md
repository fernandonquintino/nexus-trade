# WIN strategy study: robustness evaluation

Mini Ibovespa futures (WIN$N), 1m and 5m bars, 2022-01-01 to 2026-12-16; one contract; costs as in the original study (B3 fees R$ 0.25 per contract and side, 2.5 points of slippage per execution). Synthetic data only in the tests; no price data in this repository.

Evidence labels used throughout: **development in-sample** (2022-2024, fitted and evaluated on the same data), **walk-forward out-of-sample** (2023H1-2024H2 test folds, everything fitted on earlier sessions only), **seen holdout** (2025-2026; its aggregates were viewed before the refinements were designed: not a clean test), **forward** (sessions after the freeze commit; none yet).

## Pages

- [Data and splits: representativeness of the periods](data_and_splits.md)
- [Statistics: intervals, Deflated Sharpe, PBO, stability, costs, concentration](statistics.md)
- [Regimes and gating](regimes.md)
- [Stop criteria and risk rules, with engine verification](risk_rules.md)
- [Ensembles and diversification](ensembles.md)
- [Walk-forward evaluation of every procedure](walk_forward.md)
- [Seen holdout 2025-2026 and executable runs](seen_holdout.md)
- [Capital requirements and taxes](capital_and_taxes.md)

## Findings

- **No default strategy has a demonstrable edge.** On 5m bars with one contract, every baseline's 95% interval for the per-month result includes zero or lies below it, in the walk-forward test folds (2023-2024) and in the seen holdout (2025-2026). The equal-weight ensemble of the seven loses R$ 70 per month [-160, 23] (walk-forward) and R$ 124 [-270, 26] (seen holdout). On 1-minute bars costs dominate: every baseline loses in development, and four of the seven would have needed R$ 12,000-39,000 of capital to keep trading.
- **SMA 50/200 on 5m bars (continuous, restarted at rolls) is the only configuration that is positive in every view, and it is not proven.** Development in-sample: R$ +101 per month (1.01% of R$ 10,000). Walk-forward: picked in every fold, R$ +46 [-132, 224]. Seen holdout: R$ +86 [-175, 363], R$ +57 after tax. Its breakeven slippage is about 25 points (10x the assumption). The Deflated Sharpe is 0.35 against about 8 effective 5m trials. Telling an edge this size from zero would take about 185 months of data.
- **Selection is close to a coin flip.** The probability of backtest overfitting across all 5m configurations is 0.45. The best SMA of each year does poorly in the others, and the yearly Sharpe ranking of a grid barely persists from one year to the next. Re-selecting on each training window beat the baseline in 3 of 4 development folds for SMA, EMA and Bollinger, but in only 1 (SMA) and 2 (EMA) of 4 folds in 2025-2026.
- **Mean reversion collapsed in 2025-2026; trend following roughly broke even.** Bollinger lost R$ 574 per month [-1,058, -71] and the gap reversal R$ 203 [-408, -83] in the seen holdout, after near-zero development results. Trend and mean-reversion strategies are mirror images (weekly correlation -0.4 to -0.6), so combining them cancels gross P&L and adds the costs: the half-and-half ensemble loses in every view.
- **No risk rule improved results consistently across periods.** Session loss limits look strong in-sample (a R$ 50 limit cuts the SMA baseline's loss by about three quarters) and are mixed out of sample. Suspension after a losing 20-60 session window helped the trend followers in 2023-2024 and hurt them in 2025-2026 (SMA -166, EMA -111). Its only stable effect is to switch off strategies that keep losing: ORB +64 [16, 113] and gap +197 [78, 402] in the seen holdout, while both stay slightly negative.
- **Regime gates and volatility-scaled stops show no stable benefit.** The chosen feature, bucket or multiple changes from fold to fold. Seen-holdout differences point both ways (e.g. RSI gate +283 [-17, 611], SMA gate -178 [-620, 262]), and only cells already known to lose pass the false-discovery control.
- **Taxes, capital and executability.** Tax takes about a quarter to a third of a winner's result: SMA 50/200 goes from R$ 101 to R$ 74 per month in development. Losers still pay: 1% IRRF on every profitable day, plus DARFs in profitable months. Unconstrained, most 5m configurations would have fitted in R$ 10,000. The executable runs refused entries for the EMA baseline from 2024-10-25, and the Bollinger baseline's account reached zero equity on 2026-03-23. Before tax, executable runs match the unconstrained runs exactly up to the first refused entry.

## Evidence profiles (5m)

No pass/fail: each column is one dimension of evidence; see the pages for intervals and sample sizes.

| Family | WF folds > 0 (baseline) | WF baseline / month [CI] | Best WF refinement: diff / month [CI] | DSR (frozen 5m, eff. N) | PBO (5m family) | Year-to-year rank corr. | Breakeven slippage (pts) | Net w/o top 5% days (frozen, dev) | Required capital (baseline, dev) | Seen holdout baseline / month [CI] |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| SMA | 2/4 | -129 [-482, 220] | SMA: selected: 175 [-194, 564] | 0.35 | 0.40 | -0.14 | 25.2 | -3,015 | 8,965 | 66 [-499, 607] |
| EMA | 1/4 | -232 [-547, 83] | EMA: selected: 232 [-53, 520] | 0.01 | 0.53 | -0.08 | -2.0 | -6,770 | 11,327 | -45 [-570, 497] |
| Donchian | 2/4 | -33 [-412, 345] | Donchian: gated: 57 [-223, 334] | 0.10 | 0.37 | -0.29 | 9.4 | -12,364 | 8,269 | 56 [-567, 649] |
| Bollinger | 3/4 | 31 [-250, 304] | Bollinger: selected: 77 [-142, 290] | 0.12 | 0.21 | 0.30 | 8.1 | -11,458 | 3,560 | -574 [-1,058, -71] |
| RSI | 1/4 | -25 [-211, 156] | RSI: selected: 12 [-178, 194] | 0.26 | 0.34 | -0.17 | 10.2 | -6,794 | 2,429 | -91 [-480, 270] |
| ORB | 1/4 | -79 [-136, -20] | ORB: vol stop: 91 [-204, 389] | 0.01 | 0.09 | 0.08 | 2.9 | -1,743 | 2,760 | -73 [-128, -19] |
| Gap | 2/4 | -24 [-62, 15] | Gap: vol stop: 153 [-35, 358] | 0.01 | 0.50 | 0.15 | 1.4 | -629 | 1,487 | -203 [-408, -83] |

## Limitations

- **The 2025-2026 holdout is not a clean test.** The baselines' and candidates' aggregates were seen before the refinements were designed. The only clean evidence left is the forward test from 2026-12-21. Researcher degrees of freedom: 47 procedures and 484 development trials, with rule families chosen after seeing results.
- **Costs:** 2.5 points of slippage per execution (measured on 2026-12-17 quotes) and the lowest B3 fee tier, applied to every year. OHLC bars only: a bar touching both the stop and the target counts as the stop. No order book, no partial fills.
- **Margin and portfolios:** margin is checked at entries only (no intraday margin calls). Netting several strategies in one account is not simulated, only diagnosed. The portfolio loss limit is not engine-verified; the session limits and gates are.
- **Taxes:** an estimate, not tax advice. The DARF R$ 10 rule was not checked verbatim. One intermediary is assumed, with no other day-trade income. The year-end IRRF refund is never counted as cash.
- **Statistics:** the intervals assume stationarity within each period. PBO assumes exchangeable blocks. The Deflated Sharpe depends on the spread of very different trials. Kolmogorov-Smirnov p-values ignore dependence between sessions.
- **Data:** one broker feed, continuous WIN$N. No 17:55 sessions appear in the 2025-2026 data, against 44% in development. Regime gates used one feature with terciles only.
- **Deferred:** machine-learning regimes, simulated netting, intraday unrealized-loss limits, MAE/MFE, and entry-time filters for strategies that only enter when flat (post hoc is only approximate for those).

## Promising directions

- **Forward-test only what is already frozen:** SMA 50/200 5m (continuous) and the baselines, on sessions from 2026-12-21. The power estimate says years, not months, will be needed: treat it as monitoring with a pre-written stop rule, not as confirmation.
- **Lower turnover rather than finer tuning.** The one robust trait of SMA 50/200 is a breakeven slippage far above costs. Slower signals (15m or 60m bars, daily trend filters) follow from that; multi-day holding would need overnight positions, which the engine does not support.
- **Validate across markets rather than more WIN years.** The same frozen rules on WDO (the dollar mini future) would add independent evidence faster than waiting for WIN data.
- **Explain the 2025-2026 mean-reversion failure** with longer-horizon trend and volatility descriptors, pre-registered before any new gate is fitted.
- **Measure real execution costs** (paper or live fills) before trusting any edge below about 5 points per execution.

## Reproducibility and computation

- Stage A: 699 configurations over 2022-01-01 to 2026-12-16 in 18 minutes with 4 worker processes. In the benchmark (12 configurations), 4, 8 and 12 workers were equally fast (about 31 s, against 66 s serially) and 4 used the least memory. This machine never had 25% of RAM free, so the planned rule could not apply.
- Development analysis: about 2 minutes (47 procedures, 2,000 bootstrap resamples each, fixed seed). Seen holdout: 126 engine runs for the executable versions, with 4 workers.
- Exactness checks: development-only runs equal the full-run slices (14 baselines). The post-hoc session rules, gate and suspension equal direct engine runs (8 checks). Executable runs before tax equal unconstrained runs up to the first refused entry. All differences are R$ 0.00.
- Freeze: `refinements.json` SHA-256 `719702e356c54c3c...`, commit da0e9a0; forward test from 2026-12-21. Everything runs from the local cache (`NEXUS_MT5_OFFLINE=1`): notebooks 04, 05, 06.
