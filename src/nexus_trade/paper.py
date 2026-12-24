"""Paper-trading tracker: frozen strategies recorded on sessions that did not exist when frozen.

    python -m nexus_trade.paper            # record new sessions and rewrite the page
    python -m nexus_trade.paper status     # rewrite the page from the records only
    python -m nexus_trade.paper --by quarter   # group the gains and losses chart by quarter

* ``plan.json`` fixes the strategies, the first session that counts, each drawdown limit, the
  review date and the range expected from past results. It is written once (``freeze_plan``).
  Every recorded session carries the plan's hash, so an edited plan is refused.
* ``sessions.csv`` / ``trades.csv`` are append-only. Each update recomputes every session: if a
  recorded one now gives a different result (revised data, changed code), the record is kept and
  the difference is reported.
* Completed sessions only, simulated by the backtest engine with its usual fills and costs. No
  order is ever sent, and a closed MetaTrader terminal is never started.

The committed files hold results only. Trade prices go to the git-ignored ``outputs/paper/``.
"""

import argparse
import hashlib
import json
import os
import subprocess
from dataclasses import dataclass, field
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

from nexus_trade import analysis as an
from nexus_trade.backtest import run_backtest
from nexus_trade.data import PROJECT_ROOT, _today
from nexus_trade.experiment import Experiment, _table
from nexus_trade.fair_value import add_fair_gap, known_closes
from nexus_trade.market import WIN
from nexus_trade.metrics import PERIODS, SESSIONS_PER_MONTH, gains_losses
from nexus_trade.research import (
    experiment_from_record,
    experiment_record,
    experiment_signals,
    load_study_data,
)

PAPER_DIR = PROJECT_ROOT / "outputs" / "reports" / "studies" / "paper"
PRICES_DIR = PROJECT_ROOT / "outputs" / "paper"  # git-ignored: contains traded prices
DATA_START = date(2026, 8, 1)  # warm-up: about 100 sessions before the first tracked one
REVIEW_SESSIONS = 252
FALSE_STOP = 0.10  # chance that a strategy repeating its past is stopped before the review
MIN_SESSIONS_FOR_INTERVAL = 60
COMPLETE_SHARE = 0.97  # of the session's bars; shorter ones are real only on special days
WAIT_SESSIONS = 3  # a short session is recorded as it is once this many later ones exist
ALL = "All together"
SESSION_COLUMNS = ["session", "strategy", "trades", "gross", "fees", "slippage", "net", "note",
                   "plan"]
TRADE_COLUMNS = ["session", "strategy", "direction", "entry_time", "exit_time", "exit_reason",
                 "gross", "fees", "slippage", "net"]

_CONTINUOUS = {"reset_each_session": False, "reset_on_roll": True}
STRATEGIES = {
    "SMA 50/200": dict(
        strategy="moving_average_crossover", timeframe="5m",
        params={"short_window": 50, "long_window": 200, **_CONTINUOUS},
        rule="5-minute candles. Buy when the 50 average crosses above the 200, sell when it "
             "crosses below. No stop or target: hold until the opposite cross or 25 minutes "
             "before the close."),
    "Dollar gap": dict(
        strategy="fair_value_gap", timeframe="1m",
        params={"min_gap": 1.0, "stop_pct": 1.0, "payoff": 1.0},
        rule="Once a day at 09:59. Buy when WIN is more than one typical error below the move "
             "implied by the dollar, sell when it is above. Stop and target are both 1% of the "
             "index."),
    "Candles 10:30-11:00": dict(
        strategy="candle_momentum", timeframe="5m",
        params={"window_start": 1030, "window_end": 1100, "reset_on_roll": True},
        rule="5-minute candles, one entry a day between 10:30 and 11:00. Buy after 3 positive "
             "candles with the latest above the 9 average and the 50 average above the 200. "
             "Sell on the mirror image. Stop and target are both 400 points."),
}


# --------------------------------------------------------------------------- market data


