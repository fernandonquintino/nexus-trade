# Nexus-Trade

A project dedicated to trading strategy research, backtesting, statistical analysis, and quantitative modeling.

## Objective

Build a reliable environment for researching and evaluating trading strategies, starting with the Brazilian market (B3). Later phases may add statistical analysis and machine learning.

**Documentation:** [`docs/`](docs/README.md) explains the strategies tested, ideas to evaluate next, bottlenecks, data sources and trading costs, in plain language.

**Current state:** a small, transparent intraday backtesting framework for B3, driven from Jupyter notebooks. It holds one position at a time and is flat every night. The priority is correctness and transparency, not finding a profitable strategy.

- **Phase 1:** B3 cash equities, long-only (`01_basic_backtest.ipynb`).
- **MetaTrader 5 evaluation:** Clear's MT5 feed as a data source (`02_mt5_evaluation.ipynb`).
- **WIN futures:** day trade on the mini Ibovespa future, long and short, from Clear's MT5 data (`03_win_futures_backtest.ipynb`).
- **Reports and taxes:** one pipeline call (`run_experiment` + `write_report`) produces a Markdown report per strategy and parameter set, with results before and after day-trade income tax.
- **Strategy library and research:** seven day-trade strategies, stop-loss / take-profit / holding-time exits in the engine, parameter grids, a chronological development / holdout split and a study summary. See [Strategy library](#strategy-library) and [Research runner](#research-runner-and-evaluation-protocol).
- **Robustness study (WIN):** full-period engine runs stored once (`04_strategy_research.ipynb`), walk-forward evaluation of selection, regime gates, risk rules, volatility-scaled exits and ensembles with block-bootstrap intervals, Deflated Sharpe and PBO, capital requirements and taxes, a freeze before the seen holdout (`05_robustness_development.ipynb`, `06_seen_holdout.ipynb`). Results: [`outputs/reports/studies/win/summary.md`](outputs/reports/studies/win/summary.md). See [Robustness study](#robustness-study-win).

## Project structure

```text
nexus_trade/
├── docs/                     # strategies tested, ideas, bottlenecks, data sources, trading costs
├── data/historical/          # downloaded/imported market data (local cache, NOT committed)
├── notebooks/                # run in place; outputs stay local (stripped from commits)
│   ├── 01_basic_backtest.ipynb   # B3 stock day trade (long-only) + report
│   ├── 02_mt5_evaluation.ipynb   # MetaTrader 5 (Clear) data evaluation, needs a live terminal
│   ├── 03_win_futures_backtest.ipynb  # WIN mini-index day trade (long/short) + report
│   ├── 04_strategy_research.ipynb     # WIN study, stage A: every configuration, full period, stored
│   ├── 05_robustness_development.ipynb  # stages B-D: walk-forward, statistics, freeze (<= 2024)
│   └── 06_seen_holdout.ipynb          # stage E: hash-gated seen holdout, executable runs
├── outputs/reports/          # one Markdown report (+ PNG charts) per strategy run (committed)
│   ├── <SYMBOL>_<timeframe>/<strategy>_<params>.md, figures/<strategy>_<params>/*.png
│   └── studies/<study>/      # study pages, selection.json, refinements.json, figures/ (committed)
├── outputs/experiments/      # grid results and the run store (Parquet): local only
├── src/nexus_trade/
│   ├── market.py             # B3 facts, instrument specs (stocks, WIN), costs, tax rates; sources
│   ├── data.py               # Yahoo download + cache, CSV/Parquet import, validation, resampling
│   ├── mt5.py                # MetaTrader 5 loader, diagnostics, futures roll detection (read-only)
│   ├── strategies/           # one module per strategy, auto-registered
│   │   ├── registry.py       # contract, @register, report slugs, look-ahead check
│   │   ├── common.py         # segments/resets, crossover rule, rolling/EWM, Wilder RSI
│   │   ├── moving_average.py # SMA crossover
│   │   ├── ema_crossover.py  # EMA crossover
│   │   ├── donchian.py       # Donchian channel breakout
│   │   ├── bollinger.py      # Bollinger bands mean reversion
│   │   ├── rsi.py            # RSI mean reversion
│   │   ├── opening_range.py  # opening range breakout
│   │   ├── opening_gap.py    # opening gap reversal
│   │   ├── oil_divergence.py # Brent vs WIN before 09:59
│   │   ├── fair_value_gap.py # WIN vs the move implied by the dollar
│   │   └── candle_momentum.py # 3 positive candles, the latest beyond the 9 average, 50/200 trend
│   ├── backtest.py           # bar-by-bar execution engine (costs, sizing, session rules)
│   ├── metrics.py            # performance summary, daily performance, drawdown
│   ├── taxes.py              # day-trade income tax (TaxAccount: 20%, carryforward, IRRF, DARF)
│   ├── experiment.py         # Experiment -> run_experiment -> write_report pipeline
│   ├── research.py           # presets, grids, splits, run_grid, selection, run store (parallel)
│   ├── regimes.py            # daily market features, tercile buckets, volatility-scaled levels
│   ├── analysis.py           # bootstrap, DSR, PBO, FDR, post-hoc rules, capital, walk-forward
│   ├── robustness.py         # WIN robustness study: experiment sets, procedures, freeze
│   ├── robustness_report.py  # robustness pages (Markdown + PNG)
│   ├── paper.py              # paper-trading tracker: frozen plan, append-only records, page
│   ├── study_report.py       # Markdown study summary (comparison, heatmaps, stage 2)
│   ├── report_figures.py     # static PNG charts for reports (matplotlib)
│   └── visualization.py      # interactive Plotly charts and readable tables (notebooks)
├── tests/                    # pytest suite on deterministic synthetic data
├── pyproject.toml            # package metadata + pytest/ruff settings
└── requirements.txt          # pinned dependencies (includes the package itself, editable)
```

## Setup

Requires Python 3.13 (Windows commands shown; use `source .venv/bin/activate` on Linux/macOS).

```powershell
py -3.13 -m venv .venv
.venv\Scripts\Activate.ps1          # Git Bash: source .venv/Scripts/activate
python -m pip install --upgrade pip
pip install -r requirements.txt     # also installs src/nexus_trade in editable mode
nbstripout --install                # once per clone: strip notebook outputs from commits
pytest                              # should report all tests passing
```

**Notebook outputs never reach git.** Notebooks keep their outputs on your machine, but the charts embed provider price data, which may not be redistributed, and this repository is public. `.gitattributes` routes every `.ipynb` through the `nbstripout` git filter, so commits contain the notebooks without outputs. The filter is registered per clone by `nbstripout --install`. A test fails if it is missing.

**Always run Jupyter from the activated virtual environment.** Alternatively, select the `.venv` interpreter as the notebook kernel in VS Code/Cursor. Otherwise the generic `python3` kernel may start a global Python that doesn't have the project installed (`ModuleNotFoundError: nexus_trade`).

## Running your first backtest

1. Activate the venv and start JupyterLab: `jupyter lab`. Or open the notebook in VS Code/Cursor with the `.venv` kernel.
2. Open `notebooks/01_basic_backtest.ipynb` (stocks) or `03_win_futures_backtest.ipynb` (WIN).
3. Edit the `Experiment` in the configuration cell: symbol, dates, timeframe, strategy and parameters, capital, costs, session rules.
4. Run all cells. The notebook then:
   - loads (or reads cached) data and validates it;
   - runs the strategy and the backtest, and checks the run's internal consistency;
   - shows results before and after tax, the monthly evolution, and interactive charts;
   - writes the Markdown report.

To execute a notebook headlessly, in place:

```powershell
jupyter nbconvert --to notebook --execute --inplace notebooks/03_win_futures_backtest.ipynb
```

The same pipeline without a notebook:

```python
from nexus_trade import Experiment, run_experiment, write_report
exp = Experiment.win("2026-06-01", "2026-12-16", params={"short_window": 9, "long_window": 21,
                                                         "reset_each_session": True})
path = write_report(run_experiment(exp))   # outputs/reports/WIN_N_5m/moving_average_sw_9_lw_21_rs.md
```

`Experiment.stock("PETR4", start, end, ...)` is the stock preset. Every field can be overridden, and `exp.with_(slippage_ticks_per_side=1)` makes a variant.

## Strategy reports

`write_report` writes `outputs/reports/<SYMBOL>_<timeframe>/<slug>.md` plus its charts in `figures/<slug>/`. Characters in the symbol other than letters and digits become `_` (`WIN$N` gives `WIN_N`).

**File names.** The slug is the strategy's prefix followed by every parameter, in the function's order with defaults filled in. Numbers appear as `abbr_value`; booleans appear as a bare `abbr` only when True. Examples:
- `moving_average_sw_9_lw_21`: short_window 9, long_window 21.
- `moving_average_sw_9_lw_21_rs`: the same, plus reset_each_session.

Rerunning the same strategy and parameters overwrites the report; the period is written inside it.

**Contents:**
- **Header:** instrument, data source, timeframe, period, sessions, net P&L before and after tax, and the code version (git commit).
- **Strategy:** description and parameters.
- **Assumptions:** every execution, cost and tax assumption, marked verified, derived, assumed or user setting.
- **Data quality:** validation report, coverage, look-ahead check, contract rolls.
- **Results:** before tax (full metrics); after tax, with the monthly tax computation.
- **Monthly evolution:** trades, win rate, gross P&L, fees, slippage, net before and after tax, and equity.
- **Charts:**
  - equity before vs after tax;
  - drawdown;
  - daily P&L;
  - monthly P&L, before and after tax;
  - gains and losses per month: winning trades, losing trades and the net result;
  - cumulative costs;
  - trade-result distribution;
  - the session of the largest loss.

Reports contain results and chart images, never the raw price series, so they are committed.

## Historical market data

### Sources investigated (December 2026)

| Source | Intraday? | Access | Verdict |
|---|---|---|---|
| **Yahoo Finance (yfinance)** | Yes: 1m (~7 days per request, last 30 days), 2m-90m (last ~60 sessions), 60m (~730 sessions) | Free, no account; unofficial API, delayed, personal/research use | **Used for the demo** |
| B3 COTAHIST | No: daily only | Free | Not suitable for intraday |
| B3 UP2DATA / market data | Yes (incl. tick data) | Paid, licensed | Out of scope for now |
| Clear: MetaTrader 5 | Yes: 1m+ bars and ticks; depth depends on Clear's server | Clear account with MT5 enabled + terminal running on Windows; official `MetaTrader5` Python package | **Prototype loader (`load_mt5`), pending live validation:** see below |
| Clear: ProfitChart | Yes, depth depends on platform | Account + platform; manual export | Import exported files via CSV/Parquet |
| Local CSV / Parquet | Whatever you have | — | Supported (`load_file`) |

### Yahoo Finance: what to know

These points were verified against the live API on 2026-12-08/09 with PETR4.SA:

- **Short history.** 5m bars are only available for about the last 60 sessions. Every download is merged into a local Parquet cache (`data/historical/yahoo/<SYMBOL>_<interval>.parquet`), so history **accumulates** if you re-run regularly. The cache is only refreshed when recent sessions are missing, and the current (incomplete) session is never cached.
- **Session coverage.** Yahoo serves bars only from 10:00 to 17:00 (America/Sao_Paulo). B3 trading runs to 18:00 since **2026-11-03** (closing call 17:55-18:00), so **the last hour of every session since then is missing** in Yahoo data. Before that date, the closing-call bar (16:55) is usually missing. The data report flags all of this; the default `FLATTEN_TIME = "16:45"` keeps the simulation inside the covered window.
- **Missing and zero-volume bars.** Some bars are absent (mostly at the open) and some have zero volume. Missing bars are never filled. Zero-volume bars are removed, because no trade happened and their prices are not executable. Both are reported.
- **Prices.** Intraday prices are **not dividend-adjusted** ('Adj Close' equals 'Close'), which is what you want for tradable intraday prices. Yahoo may retroactively adjust history for splits; the cache warns if previously cached prices are revised. Positions never stay open overnight, so dividends do not affect trade P&L.
- **Terms.** Yahoo data is for personal/research use. It must not be redistributed, which is why `data/` is gitignored and notebook outputs are stripped from commits.

### Importing your own data (CSV/Parquet)

Use `Experiment(..., source="file", data_file="path/to/file.csv")` in a notebook, or call `load_file` directly:

```python
raw = load_file("data/historical/petr4_1m.csv",
                column_map={"Date": "timestamp", "Vol": "volume"})  # rename to the internal names
data, report = prepare_data(raw)
data = resample_ohlcv(data, "5m")   # optional: aggregate 1m bars to 5m within each session
```

Requirements: one row per bar, with a `timestamp` (bar **start** time) and `open, high, low, close, volume` columns. Naive timestamps are read as America/Sao_Paulo; timezone-aware ones are converted. Use unadjusted, tradable prices.

### MetaTrader 5 via Clear (evaluation, December 2026)

**Status:** validated against a live Clear terminal on 2026-12-17 (demo server, PETR4, 5m bars, 64 sessions from 2026-09-15 to 2026-12-16; `notebooks/02_mt5_evaluation.ipynb`). MT5 is a better intraday source than Yahoo, with one major caveat: **its prices are dividend-adjusted** (see the results below).

**How the integration works.** There is no web/REST API. The official `MetaTrader5` package (MetaQuotes; Windows-only wheels, including Python 3.13) talks over local IPC to an MT5 terminal that is installed, **running and logged in** on the same Windows machine. Without a terminal, `initialize()` fails with "IPC initialize failed, MetaTrader 5 x64 not found" (verified on this machine).

The package offers market data (bars, ticks, symbol specifications, order book) and trading functions (`order_send`, positions, history). `nexus_trade.mt5` uses only the data functions and never handles credentials.

**Clear specifics.** These come from search-engine snippets of Clear's pages and third-party sources; Clear's site refused automated access, so confirm them with Clear.

- MT5 is listed as free for real accounts; the demo account is reported at R$ 9.90/month.
- Servers, as shown by the installed Clear terminal: **ClearInvestimentos-CLEAR** (real) and **ClearInvestimentos-DEMO** (demo).
- The MT5 password is generated in the Clear area (*Minha Conta → Senhas → Senha MetaTrader 5*) once the platform is contracted.
- MT5 is commonly used at Clear for mini contracts (WIN/WDO) and robots. Check in the terminal (notebook 02 diagnostics) that cash-equity tickers such as PETR4 are available.

**Evaluation results (2026-12-17, demo server ClearInvestimentos-DEMO):**

| Check | Result |
|---|---|
| Connection | Works with a demo account; Python attaches to the logged-in terminal (build 6414). |
| Timestamps | Bar times are Brasilia time (last tick -3.0 h vs UTC): the `server_tz` default is right. Every Yahoo bar has an MT5 bar with the same timestamp. |
| Session coverage | 94.4 of 96 bars per session since 2026-11-03 (Yahoo: 82.6, missing 17:00-18:00); 82.4 of 84 before. There is no separate closing-call bar: the closing auction is inside the last bar (17:50, or 16:50 before 2026-11-03), whose close equals the official daily close. `prepare_data` therefore flags every MT5 session as ending early; that is expected, not missing data. |
| Volume | `real_volume` is shares traded and matches Yahoo bar by bar (median session ratio 1.03). MT5 also includes the opening and closing auction volume, which Yahoo lacks. One Yahoo bar (2026-12-16 13:50) shows 50.5M shares where MT5 shows 1.2M. |
| History depth | 535,841 1m bars and 107,928 5m bars, back to 2021-12-17 (5 years), versus 60 days of 5m bars at Yahoo. |
| Lot size | PETR4 volume min/step 100/100, 2 decimals. |
| **Prices** | **Dividend-adjusted, proportionally.** Since the latest ex-date (2026-12-08) closes match Yahoo exactly; before it every MT5 bar is 0.9713 x Yahoo, matching the R$ 1.21 dividend in Yahoo's dividend record. The cumulative factor (MT5 daily close / Yahoo unadjusted daily close) is 0.90 for Dec 2025, 0.68 for Dec 2023 and **0.32 for Dec 2021**. |
| Same backtest (MA 9/21, identical config) | Yahoo -13.8% (117 trades, max drawdown 14.9%); MT5 -9.2% (119 trades, max drawdown 10.1%). The data alone changes the result. |

**What the adjustment means.** Within a session the factor is constant, so intraday percentage returns and costs in bps are unaffected. Absolute prices are not the ones traded: older sessions get larger lot sizes for the same capital (about 3x in 2021), fixed BRL costs weigh differently, and prices rounded to 2 decimals have coarser steps (a 1-cent step is about 3x larger relative to a 2021 adjusted price). The scale also changes at every new ex-date: re-fetching overlapping bars triggers the cache's "revised prices" warning, but a load that does not overlap the cache can mix price bases silently. Delete `data/historical/mt5/` after an ex-date. The terminal lists PETR4M and PETR4Q next to PETR4, but neither has history; ask Clear whether an unadjusted series exists. Unadjusted prices could also be rebuilt by dividing by the daily factor against an official unadjusted daily close (e.g. B3 COTAHIST), though the rounding stays.

**Drawbacks:**

- Windows-only, and the desktop terminal must be running and logged in, so there is no cloud, Linux or CI usage.
- Dividend-adjusted prices (above).
- Results come from the demo server; the real server's feed was not compared.
- Data is for personal use only, with no redistribution.
- The same package can send real orders; this project keeps MT5 access read-only.

**One-time setup for the evaluation:**

1. Enable MT5 at Clear and generate the MT5 password.
2. Install the Clear MT5 terminal and log in with "Save password" ticked: a real account on **ClearInvestimentos-CLEAR** (with the MT5 password from Clear's site), a demo account on **ClearInvestimentos-DEMO**. A demo login on the real server fails with "Invalid account". A demo account is enough here: this project only reads market data.
3. Add PETR4 to Market Watch and set *Tools → Options → Charts → Max bars in chart* to *Unlimited*.
4. Run `notebooks/02_mt5_evaluation.ipynb` to repeat the evaluation for another ticker or period.

**Usage:** `Experiment.stock("PETR4", ..., source="mt5")` in notebook 01, or:

```python
from nexus_trade import load_mt5, mt5_diagnostics, prepare_data
print("\n".join(mt5_diagnostics("PETR4")))
raw = load_mt5("PETR4", "2026-09-15", "2026-12-16", timeframe="5m")
data, report = prepare_data(raw)
```

Loader behavior:

- Bars are merged into `data/historical/mt5/`, so backtests can be re-run offline without the terminal. The current session is excluded.
- `server_tz` (default America/Sao_Paulo, since B3 servers are expected to run on Brasilia time) states how bar times are read. Loads whose sessions appear shifted from the 10:00 open are refused, not cached, and the error suggests the fix.
- `volume="real"` (shares traded) is the default. The loader refuses data without real volume rather than silently using tick counts.

### WIN mini Ibovespa futures via Clear MT5

**Why WIN:** the goal is to evaluate day-trade strategies, and WIN is B3's most traded day-trade contract. It pays no dividends, so there is no dividend adjustment problem.

**Contract facts** (`nexus_trade.market`, each with its source):

| Item | Value | Status |
|---|---|---|
| Point value | R$ 0.20 per index point per contract | **Verified:** [B3 product page](https://b3.com.br/pt_br/produtos-e-servicos/negociacao/renda-variavel/futuro-mini-de-ibovespa.htm) and Clear's MT5 spec (WING27: tick 5, tick value R$ 1.00), 2026-12-17 |
| Tick / lot | 5 points (R$ 1.00) / 1 contract | **Verified:** same sources |
| Expiry | Even months, on the Wednesday closest to the 15th (WING27: 2027-02-17) | **Verified:** B3 page and the MT5 spec |
| Session | 09:00-18:25 | **Verified for 2026:** B3 circulars OC 005/2026-PRE and OC 055/2026-VNC. In 2022-2023 the session was 09:00-17:55 while US DST was in effect; this is derived from the bars, not from B3 documents. |
| B3 day-trade fee | R$ 0.25 per contract per side (lowest volume tiers) | **Derived:** R$ 1.97 tarifa única x contract factor 0.2 = R$ 0.39, minus the 35% day-trade reduction. Inputs come from the [B3 fee page](https://www.b3.com.br/pt_br/produtos-e-servicos/tarifas/listados-a-vista-e-derivativos/renda-variavel/tarifas-de-ibovespa-e-indice-brasil-50/futuros-e-estruturadas/); the steps follow its [calculation rules](https://www.b3.com.br/pt_br/produtos-e-servicos/tarifas/regras-de-calculo-para-derivativos-de-indices-moedas-commodities-e-divida-soberana/), whose formulas are images. The settlement fee applies only at expiry. |
| Clear brokerage | R$ 0.00 | **Unverified:** third-party reports only; Clear's pages refuse automated access. |
| Slippage | 2.5 points per side by default | **Estimated:** on 2026-12-17 the WING27 bid/ask spread was 1 tick (5 points) 95.4% of the time and at most 2 ticks 99.6% of the time (1.4M quotes). A market order pays about half a tick versus a traded open. Notebook 03 also runs 0-10 points. |
| Day-trade margin | R$ 155 per contract | **Assumption:** quoted at R$ 100 (Clear e-book, undated) to R$ 155 (B3 article). It depends on the broker. |

**Continuous series in Clear's terminal.** The suffixes were checked by comparing the series across the 2026-12-16 roll:

| Symbol | Contract switch | Adjustment |
|---|---|---|
| `WIN$N` | by liquidity | **none** (description "Sem Ajustes"); used by default |
| `WIN$D` | by liquidity | additive: earlier contracts shifted by the roll gap in points (+2,970 before 2026-12-16) |
| `WIN$` | by liquidity | proportional (x1.01825 before 2026-12-16) |
| `WIN@N`, `WIN@D`, `WIN@` | by expiry date | as above |

The terminal holds about 5 years of 1m and 5m bars, back to 2021-12-17 (693k 1m bars), with real volume in contracts. Individual contracts (`WING27`, ...) are also listed.

**Contract rolls.** `continuous_roll_sessions()` finds the sessions where `WIN$N` switches contract, by watching the `WIN$D - WIN$N` difference change. In 2026: Feb 18, Apr 15, Jun 17, Aug 12, Oct 14 and Dec 16. Positions are flat overnight, so trades never cross a roll. Indicators that carry over between sessions would see the jump, so the WIN notebook uses `reset_each_session=True`.

**Usage:**

```python
from nexus_trade import WIN, load_mt5, prepare_data
raw = load_mt5("WIN$N", "2026-06-01", "2026-12-16", timeframe="5m", schedule=WIN.schedule)
data, report = prepare_data(raw, schedule=WIN.schedule)
```

Then configure `BacktestConfig(instrument=WIN, contracts=1, costs=CostModel(0, 0, 0, per_unit=0.25, slippage_points=2.5), ...)`. Notebook 03 does all of this.

### Validation performed by `prepare_data`

Validation runs these steps and never fills or fabricates data:

1. Timezone normalization to America/Sao_Paulo and chronological sort.
2. Duplicates: exact duplicates are removed; conflicting duplicates raise an error.
3. Removal of rows with missing values, non-positive prices or negative volume, inconsistent OHLC, zero volume, or timestamps outside the official session.
4. Session identification and a per-session table: bars received vs expected, missing bars, and late starts or early ends versus the official schedule.

`check_coverage` then compares the requested period with the sessions actually available. It reports late starts, early ends and weekdays without data (B3 holidays or provider gaps).

## Strategy library

Seven deterministic strategies, all day trade (flat at the session close), all run by the same engine with the same costs. Defaults are starting points for research, **not settings validated as profitable on WIN**.

| Strategy (`name`) | Defaults | Entry | Baseline exit |
|---|---|---|---|
| SMA crossover (`moving_average_crossover`) | 9 / 21 bars | short SMA crosses the long SMA | opposite cross (reversal) |
| EMA crossover (`ema_crossover`) | 9 / 21 bars | short EMA crosses the long EMA | opposite cross (reversal) |
| Donchian breakout (`donchian_breakout`) | 20 bars, buffer 0 | close above / below the previous 20 bars' high / low | opposite breakout (reversal) |
| Bollinger reversion (`bollinger_reversion`) | 20 bars, 2 σ (ddof=0) | close crosses outside a band | close back at the middle band |
| RSI reversion (`rsi_reversion`) | Wilder 14, 30 / 70 | RSI returns inside a threshold | RSI reaches 50 |
| Opening range breakout (`opening_range_breakout`) | 15 min, buffer 0 | fresh close outside the opening range | 150-point stop / 150-point target |
| Opening gap reversal (`opening_gap_reversal`) | gap ≥ 300 points | fade the gap after the first bar | 150-point stop / 150-point target |
| Oil divergence (`oil_divergence`) | delta = Brent 24h change − WIN change today, beyond ±1.5 points at 09:59 | delta above +1.5: buy, below −1.5: sell (`against_oil` reverses it) | stop 0.15% of the index / target 1.5 x the stop / session close |
| Fair-value gap (`fair_value_gap`) | at 09:59, WIN's move since the previous close vs the move implied by the dollar, beyond 1 standard error | WIN below the implied value: buy; above: sell | stop 1% of the index / target equal to the stop / session close |
| Candle momentum (`candle_momentum`) | last 3 five-minute candles positive, the latest closing above the 9 average, 50 average above the 200 (SMA, EMA or WMA), entry from 10:00 to 11:00 inclusive | buy; the mirror image sells (`both_sides=False` buys only) | 400-point stop / 400-point target / session close |

Each strategy's module docstring and registered `description` (copied into its reports) give the exact rules. The main decisions:

- **Crossover equality rule.** The sign of short − long is tracked; a tie keeps the last nonzero sign, so only a real change of direction signals (+, 0, + gives nothing; +, 0, − gives one cross down). Until December 2026 a tie counted as "below"; `legacy_equality=True` reproduces that rule. On the WIN June-December 2026 run both rules give identical trades (−R$ 2,420.50).
- **Resets.** Indicators run across sessions by default. `reset_each_session=True` restarts them every session; `reset_on_roll=True` restarts them only when a continuous futures series changes contract. Rolls come from the broker (`WIN$N` vs `WIN$D`, cached in `data/historical/mt5/rolls_*.json`), never from price jumps; without roll data the option refuses to run. A cross needs both bars in the same segment.
- **Windows count bars, not minutes:** 9/21 on 5-minute bars is nominally 45/105 minutes.
- **Opening range:** built from the bars lying entirely inside the first `range_minutes` of the *official* session (from `prepare_data`'s `session_open` column, not the first bar present); sessions missing a range bar are skipped; a bar straddling the range end raises. Only a fresh breakout counts (the close must have been back inside the range).
- **Opening gap:** gap = first bar open − previous session's last traded close (not the settlement price). Decided at the first bar's close and filled at the next bar's open, never at the opening price itself. Skipped, with the reason in `gap_status`, when the previous session's data is incomplete, the session starts late, sessions are more than 4 days apart, or a contract roll lies in between (or roll data is missing).
- **Oil divergence:** needs the `oil_change` column from `nexus_trade.oil.add_oil_change`. Clear's terminal has no oil instrument, so Brent comes from HistData's free 1-minute BCO/USD files (put the zips in `data/historical/brent/histdata/`, git-ignored; their clock is London time minus 5 hours, not the documented EST). Some 24h moves are contract rolls. No demonstrable edge in the backtest (`07_oil_divergence.ipynb`, [summary](outputs/reports/studies/oil/summary.md)).
- **Fair-value gap:** needs the `fair_gap` column from `nexus_trade.fair_value.add_fair_gap` (drivers such as `WDO$N` from the terminal, plus their roll sessions). Positive in every year 2022-2026, but much weaker in the holdout and not proven ([comparison](outputs/reports/studies/oil/comparison.md)).
- **Candle momentum:** at most one entry per session, while flat. The averages run across sessions and, in the study, restart at each contract roll. Positive in the 2025-2026 holdout but with intervals that include zero; the winner of a 1,296-combination grid lost money there, and no average type was reliably better (`08_candle_momentum.ipynb`, [summary](outputs/reports/studies/candles/summary.md)).
- **All strategies compared:** one table and one chart scale for every WIN strategy, four more entry windows for the candle rule, and quick screens of alternatives (other markets, slower candles, machine learning, swing trading against the CDI rate). None is a reasonably safe profit yet (`09_strategy_comparison.ipynb`, [summary](outputs/reports/studies/comparison/summary.md)).
- **Paper trading:** SMA 50/200, the dollar gap and the candle rule at 10:30-11:00, frozen on 2026-12-23 and recorded on every later session ([page](outputs/reports/studies/paper/summary.md)). See [Paper trading](#paper-trading).
- **Mean reversion exits** use `exit_long` / `exit_short` columns: they only close a position of that direction and never reverse it.
- Deferred variants (not implemented): Donchian fresh-breakout-only, Bollinger re-entry inside the band, gap full-fill target, 15-minute ORB bars.

### Signal contract

A strategy returns, on the input index:

| Column | Meaning |
|---|---|
| `signal` (required) | `1` go long, `-1` go short (exit long on long-only instruments), `0` nothing |
| `target` (optional) | `1` long, `-1` short, `0` flat, NaN keep the position; replaces `signal` |
| `exit_long` / `exit_short` (optional, bool) | at this close, flatten a long / a short; takes priority over any entry on the same bar |
| anything else | indicators and diagnostics, drawn on charts when on the price scale |

The engine, not the strategy, tracks positions, fills and trade counts. Execution rules a strategy is defined with are registered with it (`execution=` in `@register`) and become `Experiment` defaults:

- `entries_only_when_flat`: a long/short target while a position is open is ignored (ORB, gap, Bollinger, RSI).
- `max_entries_per_session`: counts **filled** entries per session (ORB and gap: 1).
- `stop_loss_points`, `take_profit_points`, `max_holding_minutes`: see the risk exits below.

## Writing a new strategy

Each strategy is one module in `src/nexus_trade/strategies/`. Every module there is imported automatically. A strategy is a plain function that receives clean bars and returns signals, registered with `@register`:

```python
# src/nexus_trade/strategies/breakout.py
import pandas as pd

from nexus_trade.strategies.registry import register


@register(
    name="breakout",
    slug_prefix="breakout",
    description="Go long when the close breaks above the highest high of the last `window` "
                "bars; signal -1 below the lowest low.",
    abbreviations={"window": "w"},   # report file: breakout_w_12.md
)
def breakout(data, window=12):
    high = data["high"].rolling(window).max().shift(1)   # previous bars only
    low = data["low"].rolling(window).min().shift(1)
    signal = pd.Series(0, index=data.index)
    signal[data["close"] > high] = 1    # enter long
    signal[data["close"] < low] = -1    # exit long
    return pd.DataFrame({"upper": high, "lower": low, "signal": signal})
```

Rules:

- Return a DataFrame on the same index, containing a `signal` column with values `1` (go long), `-1` or `0` (nothing). On long-only instruments (stocks), `-1` means exit long. On instruments that allow shorts (WIN), `-1` means go short, reversing an open long. Other columns are treated as indicators and plotted on the price chart.
- To go flat without reversing on WIN, return a `target` column instead: `1` long, `-1` short, `0` flat, NaN keep the current position. The engine then ignores `signal`.
- The value at bar *t* may only use data up to the close of bar *t*.
- Do not handle orders, quantities, costs or capital; the engine does that.

- Give every parameter an abbreviation; registration fails otherwise, because report file names need them.
- Optional: `exit_long` / `exit_short` columns, `execution={...}` engine rules and `min_bars=lambda params, bar_minutes: ...` (bars a session needs for a first signal when indicators restart every session; the research runner skips configurations that cannot trade). Helpers for segments, crossovers, rolling windows and RSI are in `strategies/common.py`.

Use it with `Experiment(..., strategy="breakout", params={"window": 12})`. Every run calls `check_no_lookahead`, which re-runs the strategy on truncated histories and fails if past signals change when future bars are added.

## Backtesting and execution assumptions

- **One asset, at most one open position, market orders, no overnight positions.** Stocks: long-only, paid in full, no leverage. WIN: long or short, a fixed number of contracts backed by margin.
- **No look-ahead:** the signal of bar *t* is read at the close of *t*; the order fills at the **open of the next bar**. Bars before `start` only warm up indicators (no orders).
- **Entries** fill only if the next bar:
  - belongs to the same session;
  - directly follows the signal bar (no missing candle in between);
  - starts before `entry_cutoff` (default 16:30).

  Otherwise the order is cancelled and logged with the reason. Signals never carry over to the next session.
- **Exits** fill at the open of the next available bar of the same session.
- **Reversals** (WIN): a target opposite to the open position exits and enters at the same next-bar open (2N contracts traded, costs on all of them). If the entry is not allowed (cutoff, missing candle, margin, entry limit), the exit still happens. Repeating the current direction does nothing (no pyramiding).
- **Risk exits** (`None` = off, never zero), checked on every bar of an open position, the entry bar included:
  - **Holding time:** market exit at the open of the first bar starting at least `max_holding_minutes` after the entry fill (`max_holding`).
  - **Stop / target:** levels measured from the entry **fill** price, rounded to the tick away from the entry (wider stop, farther target). A bar opening beyond a level fills at that open: a stop pays the gap, a target gets the better price. Otherwise a touch of the bar's low/high fills at the level. Slippage applies to every execution, risk exits included.
  - **Both levels inside one bar:** OHLC cannot tell which came first; the stop is assumed (worst case) and the trade is flagged `ambiguous_exit`. Reports count these bars.
  - Order per bar: pending order at the open, holding-time exit, session flatten, intrabar stop/target, mark to market, decision for the next bar.
- **Mandatory liquidation:** open positions are sold at the open of the first bar at or after `flatten_time` (default 16:45). This rule is fixed in advance and does not depend on hindsight.
- **Session times relative to the close:** `entry_cutoff_before_close` / `flatten_before_close` (minutes) replace the fixed clock times with times measured from each session's official close (`session_close` column from `prepare_data`). `Experiment.win` uses 55 / 25: 17:30 / 18:00 on today's 18:25 close and 17:00 / 17:30 on the 17:55 close of the 2022-2023 US summers. With fixed 17:30 / 18:00 times those 327 summer sessions (44% of 2022-2024) would have no bar at the flatten time and would never be traded.
- **Incomplete sessions:** a session is traded only if its data contains a bar at or after `flatten_time`, so a liquidation price exists. Holding a position at the end of a session is treated as an engine error.
- **Sizing:**
  - The quantity is the largest multiple of `lot_size` whose cost, including fees and slippage, fits in `capital_allocation` × cash, estimated at the signal bar's close.
  - At the fill, the quantity is reduced if the actual cost exceeds the available cash, or the order is cancelled if not even one lot fits.
  - Cash never goes negative.
  - WIN: `contracts` per trade (default 1), reduced to what `margin_per_unit` × contracts allows within `capital_allocation` × equity, or cancelled.
- **Costs**, charged on entry and exit:
  - fixed BRL per order;
  - proportional bps of traded value (stocks);
  - BRL per share or contract (`per_unit`, WIN fees);
  - slippage against you (buy above / sell below the bar open): in bps (stocks) or in points (`slippage_points`, WIN).
- **Accounting:**
  - Stocks: equity = cash + quantity × close, marked to market at each bar close.
  - WIN: cash moves only by realized P&L and fees (no notional changes hands). Equity = cash + direction × contracts × (close − entry) × R$ 0.20.
  - Gross P&L is computed at raw bar-open prices.
  - Net P&L = gross − fees − slippage.
  - All results are **before income tax**.

### Cost parameters: verified vs illustrative

| Parameter | Default | Status |
|---|---|---|
| `proportional_bps` | 2.3 | **Verified:** B3 cash-equity day-trade fees, lowest volume tier (0.00500% negotiation + 0.01800% CCP = 0.0230% per side, taxes included). Source: [B3 fee page](https://www.b3.com.br/pt_br/produtos-e-servicos/tarifas/listados-a-vista-e-derivativos/renda-variavel/tarifas-de-acoes-e-fundos-de-investimento/a-vista/), accessed 2026-12-08 (the page shows no effective date). Higher tiers go down to 0.0115%. |
| `fixed_per_order` | 0.00 | **Unverified:** third-party 2026 reviews report zero brokerage at Clear for self-directed electronic stock orders. Clear's own cost page could not be read automatically (HTTP 403). Check it before trading. |
| `slippage_bps` | 2.0 | **Illustrative assumption**, not measured. |
| `lot_size` | 100 | **Verified:** standard B3 lot for most stocks, including PETR4. Odd lots (1-99) trade in the separate fractional market (ticker suffix `F`); `lot_size=1` only approximates it. |
| Session hours | 10:00-17:00 while US DST is in effect, else 10:00-18:00 | **Verified for 2026:** [B3 trading hours](https://www.b3.com.br/pt_br/solucoes/plataformas/puma-trading-system/para-participantes-e-traders/horario-de-negociacao/acoes/) (10:00-17:55 + closing call to 18:00 since 2026-11-03). Earlier years differ; pass a custom schedule to `prepare_data` if needed. |

### Clear costs for WIN (Clear's cost table)

| Cost | Value | In the model |
|---|---|---|
| Clear brokerage | zero | `brokerage_per_side = 0.00` |
| B3 fees | R$ 0.50 per contract, round trip | `exchange_fee_per_side = 0.25` |
| Income tax | 20% of the monthly net taxable profit | `taxes.day_trade_taxes`, after the backtest |
| IRRF (withheld at source) | 1%, credited against the tax due | same |
| Clear forced close (zeragem compulsória) | R$ 20.00 per contract + taxes | optional: `forced_close_fee_per_unit=20.0` with `broker_close_time`; off by default |
| Spread / slippage | variable | `slippage_ticks_per_side`, default 0.5 tick (estimated from the WING27 spread) |

**Forced close.** By default the strategy closes its own positions at `flatten_time`, before Clear's cut-off, so no fee applies. If you set `broker_close_time` and `flatten_time` is at or after it, the engine treats each end-of-day exit as Clear's forced close: the exit reason becomes `broker_forced_close` and the fee is charged. The taxes on the fee are not modelled.

### Income tax (day trade, individuals)

Results are reported **before tax first, then after tax**. `nexus_trade.taxes` applies the rules of IN RFB 1.585/2015 month by month:

- **Rate:** 20% of the monthly net day-trade result after fees and slippage.
- **Losses:** carried forward indefinitely; they offset only future day-trade gains.
- **IRRF:** 1% of each session's positive net result is withheld at source and credited against the month's tax. An unused credit offsets later months **within the same calendar year** (art. 65 §8); a balance left in December is refunded through the annual return (§9): it becomes a refund receivable, never carried into the next year and never counted as cash.
- **Small amounts:** a DARF below R$ 10.00 is not paid that month; it carries over to the next DARF (Lei 9.430/1996, art. 68; not checked verbatim).
- **Cash timing:** IRRF leaves cash at the end of the profitable session; the DARF on its due date, the last business day of the following month (the last session of that month in the data).
- **Views:** *economic* after-tax = pre-tax − tax accrued (the IRRF is a prepayment); *cash* after-tax also leaves out the refund receivable and DARFs due after the period. Capital requirements always use the cash view.
- **One implementation:** a stateful `TaxAccount` (`session_end`, `month_end`, `pay_due`) drives the monthly table, portfolios (one taxpayer: taxes on the combined result) and, with `taxes_in_cash=True`, the engine itself, which then pays IRRF and DARF from cash before later margin checks.
- **Not modelled:** the R$ 1.00 IRRF dispensation, and other day-trade results in the same month (other assets or brokers).

The output is an estimate, not tax advice.

## Research runner and evaluation protocol

`nexus_trade.research` runs many configurations on data loaded once, records every attempt and writes `outputs/experiments/<study>/<split>/results.csv` and `runs.jsonl` (local, not committed). `notebooks/04_strategy_research.ipynb` is the full study; the building blocks:

```python
from nexus_trade import Experiment
from nexus_trade.research import (baseline_experiments, chronological_splits, comparison_table,
    experiments_for, load_study_data, run_grid, sma_full_grid, sma_quick_grid, risk_grid,
    slippage_grid)

d = load_study_data("WIN$N", "2021-12-01", "2026-12-16", "5m")   # bars + contract rolls
dev = chronological_splits(d.data)["development"]                 # 2022-2024
frames = {"5m": d.data[d.data["session"] <= dev.end]}
base = Experiment.win(str(dev.start), str(dev.end))

one = run_grid([base], frames, dev)                                               # one backtest
quick = run_grid(experiments_for(base, "moving_average_crossover", sma_quick_grid()), frames, dev)
full = run_grid(experiments_for(base, "moving_average_crossover", sma_full_grid()), frames, dev)
comparison = run_grid(baseline_experiments(base), frames, dev)                    # 7 strategies
comparison_table(comparison.results, sort_by="sharpe")                            # sortable
stage2 = run_grid(risk_grid(base) + slippage_grid(base), frames, dev)             # selected runs
```

- **Presets:** `SMA_QUICK_PAIRS` (12 pairs), `sma_full_grid()` (87 pairs × 2 reset modes = 174; × 2 bar sizes = 348 candidates), `strategy_presets()` (bounded grids per strategy), `risk_grid` (stop × target, 7 × 7), `holding_grid`, `slippage_grid` (0, 5, 10, 20 points). The full product of every parameter of every strategy is never run.
- **Statuses:** `ok`, `ok_no_trades` (valid, zero trades), `skipped` (cannot trade in this data: e.g. a session-reset 50/200 SMA on 5-minute bars needs 202 bars before the entry cutoff, sessions have at most 102), `invalid` (rejected parameters), `failed` (error text kept; `raise_errors=True` re-raises), `duplicate`. One bad configuration never stops the others.
- **Identity:** `run_id` is a hash of every setting (parameters resolved, split included): the same configuration always gets the same id.
- **Splits:** `chronological_splits` uses development 2022-2024 and holdout 2025 to the latest session when the data covers them, otherwise 60/40 of the sessions in order. There is no separate validation period: nothing is chosen after the selection is frozen, so a third period would add no protection and would halve the out-of-sample data. Indicators may warm up on bars before a split; positions, cash and counters start fresh inside it, so no trade or P&L crosses a boundary.
- **Selection:** `select_candidates(results, SelectionRule(...))` keeps runs with enough trades and ranks them by the median of a stated metric over the configuration and its grid neighbours (plateaus over isolated peaks). `freeze_selection` writes the choice, with the number of trials, before any later period is evaluated.
- **Holdout:** `evaluate_frozen(selection.json, data, split)` runs only the frozen configurations; it refuses the development split and a missing file. Use the holdout once.
- **Periods of different length:** compare `period_comparison(dev_results, holdout_results)`: trades, net P&L and return **per month** (21 sessions), annualized return, Sharpe, profitable months and drawdown %, side by side. Totals grow with the period's length and are left out.
- **Data:** a logged-in MT5 terminal for the first load (WIN$N 1m/5m and daily WIN$N/WIN$D for rolls; Clear's server provides about five years); later runs use the local cache. Set `NEXUS_MT5_OFFLINE=1` to never contact the terminal (`mt5.initialize()` would otherwise start a closed terminal, which may log in with saved credentials).
- **Walk-forward:** built for the WIN robustness study (below).

Heatmaps and rankings are diagnostics. With hundreds of trials some configurations look good by chance; the study summary states the number of trials.

## Robustness study (WIN)

The first WIN study let the engine refuse entries once equity fell below the R$ 155 margin, so 251 of 662 runs stopped trading after losing R$ 10,000 and their per-month figures measured how fast the money ran out. The robustness study separates the two questions:

- **Hypothetical (unconstrained):** `Experiment(enforce_margin=False)` trades the requested contracts whatever the equity (equity may go negative). Positions are flat overnight and signals depend on prices only, so **sessions are independent**: one full-period run per configuration (`research.run_store`, parallel, resumable) gives exact per-session, per-trade and per-bar tables, and any period, fold, session-level rule or portfolio is arithmetic on them (`analysis`). Exactness is checked against direct engine runs (notebook 04: development-only runs; notebook 05: session loss limits, consecutive losses, gates and suspensions, within R$ 0.01 per session).
- **Executable with R$ 10,000:** engine runs with the margin check on and taxes in the cash flow (`taxes_in_cash=True`), for the reported set only (notebook 06).
- **Capital:** equity exhausted (at the bars' adverse extremes), first entry short of margin, required capital (every entry funded, equity always positive) and maximum drawdown are reported separately.

Engine additions: `enforce_margin`, `daily_loss_limit` and `max_consecutive_losses` (checked when an entry would fill, counting exits at the same open; a reversal that triggers the limit becomes a plain exit), per-entry `stop_points` / `target_points` signal columns (NaN = config, infinity = none), `taxes_in_cash`, and `equity_low` / `cum_taxes` in the portfolio. Fields added after the first frozen selection are left out of run ids while at their defaults, so earlier ids stay valid.

Protocol:

1. **Stage A** (notebook 04): every configuration of the study, 2022-01-01 to 2026-12-16, stored in `outputs/experiments/win/store/` (local).
2. **Stages B-D** (notebook 05): loaders read up to 2024-12-31 only (`until=`). Walk-forward with expanding training windows and test folds 2023H1, 2023H2, 2024H1, 2024H2; selection (the plateau rule, minimum activity as trades per month), tercile edges, regime gates, rule thresholds, the volatility-stop choice and ensemble weights are all fitted on each training window. Statistics: stationary block bootstrap (automatic block length and 1/5/10/21-day sensitivity), paired intervals for every refinement vs its baseline (after tax: month blocks with taxes recomputed per path), Newey-West, Deflated Sharpe with raw and effective trial counts, PBO by CSCV, Benjamini-Hochberg, power. The procedures are then refit on all of development and frozen in `refinements.json`.
3. **Freeze:** commit `refinements.json` with the development pages.
4. **Stage E** (notebook 06): refuses to run unless `refinements.json` is committed unchanged; evaluates the frozen refinements on 2025-2026, a **seen holdout** (its baseline aggregates were viewed before the refinements were designed: not a clean test), continues the walk-forward through 2026, and runs the executable versions. The forward test starts at the first session after the freeze commit.

No pass/fail: each strategy gets an evidence profile (walk-forward folds, intervals, Deflated Sharpe, PBO, stability, breakeven slippage, concentration, required capital, seen holdout).

## Paper trading

`nexus_trade.paper` follows frozen strategies on sessions that did not exist when they were chosen: the only clean test left, since 2025-2026 has been looked at many times.

```powershell
python -m nexus_trade.paper          # record new sessions and rewrite the page
python -m nexus_trade.paper status   # rewrite the page from the records only
```

- **Before running it,** open MetaTrader 5 and log in. The tracker never starts the terminal and only reads market data: no order is ever sent. Without the terminal it uses stored data.
- **How often:** once a week is enough. Missed sessions are filled in, and a session is available from the next day.
- **`plan.json`** holds the rules, the stop limits, the review date and the range expected from past results. It is written once. If it is edited, the tracker refuses to run.
- **`sessions.csv` and `trades.csv`** are append-only and hold results without prices. If a recorded session no longer reproduces (revised data or changed code), the record is kept and a warning is printed.
- **Gains and losses chart:** per month by default; `--by week`, `quarter`, `half` or `year` groups it another way.
- **Trades with entry, stop, target and exit prices** are in `outputs/paper/trades_with_prices.csv`, on your machine only.
- **Short sessions** (under 97% of the expected candles) wait until three later sessions exist, then are recorded with a note.
- **Stop limit:** the fall that a strategy repeating its past would reach within a year 1 time in 10.

## Performance metrics

`summarize` reports:

- **Financial:** initial and final capital, gross and net P&L, fees, slippage, total and annualized return, net P&L and return per month (21 sessions, to compare periods of different length), average daily return. For WIN (fixed contracts) the annualized return is the total return scaled to a year, not compounded.
- **Trading:** sessions, completed trades, trades per month, executions (filled orders), long and short trades and P&L, winners and losers, win rate (breakeven trades are neither), average and largest win and loss, expectancy (net per trade), payoff ratio, profit factor, average holding time, exits by reason, ambiguous stop/target bars.
- **Risk:** maximum drawdown (BRL and %, on bar-close equity), annualized Sharpe and Sortino ratios on daily returns, Calmar ratio, profitable months, profitable trading days, time in market.

Daily returns include every session with data in the period, with or without trades; days without data are not filled. Sharpe and Sortino are annualized with √252 and need at least 20 daily returns; the risk-free rate and the Sortino target default to 0%. Calmar = annualized return / maximum drawdown (%). Returns on WIN are relative to the chosen capital for one contract: a sizing convention, not a margin simulation. Because WIN trades a fixed number of contracts whatever the equity, its Sharpe and Sortino use each day's P&L over the **initial** capital; percent returns on current equity would weigh the same R$ result more after losses, so a losing run could show a positive Sharpe. Stocks (sized from current cash) use percent returns on equity. `compact_metrics` gives the same numbers as one dict for comparison tables.

`gains_losses(trades, sessions, by="month")` adds up winning and losing trades separately per week, month, quarter, half-year or year, or by any function from a date to a label; `report_figures.gains_losses_chart` draws it.

Undefined metrics (no trades, no losing trades, too few observations) are shown as `n/a` with a note, never as zero. A profit factor with no losses is shown as ∞.

## Tests

```powershell
pytest
ruff check .
```

The suite uses deterministic **synthetic** data with hand-computed expectations. It covers:

- profitable and losing trades, capital accounting, fees, slippage and lot sizing;
- next-bar execution (no look-ahead), the strategy causality check, intraday liquidation and the entry cutoff;
- insufficient capital, incomplete sessions and missing candles, signals not carried overnight, the warm-up period, and runs with no trades;
- drawdown calculation, undefined metrics, and data validation and import;
- the MetaTrader 5 loader against a fake terminal: timestamp conventions, real vs tick volume, caching and offline fallback, refusal of shifted data, diagnostics privacy, and the Yahoo/MT5 comparison;
- WIN futures: point value, per-contract fees, slippage in points, short trades, reversals, margin limits (including a reversal without margin, which still exits), cash and equity reconciliation on random long/short trading, per-session indicator reset, the WIN schedule, and roll detection;
- the strategy registry and report slugs, monthly taxes (hand-computed: loss carryforward, IRRF credit, DARF minimum), after-tax equity, Clear's forced-close fee, the WIN cost preset, a full report written from a synthetic file, and the nbstripout filter;
- the strategy library: crossover equality sequences under both rules, same-segment and roll resets, EMA restart, Donchian excluding the current bar, Bollinger population bands and zero variance, Wilder RSI against the classic worked example and its edge cases, the opening range (frozen, masked while forming, fresh breakouts, incomplete ranges, straddling bars), the opening gap (direction, threshold, next-bar execution, every skip reason), and causality plus an engine run for every registered strategy;
- engine rules: 150-point round trips (R$ 30 gross, R$ 29.50 net, R$ 27.50 with 5 points of slippage per side, long and short, losses), hold vs flat, legacy `signal=0`, 2N reversals, no pyramiding, exit priority, entries only when flat, filled-entry limits, tick rounding, stops, targets, ambiguous bars, gaps through levels, holding time;
- the research runner: 87 / 174 / 348 enumeration, every run status, deterministic ids, split isolation, splits, frozen selection guards, heatmap masking, Sortino / Calmar / payoff and zero-trade metrics;
- capital and session rules: trading with the margin check off (negative equity), session loss limit (including a reversal that triggers it) and consecutive losses, per-entry stop columns, taxes paid from cash blocking a later entry;
- taxes: year-end IRRF refund and the same-year credit limit, DARF on the last session of the next month, carried vs zero starting balances, combined vs per-account taxation (standalone never lower, on random paths), the economic tax equal to the monthly table;
- robustness analysis: post-hoc session limits equal to engine runs on crossover, entries-only-when-flat and stop/target strategies; gating equal to a masked engine run; paired bootstrap (zero for identical series, exact for a known shift); Politis-White block length; Deflated Sharpe, PBO, effective trials and Benjamini-Hochberg on known cases; breakeven slippage units; capital quantities on a hand-built path and a portfolio minimum above the sum of member minima; regime features and terciles unaffected by later sessions; volatility-scaled levels; walk-forward fits that never read test sessions; suspension and period limits; the run store (slices equal direct runs, `until=` guard, resumable).

## Known limitations

- Execution is simulated on OHLC bars at bar opens. There is no order book, no partial fills, no queue position and no market impact beyond the slippage parameter.
- Yahoo intraday data:
  - is unofficial and delayed;
  - covers only a short history (accumulated locally through the cache);
  - is missing the last session hour since 2026-11-03;
  - has occasional missing or zero-volume bars.
- MetaTrader 5 data was validated on Clear's demo server only. Stock prices there are dividend-adjusted (see above); WIN$N is unadjusted.
- WIN: fees use the lowest B3 volume tiers; margin is an assumption; Clear's automatic close-out times and order-book depth are not modelled.
- No B3 holiday calendar: weekdays without data are reported, not classified. Exceptional sessions (e.g. Ash Wednesday's late opening) are not modelled; they show up as late starts in the data report.
- The B3 session-hours rule is verified for 2026; older data may follow other schedules.
- By default indicators span session boundaries, including the overnight gap and, for Yahoo, the missing last hour. `reset_each_session=True` restarts them every session; `reset_on_roll=True` restarts them at contract rolls only (needs roll data from the MT5 terminal or its cache).
- Stops and targets on OHLC bars: when both are inside one bar the stop is assumed; intrabar paths are unknown. Half-tick slippage (the 2.5-point default) puts fill prices between ticks: it is an expected cost, not a price that can trade.
- The WIN spread and slippage default comes from quotes on 2026-12-17; earlier years may have been different. B3 fees are the current lowest tier, applied to all years.
- Fees use the lowest B3 tier and ignore monthly volume discounts. Platform fees are not modelled; taxes are estimated after the backtest, or paid from cash during the run with `taxes_in_cash=True` (see above).
- Margin calls while a position is open are not modelled (the margin is checked at entries only); a single account netting several strategies' positions is not simulated (separate books only).
- A single asset at a time. Stock short selling, other futures (e.g. WDO), multiple assets, optimizers beyond bounded grids and live trading are out of scope.
