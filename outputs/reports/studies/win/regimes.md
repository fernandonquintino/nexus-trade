# Regimes

Evidence label: heatmaps are **development in-sample (2022-2024)**, descriptive (terciles fitted on the whole development period); the gating rows are **walk-forward out-of-sample (joined test folds 2023H1-2024H2)** (terciles, buckets and the gate fitted on each training window only).

Actionable features are known before any order of the session can fill (earlier sessions, or the opening gap, which a 5m signal can only act on from the second bar). Retrospective features (the day's own range, trend and direction) are known at the close and are never used to gate: they show *which days* a strategy earns on.

| Feature | Meaning | Kind |
| --- | --- | --- |
| `vol20` | Average daily range, previous 20 sessions (% of price) | actionable |
| `trend20` | Intraday drift, previous 20 sessions (sum of close - open, in average ranges) | actionable |
| `range_expansion` | Previous session's range / 20-session average range | actionable |
| `gap` | Opening gap / 20-session average range (no value on contract rolls) | actionable |
| `volume20` | Average daily volume, previous 20 sessions | actionable |
| `short_session` | Session closes 17:55 (US daylight saving) vs 18:25 | actionable |
| `day_range` | The session's own range (% of price) | retrospective |
| `trend_day` | \|close - open\| / range of the session (1 = trend day, 0 = range day) | retrospective |
| `direction` | Sign of close - open of the session | retrospective |

Cells with fewer than 60 sessions with trades are hatched (insufficient). `*` marks cells significant after Benjamini-Hochberg at 10% across all 174 sufficient strategy x feature x bucket cells (HAC p-values).

### `vol20` (actionable)

Average daily range, previous 20 sessions (% of price)

![vol20](figures/regime_vol20.png)

### `trend20` (actionable)

Intraday drift, previous 20 sessions (sum of close - open, in average ranges)

![trend20](figures/regime_trend20.png)

### `range_expansion` (actionable)

Previous session's range / 20-session average range

![range_expansion](figures/regime_range_expansion.png)

### `gap` (actionable)

Opening gap / 20-session average range (no value on contract rolls)

![gap](figures/regime_gap.png)

### `volume20` (actionable)

Average daily volume, previous 20 sessions

![volume20](figures/regime_volume20.png)

### `short_session` (actionable)

Session closes 17:55 (US daylight saving) vs 18:25

![short_session](figures/regime_short_session.png)

### `day_range` (retrospective)

The session's own range (% of price)

![day_range](figures/regime_day_range.png)

### `trend_day` (retrospective)

|close - open| / range of the session (1 = trend day, 0 = range day)

![trend_day](figures/regime_trend_day.png)

### `direction` (retrospective)

Sign of close - open of the session

![direction](figures/regime_direction.png)

## Gating, walk-forward

| Procedure | Per month | 95% CI | % / month | Sharpe [95% CI] | Max DD % of 10k | After tax / month | Diff vs reference [CI] | Diff CI, block 5 / 21 | After-tax diff [CI] | Folds > 0 | Folds better |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| SMA: gated | -97 | [-302, 93] | -0.97% | -0.67 [-2.10, 0.66] | 61.4% | -124 | 32 [-251, 322] | [-250, 314] / [-267, 333] | 32 [-234, 339] | 2/4 | 2/4 |
| EMA: gated | -127 | [-383, 141] | -1.27% | -0.65 [-1.97, 0.73] | 68.5% | -156 | 105 [-84, 289] | [-63, 277] / [-79, 319] | 83 [-60, 308] | 2/4 | 1/4 |
| Donchian: gated | 24 | [-196, 243] | 0.24% | 0.14 [-1.10, 1.35] | 47.6% | -3 | 57 [-223, 334] | [-231, 349] / [-201, 297] | 46 [-133, 256] | 3/4 | 2/4 |
| Bollinger: gated | 2 | [-201, 196] | 0.02% | 0.01 [-1.34, 1.41] | 22.4% | -14 | -29 [-216, 162] | [-205, 141] / [-212, 131] | -34 [-165, 116] | 2/4 | 2/4 |
| RSI: gated | -18 | [-115, 77] | -0.18% | -0.25 [-1.55, 1.08] | 12.0% | -22 | 6 [-146, 178] | [-143, 181] / [-139, 148] | 6 [-101, 138] | 1/4 | 3/4 |
| ORB: gated | -79 | [-122, -35] | -0.79% | -2.43 [-3.77, -1.05] | 20.5% | -80 | -1 [-36, 33] | [-37, 34] / [-38, 35] | -1 [-40, 41] | 0/4 | 1/4 |
| Gap: gated | -3 | [-11, 4] | -0.03% | -0.46 [-1.55, 0.67] | 0.8% | -3 | 21 [-17, 57] | [-15, 56] / [-19, 61] | 21 [-14, 61] | 0/4 | 2/4 |

Gates chosen per fold (feature: enabled buckets):

| Family | 2023H1 | 2023H2 | 2024H1 | 2024H2 | Full development |
| --- | --- | --- | --- | --- | --- |
| SMA | vol20: low | vol20: low | volume20: low | vol20: mid | vol20: mid |
| EMA | vol20: low | vol20: low | vol20: low | range_expansion: low/mid | vol20: mid |
| Donchian | vol20: low | vol20: low | gap: high | trend20: mid | trend20: mid |
| Bollinger | vol20: high | range_expansion: mid/high | range_expansion: mid/high | range_expansion: mid/high | range_expansion: mid/high |
| RSI | vol20: mid/high | trend20: mid | vol20: high | vol20: high | gap: low |
| ORB | range_expansion: mid | volume20: high | short_session: 18:25 close | none | none |
| Gap | gap: mid | volume20: high | gap: mid | gap: mid | gap: mid |