@dataclass
class Inputs:
    data: dict[str, pd.DataFrame]  # timeframe -> WIN bars ("1m" with the fair_gap column)
    problems: dict[date, str]  # sessions whose data looks incomplete
    notes: list[str] = field(default_factory=list)

    @property
    def sessions(self) -> list[date]:
        return sorted(set(self.data["5m"]["session"]) | set(self.data["1m"]["session"]))


def terminal_running() -> bool:
    """True if a MetaTrader 5 terminal process exists (``initialize`` would start one)."""
    try:
        out = subprocess.run(["tasklist", "/FI", "IMAGENAME eq terminal64.exe", "/NH"],
                             capture_output=True, text=True, check=False).stdout
    except OSError:
        return False
    return "terminal64.exe" in out.lower()


def data_problems(frames: dict[str, pd.DataFrame]) -> dict[date, str]:
    """Sessions with missing bars in any of the series ({label: 1- or 5-minute bars})."""
    problems: dict[date, list[str]] = {}
    every = sorted(set().union(*(set(f["session"]) for f in frames.values())))
    for label, bars in frames.items():
        minutes = pd.Series(bars.index).diff().min() / pd.Timedelta(minutes=1)
        count = bars.groupby("session").size()
        for day in every:
            opened, closed = WIN.schedule(day)
            full = ((closed.hour - opened.hour) * 60 + closed.minute - opened.minute) / minutes
            share = count.get(day, 0) / full
            if share < COMPLETE_SHARE:
                problems.setdefault(day, []).append(f"{label} has {share:.1%} of its bars")
    return {day: "; ".join(text) for day, text in problems.items()}


def load_inputs(start: date = DATA_START, end: date | None = None) -> Inputs:
    """WIN 5m and 1m bars plus the dollar's fair-value gap, up to the last stored session."""
    end = end or _today() - timedelta(days=1)
    from nexus_trade.mt5 import load_mt5  # roll dates are looked up for stored sessions only
    stored = load_mt5("WIN$N", start, end, "5m", schedule=WIN.schedule)
    if stored.empty:
        raise RuntimeError(f"no WIN data between {start} and {end}")
    end = stored.index[-1].date()
    win5, win1, usd = (load_study_data(symbol, start, end, timeframe)
                       for symbol, timeframe in (("WIN$N", "5m"), ("WIN$N", "1m"),
                                                 ("WDO$N", "1m")))
    for name, study in (("WIN", win5), ("WIN", win1), ("WDO", usd)):
        if study.rolls is None:
            raise RuntimeError(f"contract roll dates of {name} are unavailable: "
                               + " ".join(study.notes))
    one = add_fair_gap(win1.data, {"WDO": known_closes(usd.data)},
                       rolls={"WDO": usd.rolls["session"].tolist()})
    problems = data_problems({"WIN 5m": win5.data, "WIN 1m": win1.data, "WDO 1m": usd.data})
    return Inputs({"5m": win5.data, "1m": one}, problems, win5.notes)


# --------------------------------------------------------------------------- engine


def simulate(exp: Experiment, data: pd.DataFrame, start: date, end: date
             ) -> tuple[pd.DataFrame, pd.DataFrame]:
    """(one row per session, trades with prices) of one strategy between two dates."""
    inside = (data["session"] >= start) & (data["session"] <= end)
    window = data[inside]
    if window.empty:
        return pd.DataFrame(), pd.DataFrame()
    exp = exp.with_(start=str(start), end=str(end))
    result = run_backtest(window, experiment_signals(exp, data).loc[window.index],
                          exp.backtest_config())
    trades = result.trades.rename(columns={"gross_pnl": "gross", "net_pnl": "net",
                                           "slippage_cost": "slippage"})
    by_day = trades.groupby("session")
    table = result.sessions[result.sessions["in_period"]]
    daily = by_day[["gross", "fees", "slippage", "net"]].sum().reindex(table.index,
                                                                      fill_value=0.0)
    daily.insert(0, "trades", by_day.size().reindex(table.index, fill_value=0).astype(int))
    daily["note"] = table["reason"]
    return daily.rename_axis("session").reset_index(), trades


