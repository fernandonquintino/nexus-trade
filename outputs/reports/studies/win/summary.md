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

- **No default strategy has a demonstrable edge out of sample.** Joined walk-forward test folds 2023H1-2024H2 (5m, one contract, hypothetical): every baseline's 95% interval for the per-month result includes zero or lies below it (ORB: R$ -79 per month, [-136, -20]); the equal-weight ensemble of the seven is R$ -70 per month [-160, 23].
- **1-minute bars lose to costs**: every 1m baseline is negative in-sample, and their breakeven slippage is at most about 4 points per execution against 2.5 assumed; 1m is kept as a diagnostic only.
- **Selection by the plateau rule is the most consistent refinement**, not a proven one: re-selected on each training window it beats the baseline in 3 of 4 folds for SMA, EMA and Bollinger (SMA +R$ 175 per month [-194, 564]; EMA +232 [-53, 520]); every paired interval includes zero. SMA picks 50/200 in every fold (and its breakeven slippage is about 25 points), but the best SMA of each single year does not persist into the next.
- **Suspending a strategy after a losing trailing window** helps the trend followers' point estimates (SMA +166 [-101, 444], EMA +230 [-42, 497]) and is the only refinement whose interval excludes zero (ORB +59 [8, 108], while ORB itself stays negative).
- **Regime gates, session loss limits and volatility-scaled exits do not improve reliably**: the chosen feature, threshold or multiple changes from fold to fold, and in-sample gains (e.g. a R$ 50 session limit cutting SMA's loss by three quarters) do not carry over.
- **Trend and mean-reversion strategies are mirror images** (weekly correlations -0.4 to -0.6): combining them cancels gross P&L while costs add. The equal-weight ensemble of the per-window selections is the steadiest (R$ +7 per month [-55, 67], 3 of 4 folds positive, drawdown 6.6% of R$ 10,000), but tiny.

## Evidence profiles (5m)

No pass/fail: each column is one dimension of evidence; see the pages for intervals and sample sizes.

| Family | WF folds > 0 (baseline) | WF baseline / month [CI] | Best WF refinement: diff / month [CI] | DSR (frozen 5m, eff. N) | PBO (5m family) | Year-to-year rank corr. | Breakeven slippage (pts) | Net w/o top 5% days (frozen, dev) | Required capital (baseline, dev) | Seen holdout baseline / month [CI] |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| SMA | 2/4 | -129 [-482, 220] | SMA: selected: 175 [-194, 564] | 0.35 | 0.40 | -0.14 | 25.2 | -3,015 | 8,965 | - |
| EMA | 1/4 | -232 [-547, 83] | EMA: selected: 232 [-53, 520] | 0.01 | 0.53 | -0.08 | -2.0 | -6,770 | 11,327 | - |
| Donchian | 2/4 | -33 [-412, 345] | Donchian: gated: 57 [-223, 334] | 0.10 | 0.37 | -0.29 | 9.4 | -12,364 | 8,269 | - |
| Bollinger | 3/4 | 31 [-250, 304] | Bollinger: selected: 77 [-142, 290] | 0.12 | 0.21 | 0.30 | 8.1 | -11,458 | 3,560 | - |
| RSI | 1/4 | -25 [-211, 156] | RSI: selected: 12 [-178, 194] | 0.26 | 0.34 | -0.17 | 10.2 | -6,794 | 2,429 | - |
| ORB | 1/4 | -79 [-136, -20] | ORB: vol stop: 91 [-204, 389] | 0.01 | 0.09 | 0.08 | 2.9 | -1,743 | 2,760 | - |
| Gap | 2/4 | -24 [-62, 15] | Gap: vol stop: 153 [-35, 358] | 0.01 | 0.50 | 0.15 | 1.4 | -629 | 1,487 | - |

## Limitations

- Seen-holdout evaluation pending (notebook 06, after the freeze commit).

## Promising directions


## Reproducibility and computation

- Engine stage A: 699 configurations over 2022-01-01 to 2026-12-16 in 18 minutes with 4 worker processes (benchmark: 4, 8 and 12 workers equally fast, 4 uses the least memory).
- Notebooks 04 and 05 re-create every page here from the local cache (`NEXUS_MT5_OFFLINE=1`).