def simulate_plan(plan: dict, inputs: Inputs, start: date, end: date
                  ) -> tuple[pd.DataFrame, pd.DataFrame]:
    sessions, trades = [], []
    for s in plan["strategies"]:
        exp = experiment_from_record(s["experiment"])
        daily, done = simulate(exp, inputs.data[exp.timeframe], start, end)
        sessions.append(daily.assign(strategy=s["name"]))
        trades.append(done.assign(strategy=s["name"]))
    return (pd.concat(sessions, ignore_index=True),
            pd.concat([t for t in trades if len(t)] or trades[:1], ignore_index=True))


# --------------------------------------------------------------------------- frozen plan


def plan_hash(plan: dict) -> str:
    return hashlib.sha1(json.dumps(plan, sort_keys=True).encode("utf-8")).hexdigest()[:12]


def expected_range(daily: np.ndarray, horizon: int = 756, step: int = 21, reps: int = 4000,
                   seed: int = 0) -> dict:
    """95% range of the cumulative result after n sessions, if they resemble ``daily``."""
    rng = np.random.default_rng(seed)
    block = an.politis_white_block(daily)
    paths = []
    while sum(p.shape[1] for p in paths) < horizon:  # short histories: chain resamples
        paths.append(daily[an.stationary_indices(len(daily), block, reps, rng)])
    paths = np.concatenate(paths, axis=1)[:, :horizon].cumsum(axis=1)
    at = np.r_[5, 10, np.arange(step, horizon + 1, step)]
    lo, hi = np.quantile(paths[:, at - 1], [0.025, 0.975], axis=0)
    return {"sessions": [0, *at.tolist()], "lo": [0.0, *lo.round(1).tolist()],
            "hi": [0.0, *hi.round(1).tolist()]}


def year_drawdowns(daily: np.ndarray, sessions: int = REVIEW_SESSIONS, reps: int = 4000,
                   seed: int = 0) -> np.ndarray:
    """Worst drawdown of each resampled run of ``sessions`` that resembles ``daily``."""
    idx = an.stationary_indices(len(daily), an.politis_white_block(daily), reps,
                                np.random.default_rng(seed))[:, :sessions]
    paths = daily[idx].cumsum(axis=1)
    peaks = np.maximum(np.maximum.accumulate(paths, axis=1), 0.0)
    return (peaks - paths).max(axis=1)


def freeze_plan(inputs: Inputs, frozen_on: date, history: tuple[date, date],
                folder: Path = PAPER_DIR) -> dict:
    """Write ``plan.json`` once. ``inputs`` must cover ``history``, the past results that set
    the expected ranges and the drawdown limits: the fall that a run up to the review would
    reach with probability ``FALSE_STOP`` if the strategy repeats its past."""
    path = folder / "plan.json"
    if path.exists():
        raise FileExistsError(f"{path} already exists: a frozen plan is never rewritten")
    if history[1] > frozen_on:
        raise ValueError("the history must end on or before the freeze date")
    strategies = []
    for name, spec in STRATEGIES.items():
        exp = Experiment.win(str(history[0]), str(history[1]), strategy=spec["strategy"],
                             timeframe=spec["timeframe"], params=spec["params"],
                             enforce_margin=False)
        daily, trades = simulate(exp, inputs.data[exp.timeframe], *history)
        net = daily.set_index("session")["net"]
        x = net.to_numpy()
        limit = float(np.ceil(np.quantile(year_drawdowns(x), 1 - FALSE_STOP) / 10) * 10)
        by_year = net.groupby([d.year for d in net.index]).sum()
        strategies.append({
            "name": name, "rule": spec["rule"], "drawdown_limit": limit,
            "past": {"sessions": len(net), "trades": len(trades), "net": round(net.sum(), 2),
                     "per_month": round(net.mean() * SESSIONS_PER_MONTH, 2),
                     "by_year": {str(y): round(v, 2) for y, v in by_year.items()},
                     "worst_drawdown": round(an.max_drawdown_brl(net), 2),
                     "months_to_prove": round(an.months_needed(x)),
                     "stop_chance_if_no_edge": round(float(
                         (year_drawdowns(x - x.mean()) >= limit).mean()), 2)},
            "expected": expected_range(x), "experiment": experiment_record(exp)})
    plan = {"frozen_on": str(frozen_on), "sessions_after": str(frozen_on),
            "history": [str(d) for d in history], "review_sessions": REVIEW_SESSIONS,
            "false_stop": FALSE_STOP,
            "strategies": strategies}
    folder.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(plan, indent=1), encoding="utf-8")
    return plan


def load_plan(folder: Path = PAPER_DIR) -> dict:
    path = folder / "plan.json"
    if not path.exists():
        raise FileNotFoundError(f"no frozen plan at {path}")
    return json.loads(path.read_text(encoding="utf-8"))


# --------------------------------------------------------------------------- records


def load_records(plan: dict, folder: Path = PAPER_DIR) -> tuple[pd.DataFrame, pd.DataFrame]:
    frames = []
    for name, columns in (("sessions.csv", SESSION_COLUMNS), ("trades.csv", TRADE_COLUMNS)):
        path = folder / name
        frame = (pd.read_csv(path, keep_default_na=False, dtype={"plan": str}) if path.exists()
                 else pd.DataFrame(columns=columns))
        frame["session"] = [pd.Timestamp(d).date() for d in frame["session"]]
        frames.append(frame)
    sessions, trades = frames
    if set(sessions["plan"]) - {plan_hash(plan)}:
        raise ValueError("plan.json changed after sessions were recorded under it: restore it "
                         "(git), or start a new study in another folder")
    return sessions, trades


@dataclass
class Update:
    recorded: list[date]
    waiting: dict[date, str]  # incomplete data: try again later
    changed: list[str]  # recorded sessions that no longer reproduce (the record is kept)


def record(plan: dict, inputs: Inputs, folder: Path = PAPER_DIR,
           prices_dir: Path | None = PRICES_DIR) -> Update:
    """Simulate every session after the freeze and append the ones not recorded yet."""
    known, known_trades = load_records(plan, folder)
    after = pd.Timestamp(plan["sessions_after"]).date()
    days = [d for d in inputs.sessions if d > after]
    out = Update([], {}, [])
    if not days:
        return out
    sessions, trades = simulate_plan(plan, inputs, days[0], days[-1])
    names = [s["name"] for s in plan["strategies"]]
    simulated = sessions.set_index(["session", "strategy"])

    old = known.set_index(["session", "strategy"])
    for key, row in old.iterrows():
        now = simulated["net"].get(key)
        if now is None or abs(now - row["net"]) > 0.01:
            seen = "no data" if now is None else f"{now:+,.2f}"
            out.changed.append(f"{key[0]} {key[1]}: recorded {row['net']:+,.2f}, now {seen}")

    done = set(known["session"])
    for i, day in enumerate(days):
        if day in done:
            continue
        problem = inputs.problems.get(day, "")
        missing = [n for n in names if (day, n) not in simulated.index]
        if missing or (problem and len(days) - 1 - i < WAIT_SESSIONS):
            out.waiting[day] = problem or f"no bars for {', '.join(missing)}"
            continue
        out.recorded.append(day)
    if out.recorded:
        new = sessions[sessions["session"].isin(out.recorded)].copy()
        new["note"] = [n or inputs.problems.get(d, "") for d, n in zip(new["session"],
                                                                      new["note"], strict=True)]
        new["plan"] = plan_hash(plan)
        _append(known, new, SESSION_COLUMNS, folder / "sessions.csv")
        if len(trades):
            fresh = trades[trades["session"].isin(out.recorded)].copy()
            for column in ("entry_time", "exit_time"):
                fresh[column] = pd.DatetimeIndex(fresh[column]).strftime("%H:%M")
            _append(known_trades, fresh, TRADE_COLUMNS, folder / "trades.csv")
    if prices_dir is not None and len(trades):
        prices_dir.mkdir(parents=True, exist_ok=True)
        columns = ["session", "strategy", "direction", "entry_time", "entry_price", "stop_price",
                   "target_price", "exit_time", "exit_price", "exit_reason", "net"]
        trades[columns].sort_values("entry_time").to_csv(prices_dir / "trades_with_prices.csv",
                                                         index=False)
    return out


def _append(old: pd.DataFrame, new: pd.DataFrame, columns: list[str], path: Path) -> None:
    new = new[columns].round({c: 2 for c in ("gross", "fees", "slippage", "net")})
    frame = pd.concat([old, new], ignore_index=True) if len(old) else new
    if frame.empty:
        return
    keys = [c for c in ("session", "strategy", "entry_time") if c in columns]
    frame.sort_values(keys, kind="stable").to_csv(path, index=False)


# --------------------------------------------------------------------------- progress


@dataclass
class Progress:
    name: str
    net: pd.Series  # counted sessions: all of them, or up to the stop
    trades: int
    win_rate: float
    drawdown: float
    limit: float | None
    stopped: date | None
    status: str
    interval: tuple[float, float] | None  # R$ per month
    expected: tuple[float, float] | None  # 95% range by now, from past results


def stop_session(net: pd.Series, limit: float) -> date | None:
    """First session that ends with a drawdown of ``limit`` or more (from the peak, or zero)."""
    total = net.cumsum()
    fall = np.maximum(total.cummax(), 0.0) - total
    hit = fall[fall >= limit]
    return hit.index[0] if len(hit) else None


def progress(plan: dict, sessions: pd.DataFrame, trades: pd.DataFrame) -> list[Progress]:
    """Each strategy up to its stop, then all of them together."""
    out = []
    for s in plan["strategies"]:
        net = sessions[sessions["strategy"] == s["name"]].set_index("session")["net"]
        net = net.astype(float).sort_index()
        stopped = stop_session(net, s["drawdown_limit"])
        if stopped is not None:
            net = net[net.index <= stopped]
        mine = trades[(trades["strategy"] == s["name"]) & trades["session"].isin(net.index)]
        out.append(_progress(plan, s["name"], net, mine["net"], s["drawdown_limit"], stopped,
                             s["expected"]))
    total = pd.concat([p.net for p in out], axis=1).fillna(0.0).sum(axis=1)
    kept = [trades[(trades["strategy"] == p.name) & trades["session"].isin(p.net.index)]["net"]
            for p in out]
    out.append(_progress(plan, ALL, total, pd.concat(kept), None, None, None))
    return out


def _progress(plan, name, net, trade_net, limit, stopped, expected) -> Progress:
    n, review = len(net), plan["review_sessions"]
    interval = band = None
    if n >= MIN_SESSIONS_FOR_INTERVAL and net.std() > 0:
        ci = an.bootstrap_ci(net.to_numpy())
        interval = (ci["pnl_lo"], ci["pnl_hi"])
    if expected is not None and 0 < n <= expected["sessions"][-1]:
        band = tuple(float(np.interp(n, expected["sessions"], expected[k])) for k in ("lo", "hi"))
    if stopped is not None:
        status = f"Stopped on {stopped}"
    elif n < review:
        status = f"Collecting, {n} of {review} sessions"
    elif interval is not None and interval[0] > 0:
        status = "Reviewed: profit above zero"
    else:
        status = "Reviewed: not proven"
    trade_net = trade_net.astype(float)
    return Progress(name, net, len(trade_net),
                    float((trade_net > 0).mean()) if len(trade_net) else float("nan"),
                    an.max_drawdown_brl(net) if n else 0.0, limit, stopped, status, interval,
                    band)


# --------------------------------------------------------------------------- page


def _progress_table(items: list[Progress]) -> str:
    rows = []
    for p in items:
        n, total = len(p.net), p.net.sum()
        month = "-" if n < SESSIONS_PER_MONTH else f"{total / n * SESSIONS_PER_MONTH:+,.0f}"
        if p.interval:
            month += f" [{p.interval[0]:,.0f}, {p.interval[1]:,.0f}]"
        rows.append([p.name, "" if p.name == ALL else p.status, p.trades,
                     "-" if np.isnan(p.win_rate) else f"{p.win_rate:.0%}", f"{total:+,.0f}",
                     f"{p.expected[0]:+,.0f} to {p.expected[1]:+,.0f}" if p.expected else "-",
                     month, f"{p.drawdown:,.0f}"
                     + (f" of {p.limit:,.0f}" if p.limit else "")])
    return _table(["Strategy", "Status", "Trades", "Win rate", "Result, R$",
                   "Expected range by now", "Per month [95% interval]", "Drawdown and limit"],
                  rows, align="llrrrrrr")


def write_page(plan: dict, folder: Path = PAPER_DIR, by: str = "month") -> Path:
    from nexus_trade.report_figures import gains_losses_chart, paper_chart
    sessions, trades = load_records(plan, folder)
    items = progress(plan, sessions, trades)
    combined = items[-1].net
    paper_chart(plan, items[:-1], folder / "figures" / "progress.png")
    days = sorted(set(sessions["session"]))
    review = plan["review_sessions"]
    years = list(plan["strategies"][0]["past"]["by_year"])
    if days:
        tax = an.after_tax_series(combined)["economic_net"]
        count = "1 session" if len(days) == 1 else f"{len(days)} sessions"
        head = (f"**{count} recorded, {days[0]} to {days[-1]}.** One contract of each "
                f"strategy made R$ {combined.sum():+,.0f} before tax and R$ {tax:+,.0f} after.")
    else:
        head = (f"**No sessions recorded yet.** The first one that counts is the first after "
                f"{plan['sessions_after']}.")
    md = ["# Paper trading: three frozen strategies on new sessions", "", head, "",
          "One WIN contract each, after costs (R$ 1.50 per trade), before tax. Simulated, no real "
          "orders. For comparison, R$ 10,000 in CDI earned about R$ 127 a month in 2025-2026 "
          "([comparison](../comparison/summary.md)).", "", _progress_table(items), "",
          "![Progress](figures/progress.png)", ""]
    if days:
        panels = {p.name: gains_losses(
            trades[(trades["strategy"] == p.name) & trades["session"].isin(p.net.index)],
            p.net.index, by, net="net") for p in items[:-1]}
        gains_losses_chart(panels, f"Gains and losses per {by}, after costs and before tax",
                           folder / "figures" / "gains_losses.png", by)
        md += [f"## Gains and losses per {by}", "",
               f"Blue adds up the winning trades of each {by}, red the losing ones, and the line "
               "is the net result.", "",
               f"![Gains and losses per {by}](figures/gains_losses.png)", ""]
    if len(trades):
        last = trades.sort_values(["session", "entry_time"]).tail(15).iloc[::-1]
        rows = [[t.session, t.strategy, "buy" if t.direction == "long" else "sell",
                 t.entry_time, t.exit_time, t.exit_reason.replace("_", " "),
                 f"{float(t.net):+,.2f}"] for t in last.itertuples()]
        md += ["## Latest trades", "", _table(["Session", "Strategy", "Side", "Entry", "Exit",
               "Closed by", "Result, R$"], rows, align="llllllr"), ""]
    noted = sessions[sessions["note"] != ""].drop_duplicates("session")
    if len(noted):
        md += ["## Sessions with incomplete data", ""]
        md += [f"- {r.session}: {r.note}" for r in noted.itertuples()] + [""]
    md += ["## The rules, fixed on " + plan["frozen_on"], "",
           *[f"- **{s['name']}:** {s['rule']}" for s in plan["strategies"]], "",
           "All positions close 25 minutes before the end of the session.", "",
           "## When a strategy stops, and what a result means", "",
           "- **Stop:** a strategy is dropped when it falls from its best point by its limit "
           f"below. A strategy that repeats its past has a {plan['false_stop']:.0%} chance of "
           "being dropped by mistake before the review. Later sessions are still recorded but no "
           "longer counted.",
           f"- **Review:** every strategy is judged after {review} sessions, about a year. Before "
           "that, a good or bad run is not a verdict.",
           "- **No changes:** changing a rule, a setting or a limit means starting a new test from "
           "zero.", "",
           _table(["Strategy", *years, "Per month", "Worst drawdown", "Stop limit",
                   "Chance the limit catches a strategy with no edge", "Months to prove it"],
                  [[s["name"], *(f"{v:+,.0f}" for v in s["past"]["by_year"].values()),
                    f"{s['past']['per_month']:+,.0f}", f"{s['past']['worst_drawdown']:,.0f}",
                    f"{s['drawdown_limit']:,.0f}", f"{s['past']['stop_chance_if_no_edge']:.0%}",
                    f"{s['past']['months_to_prove']:,}"] for s in plan["strategies"]]), "",
           f"Backtest in R$, {plan['history'][0]} to {plan['history'][1]}. Settings were chosen "
           "with these years in view, so the past flatters the strategies.", "",
           "**Surviving the year is not proof.** Most strategies with no edge would survive it "
           "too, and at their past pace even the best one needs years to be told apart from luck. "
           "What the year can do is catch a strategy that has clearly stopped working.",
           "", "## How to update", "",
           "Open and log in to MetaTrader 5, then run `python -m nexus_trade.paper`. Once a week "
           "is enough: missed days are filled in. A session is available from the next day.", "",
           "## Limits", "",
           "- **Fills are simulated** at the next candle's open plus 2.5 points. Real orders may "
           "do worse, above all around a halt.",
           "- **Each strategy is tracked as if it had its own account.** In a single account, "
           "opposite WIN positions cancel out.",
           "- Not investment advice.", ""]
    path = folder / "summary.md"
    path.write_text("\n".join(md), encoding="utf-8")
    return path


# --------------------------------------------------------------------------- command line


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m nexus_trade.paper",
                                     description="Paper-trading tracker (read-only market data)")
    parser.add_argument("command", nargs="?", choices=("update", "status"), default="update")
    parser.add_argument("--by", choices=tuple(PERIODS), default="month",
                        help="period of the gains and losses chart")
    args = parser.parse_args(argv)
    command = args.command
    plan = load_plan()
    if command == "update":
        from nexus_trade.mt5 import OFFLINE_ENV, offline
        if not offline() and not terminal_running():
            print("MetaTrader 5 is not open: using stored data only. Open it, log in and run "
                  "this again to get new sessions.")
            os.environ[OFFLINE_ENV] = "1"
        inputs = load_inputs()
        print(f"WIN data up to {inputs.sessions[-1]}.")
        result = record(plan, inputs)
        print(f"New sessions recorded: {', '.join(map(str, result.recorded)) or 'none'}")
        for day, why in result.waiting.items():
            print(f"  Waiting for complete data: {day} ({why})")
        for line in result.changed:
            print(f"  WARNING, a recorded session no longer reproduces: {line}")
    path = write_page(plan, PAPER_DIR, args.by)
    for p in progress(plan, *load_records(plan)):
        print(f"  {p.name:<22}{p.net.sum():>+10,.2f}  {p.trades:>4} trades"
              + ("" if p.name == ALL else f"  {p.status}"))
    print(f"Page: {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
