"""Bar-by-bar intraday backtesting engine for B3 (flat overnight).

Two kinds of instrument (``nexus_trade.market.Instrument``):

* cash equities (default): long-only, paid in full in whole lots, no leverage;
* margin-traded futures such as WIN: long and short, a fixed number of contracts backed by a
  margin deposit, P&L = price change x multiplier x contracts, settled in cash.

Execution model (also documented in README "Execution assumptions"):

1. The strategy's target position at bar t (+1 long, -1 short, 0 flat, NaN = keep) is read at
   the close of bar t. The resulting market order fills at the OPEN of the next bar, with
   adverse slippage (buys above, sells below the open) and fees on every order. A target never
   fills on the bar that produced it. A reversal (long to short or back) is an exit followed by
   an entry at the same open.
2. Entries fill only if the next bar belongs to the same session, follows without a missing
   candle, starts before ``entry_cutoff``, the session is tradable and inside [start, end].
   Otherwise the entry is cancelled and logged with the reason. Targets never carry over to
   another session.
3. Exits fill at the open of the next available bar of the same session.
4. Open positions are liquidated at the open of the first bar at or after ``flatten_time``
   (exit reason ``session_close``).
5. A session is tradable only if its data contains a bar at or after ``flatten_time``, so a
   liquidation price exists. Holding a position at a session's last bar raises.
6. Sizing is decided at the signal bar's close and re-checked at the fill.
   Cash equities: the largest multiple of ``lot_size`` whose cost, including fees and
   slippage, fits in ``cash * capital_allocation``; cash never goes negative.
   Margin-traded: ``contracts`` (default one lot), reduced to what the margin per contract
   allows within ``equity * capital_allocation``. Cash moves only by realized P&L and fees.
7. Bars before ``start`` only warm up indicators: no orders, no portfolio rows.
   Both times can instead be set relative to each session's official close
   (``entry_cutoff_before_close`` / ``flatten_before_close``, in minutes; needs the
   ``session_close`` column from ``prepare_data``): sessions with different hours (e.g. WIN
   closing at 17:55 in 2022-2023 summers) then keep the same rules relative to their close.
8. Optional broker forced close (Clear's "zeragem compulsoria"): if ``broker_close_time`` is set
   and ``flatten_time`` is at or after it, the broker is the one closing the position, so each
   ``session_close`` exit also pays ``forced_close_fee_per_unit`` per share/contract
   (exit reason ``broker_forced_close``). Off by default: the strategy flattens itself first.

Strategy output (see ``nexus_trade.strategies.registry``): ``signal`` or ``target`` per bar, plus
optional boolean ``exit_long`` / ``exit_short`` columns. At a bar's close, in this order:

a. an ``exit_long`` (``exit_short``) that applies to the open long (short) position closes it;
   any entry on the same bar is ignored (no implicit reversal);
b. otherwise the target applies: same side = nothing (no pyramiding), 0 = close, the other side
   = reverse (exit N units and enter N units at the same open: 2N traded, costs on all of them);
c. ``entries_only_when_flat``: a long/short target while a position is open is ignored;
d. ``max_entries_per_session``: counts FILLED entries; one more entry is cancelled with a reason
   (a reversal then only exits).

Risk exits (all ``None`` = disabled), checked on every bar while a position is open, the entry
bar included (its whole high/low range comes after the entry at its open):

* ``max_holding_minutes``: market exit at the open of the first bar starting at least that long
  after the entry fill (exit reason ``max_holding``);
* ``stop_loss_points`` / ``take_profit_points``: levels measured from the entry FILL price and
  rounded to the instrument tick away from the entry (a slightly wider stop and target: the
  conservative side). A bar opening beyond a level fills at that open (stop-market order: the
  gap is paid; take-profit limit: the better open). Otherwise a touch of the bar's low/high fills
  at the level. Adverse slippage applies to every execution, risk exits included. When both
  levels are inside one bar, OHLC cannot tell which came first: the stop is assumed (worst case)
  and the trade is flagged ``ambiguous_exit``.

Per bar the order is: pending market order at the open -> holding-time exit -> session flatten
-> intrabar stop/target -> mark to market at the close -> decision for the next bar.
"""

import math
from dataclasses import dataclass
from datetime import date, time

import numpy as np
import pandas as pd

from nexus_trade.data import infer_timeframe
from nexus_trade.market import CASH_EQUITY, Instrument

BUY, SELL = 1, -1
LONG, FLAT, SHORT = 1, 0, -1


@dataclass(frozen=True)
class CostModel:
    """Execution costs, applied to every executed order (entry and exit).

    fixed_per_order:  BRL per order (e.g. brokerage per order).
    proportional_bps: basis points of traded value (e.g. B3 cash-equity fees).
    slippage_bps:     adverse price move versus the bar open, in basis points.
    per_unit:         BRL per share/contract traded (e.g. B3 fees on futures).
    slippage_points:  adverse price move versus the bar open, in price units (e.g. index
                      points for WIN), added to ``slippage_bps``.
    """

    fixed_per_order: float
    proportional_bps: float
    slippage_bps: float
    per_unit: float = 0.0
    slippage_points: float = 0.0

    def __post_init__(self):
        values = (self.fixed_per_order, self.proportional_bps, self.slippage_bps,
                  self.per_unit, self.slippage_points)
        if min(values) < 0:
            raise ValueError("costs must be non-negative")

    def fees(self, traded_value: float, quantity: int = 0) -> float:
        return (self.fixed_per_order + traded_value * self.proportional_bps / 10_000
                + self.per_unit * quantity)

    def fill_price(self, bar_open: float, side: int) -> float:
        return bar_open * (1 + side * self.slippage_bps / 10_000) + side * self.slippage_points


@dataclass(frozen=True)
class BacktestConfig:
    initial_capital: float
    costs: CostModel
    capital_allocation: float = 0.95
    lot_size: int | None = None  # None: the instrument's lot (100 shares, 1 WIN contract)
    start: date | str | None = None
    end: date | str | None = None
    entry_cutoff: time | str = "16:30"
    flatten_time: time | str = "16:45"
    # Relative alternatives (minutes before each session's official close); override the above.
    entry_cutoff_before_close: int | None = None
    flatten_before_close: int | None = None
    instrument: Instrument = CASH_EQUITY
    contracts: int | None = None  # margin-traded only; None: one lot
    forced_close_fee_per_unit: float = 0.0  # e.g. Clear's R$ 20.00 per contract
    broker_close_time: time | str | None = None  # the broker's forced-close cut-off
    stop_loss_points: float | None = None  # price units from the entry fill; None = no stop
    take_profit_points: float | None = None  # price units from the entry fill; None = no target
    max_holding_minutes: float | None = None  # None = hold until a signal or the session close
    max_entries_per_session: int | None = None  # filled entries; None = unlimited
    entries_only_when_flat: bool = False  # ignore long/short targets while a position is open
    # Research runs set False: the requested contracts trade whatever the equity (it may go
    # negative); capital is then measured afterwards (metrics.capital_metrics).
    enforce_margin: bool = True
    # Session rules on REALIZED P&L, checked when an entry would fill (exits filling at the
    # same open count first): no new entry once the day's net <= -daily_loss_limit, or after
    # max_consecutive_losses losing trades in a row that day. Open positions run normally.
    daily_loss_limit: float | None = None
    max_consecutive_losses: int | None = None
    # Deduct IRRF (session end) and DARF (due date) from cash during the run, so later margin
    # checks see them (executable after-tax runs). Refunds are never cash.
    taxes_in_cash: bool = False

    def __post_init__(self):
        if self.initial_capital <= 0:
            raise ValueError("initial_capital must be positive")
        if not 0 < self.capital_allocation <= 1:
            raise ValueError("capital_allocation must be in (0, 1]")
        if self.lot_size is not None and (not isinstance(self.lot_size, int) or self.lot_size < 1):
            raise ValueError("lot_size must be a positive integer")
        if _as_time(self.entry_cutoff) > _as_time(self.flatten_time):
            raise ValueError("entry_cutoff must not be later than flatten_time")
        relative = (self.entry_cutoff_before_close, self.flatten_before_close)
        if (relative[0] is None) != (relative[1] is None):
            raise ValueError("set both entry_cutoff_before_close and flatten_before_close")
        if relative[0] is not None:
            if min(relative) < 0:
                raise ValueError("minutes before the close must be non-negative")
            if relative[0] < relative[1]:
                raise ValueError("the entry cutoff must not be later than the flatten time")
        if self.forced_close_fee_per_unit < 0:
            raise ValueError("forced_close_fee_per_unit must be non-negative")
        if self.forced_close_fee_per_unit > 0 and self.broker_close_time is None:
            raise ValueError("forced_close_fee_per_unit needs broker_close_time")
        for name in ("stop_loss_points", "take_profit_points", "max_holding_minutes"):
            value = getattr(self, name)
            if value is not None and not value > 0:
                raise ValueError(f"{name} must be positive (use None to disable it)")
        if self.daily_loss_limit is not None and not self.daily_loss_limit > 0:
            raise ValueError("daily_loss_limit must be positive (use None to disable it)")
        if self.max_consecutive_losses is not None and (
                not isinstance(self.max_consecutive_losses, int)
                or self.max_consecutive_losses < 1):
            raise ValueError("max_consecutive_losses must be a positive integer or None")
        if self.max_entries_per_session is not None and (
                not isinstance(self.max_entries_per_session, int)
                or self.max_entries_per_session < 1):
            raise ValueError("max_entries_per_session must be a positive integer or None")
        if self.contracts is not None:
            if not self.instrument.is_margined:
                raise ValueError("contracts applies to margin-traded instruments only")
            if (not isinstance(self.contracts, int) or self.contracts < 1
                    or self.contracts % self.lot != 0):
                raise ValueError(f"contracts must be a positive multiple of the lot ({self.lot})")

    @property
    def lot(self) -> int:
        return self.lot_size if self.lot_size is not None else self.instrument.lot_size

    @property
    def relative_session_times(self) -> bool:
        return self.flatten_before_close is not None

    @property
    def broker_closes(self) -> bool:
        """True if end-of-day exits happen at or after the broker's forced-close cut-off."""
        return (self.broker_close_time is not None and self.forced_close_fee_per_unit > 0
                and _as_time(self.flatten_time) >= _as_time(self.broker_close_time))


@dataclass
class BacktestResult:
    portfolio: pd.DataFrame  # one row per bar in [start, end]
    trades: pd.DataFrame  # completed round trips
    orders: pd.DataFrame  # every order: filled or cancelled, with the reason
    sessions: pd.DataFrame  # per session: in period, tradable, reason
    config: BacktestConfig


def _as_time(value: time | str) -> time:
    return value if isinstance(value, time) else time.fromisoformat(value)


def _minutes(t: time) -> int:
    return t.hour * 60 + t.minute


def _affordable_quantity(budget: float, price: float, costs: CostModel, lot_size: int) -> int:
    """Largest multiple of lot_size with quantity*price + fees <= budget (cash equities)."""
    per_share = price * (1 + costs.proportional_bps / 10_000) + costs.per_unit
    shares = (budget - costs.fixed_per_order) / per_share
    if shares <= 0:
        return 0
    return math.floor(shares / lot_size) * lot_size


def _margin_quantity(budget: float, wanted: int, margin_per_unit: float, lot_size: int) -> int:
    """Up to ``wanted`` units, in lots, whose margin fits in ``budget``."""
    if budget <= 0:
        return 0
    fits = math.floor(budget / margin_per_unit / lot_size) * lot_size
    return min(wanted, fits)


def round_to_tick(price: float, tick: float, direction: int) -> float:
    """Round ``price`` to a multiple of ``tick``: down if direction < 0, up if > 0."""
    steps = price / tick
    steps = math.floor(steps + 1e-9) if direction < 0 else math.ceil(steps - 1e-9)
    return round(steps * tick, 10)


def risk_levels(entry_price: float, side: int, config: "BacktestConfig",
                stop_points: float | None = None,
                target_points: float | None = None) -> tuple[float, float]:
    """(stop, target) for a position entered at ``entry_price``; NaN where disabled.

    ``stop_points`` / ``target_points`` (from the signals' optional columns of the same name,
    at the entry signal bar) override the config for this entry; NaN means "use the config",
    infinity means "none for this entry". Both are rounded to the tick away from the entry (a
    wider stop and a farther target).
    """
    tick = config.instrument.tick_size
    if stop_points is None or np.isnan(stop_points):
        stop_points = config.stop_loss_points
    if target_points is None or np.isnan(target_points):
        target_points = config.take_profit_points
    stop = target = np.nan
    if stop_points is not None and np.isfinite(stop_points):
        stop = round_to_tick(entry_price - side * stop_points, tick, -side)
    if target_points is not None and np.isfinite(target_points):
        target = round_to_tick(entry_price + side * target_points, tick, side)
    return stop, target


def exit_masks(signals: pd.Series | pd.DataFrame) -> tuple[np.ndarray, np.ndarray]:
    """Boolean ``exit_long`` / ``exit_short`` arrays (all False when the columns are absent)."""
    n = len(signals)
    masks = []
    for name in ("exit_long", "exit_short"):
        if isinstance(signals, pd.DataFrame) and name in signals.columns:
            column = signals[name]
            if column.isna().any():
                raise ValueError(f"{name} must not contain missing values")
            masks.append(column.astype(bool).to_numpy())
        else:
            masks.append(np.zeros(n, dtype=bool))
    return masks[0], masks[1]


def to_targets(signals: pd.Series | pd.DataFrame, allow_short: bool) -> pd.Series:
    """Target position per bar: +1 long, -1 short, 0 flat, NaN = keep the current position.

    A DataFrame with a ``target`` column is used as is. Otherwise ``signal`` values (or a
    Series) are read as: +1 = go long; -1 = go short if the instrument allows shorts, else
    exit (go flat); 0 = keep. For long-only instruments this is exactly the original
    "+1 enter long / -1 exit long" contract.
    """
    if isinstance(signals, pd.DataFrame) and "target" in signals.columns:
        target = signals["target"].astype(float)
        if not target.dropna().isin([-1, 0, 1]).all():
            raise ValueError("target must be -1, 0, 1 or NaN")
        if not allow_short and (target == SHORT).any():
            raise ValueError("target -1 (short) is not allowed for this instrument")
        return target
    signal = signals["signal"] if isinstance(signals, pd.DataFrame) else signals
    if not signal.isin([-1, 0, 1]).all():
        raise ValueError("signals must be -1, 0 or 1")
    short_value = SHORT if allow_short else FLAT
    mapped = np.select([signal == 1, signal == -1], [LONG, short_value], np.nan)
    return pd.Series(mapped, index=signal.index, dtype=float)


def run_backtest(
    data: pd.DataFrame, signals: pd.Series | pd.DataFrame, config: BacktestConfig
) -> BacktestResult:
    """Simulate the strategy's signals (or targets) on clean bars from ``prepare_data``."""
    instrument = config.instrument
    targets = to_targets(signals, instrument.allow_short)
    if "session" not in data.columns:
        raise ValueError("data must come from prepare_data (missing 'session' column)")
    if not targets.index.equals(data.index):
        raise ValueError("signals must have the same index as data")

    costs = config.costs
    mult = instrument.multiplier
    margined = instrument.is_margined
    lot = config.lot
    ts = data.index
    n = len(data)
    sessions = data["session"].to_numpy()
    opens = data["open"].to_numpy(dtype=float)
    highs = data["high"].to_numpy(dtype=float)
    lows = data["low"].to_numpy(dtype=float)
    closes = data["close"].to_numpy(dtype=float)
    tgt = targets.to_numpy(dtype=float)
    exit_long, exit_short = exit_masks(signals)
    level_columns = {name: (signals[name].to_numpy(dtype=float)
                            if isinstance(signals, pd.DataFrame) and name in signals.columns
                            else None) for name in ("stop_points", "target_points")}
    has_levels = (config.stop_loss_points is not None or config.take_profit_points is not None
                  or any(v is not None for v in level_columns.values()))
    max_hold = (pd.Timedelta(minutes=config.max_holding_minutes)
                if config.max_holding_minutes is not None else None)
    minute = np.asarray(ts.hour * 60 + ts.minute)
    timeframe = infer_timeframe(data)
    if config.relative_session_times:
        if "session_close" not in data.columns:
            raise ValueError("session times relative to the close need the 'session_close' "
                             "column from prepare_data")
        close_ts = pd.DatetimeIndex(data["session_close"])
        close_min = np.asarray(close_ts.hour * 60 + close_ts.minute)
        cutoff_min = close_min - config.entry_cutoff_before_close
        flatten_min = close_min - config.flatten_before_close
    else:
        cutoff_min = np.full(len(data), _minutes(_as_time(config.entry_cutoff)))
        flatten_min = np.full(len(data), _minutes(_as_time(config.flatten_time)))
    start = pd.Timestamp(config.start).date() if config.start else sessions[0]
    end = pd.Timestamp(config.end).date() if config.end else sessions[-1]
    in_period = (sessions >= start) & (sessions <= end)
    if not in_period.any():
        raise ValueError(f"no bars between {start} and {end}")

    session_table = _session_table(data, minute, start, end, flatten_min)
    tradable = session_table["tradable"].to_dict()
    last_of_session = np.append(sessions[1:] != sessions[:-1], True)

    cash = float(config.initial_capital)
    tax = due_dates = None
    if config.taxes_in_cash:
        from nexus_trade.taxes import TaxAccount, darf_due_dates
        tax = TaxAccount()
        due_dates = darf_due_dates(sorted(set(sessions[in_period])))
    month_of = {d: pd.Period(d, "M") for d in set(sessions[in_period])}
    session_net: dict = {}  # session -> realized net
    losing_streak: dict = {}  # session -> consecutive losing trades
    cum_taxes = 0.0
    position: dict | None = None
    pending: dict | None = None
    realized = cum_fees = cum_slippage = 0.0
    trades, orders = [], []
    # Portfolio columns, one value per bar in the period (arrays: no per-bar objects).
    period_index = np.flatnonzero(in_period)
    row_of = np.full(n, -1)
    row_of[period_index] = np.arange(len(period_index))
    book = {name: np.zeros(len(period_index)) for name in (
        "cash", "quantity", "position_value", "unrealized_pnl", "realized_pnl", "cum_fees",
        "cum_slippage", "cum_taxes", "adverse")}
    ts_ns = ts.as_unit("ns").asi8  # nanoseconds, whatever the index resolution
    entries_filled: dict = {}  # session -> filled entries

    def current_side() -> int:
        return position["side"] if position else FLAT

    def side_name(side: int) -> str:
        return "buy" if side == BUY else "sell"

    def unrealized(price: float) -> float:
        """P&L of the open position at ``price``, net of entry costs."""
        p = position
        return p["side"] * p["quantity"] * (price - p["entry_price"]) * mult - p["entry_fees"]

    def equity_at(price: float) -> float:
        if position is None:
            return cash
        if margined:
            return cash + unrealized(price) + position["entry_fees"]
        return cash + position["quantity"] * price

    def cancel(signal_index: int, side: int, reason: str) -> None:
        orders.append({
            "signal_time": ts[signal_index], "side": side_name(side), "action": "entry",
            "status": "cancelled", "reason": reason, "order_type": "market",
            "fill_time": pd.NaT, "quantity": 0, "bar_open": np.nan, "reference_price": np.nan,
            "fill_price": np.nan, "fees": 0.0, "slippage_cost": 0.0,
        })

    def fill(i: int, side: int, quantity: int, action: str, reason: str,
             signal_index: int | None, reference: float | None = None,
             order_type: str = "market") -> dict:
        """Execute at ``reference`` (default: the bar open) with adverse slippage and fees."""
        nonlocal cum_fees, cum_slippage
        reference = opens[i] if reference is None else reference
        price = costs.fill_price(reference, side)
        fees = costs.fees(quantity * price * mult, quantity)
        slippage = quantity * abs(price - reference) * mult
        cum_fees += fees
        cum_slippage += slippage
        order = {
            "signal_time": ts[signal_index] if signal_index is not None else pd.NaT,
            "side": side_name(side), "action": action, "status": "filled", "reason": reason,
            "order_type": order_type, "fill_time": ts[i], "quantity": quantity,
            "bar_open": opens[i], "reference_price": reference, "fill_price": price,
            "fees": fees, "slippage_cost": slippage,
        }
        orders.append(order)
        return order

    def open_position(i: int, j: int, side: int, quantity: int) -> None:
        nonlocal cash, position
        day = sessions[i]
        if (config.daily_loss_limit is not None
                and session_net.get(day, 0.0) <= -config.daily_loss_limit):
            cancel(j, side, f"daily loss limit reached ({config.daily_loss_limit:g})")
            return
        if (config.max_consecutive_losses is not None
                and losing_streak.get(day, 0) >= config.max_consecutive_losses):
            cancel(j, side, f"{config.max_consecutive_losses} consecutive losses today")
            return
        price = costs.fill_price(opens[i], side)
        if margined:
            if config.enforce_margin:
                quantity = _margin_quantity(cash * config.capital_allocation, quantity,
                                            instrument.margin_per_unit, lot)
            if quantity == 0:
                cancel(j, side, "insufficient margin at execution")
                return
        else:
            if quantity * price + costs.fees(quantity * price, quantity) > cash:
                quantity = _affordable_quantity(cash, price, costs, lot)
            if quantity == 0:
                cancel(j, side, "insufficient capital at execution price")
                return
        order = fill(i, side, quantity, "entry", "signal", j)
        notional = quantity * order["fill_price"] * mult
        cash -= order["fees"] if margined else notional + order["fees"]
        stop, target = risk_levels(
            order["fill_price"], side, config,
            *(None if level_columns[k] is None else level_columns[k][j]
              for k in ("stop_points", "target_points")))
        position = {
            "side": side, "signal_time": ts[j], "entry_time": ts[i], "entry_index": i,
            "quantity": quantity, "entry_bar_open": opens[i], "entry_price": order["fill_price"],
            "entry_fees": order["fees"], "entry_slippage": order["slippage_cost"],
            "notional": notional, "stop": stop, "target": target,
        }
        entries_filled[sessions[i]] = entries_filled.get(sessions[i], 0) + 1

    def close_position(i: int, reason: str, signal_index: int | None,
                       reference: float | None = None, order_type: str = "market",
                       ambiguous: bool = False) -> None:
        nonlocal cash, position, realized, cum_fees
        p = position
        if reason == "session_close" and config.broker_closes:
            reason = "broker_forced_close"
        exit_order = fill(i, -p["side"], p["quantity"], "exit", reason, signal_index,
                          reference, order_type)
        if reason == "broker_forced_close":
            extra = config.forced_close_fee_per_unit * p["quantity"]
            exit_order["fees"] += extra
            cum_fees += extra
        exit_price = exit_order["fill_price"]
        if margined:
            cash += p["side"] * p["quantity"] * (exit_price - p["entry_price"]) * mult
            cash -= exit_order["fees"]
        else:
            cash += p["quantity"] * exit_price - exit_order["fees"]
        net = (p["side"] * p["quantity"] * (exit_price - p["entry_price"]) * mult
               - p["entry_fees"] - exit_order["fees"])
        realized += net
        day = sessions[i]
        session_net[day] = session_net.get(day, 0.0) + net
        losing_streak[day] = losing_streak.get(day, 0) + 1 if net < 0 else 0
        trades.append({
            "session": sessions[i],
            "direction": "long" if p["side"] == LONG else "short",
            "entry_signal_time": p["signal_time"],
            "entry_time": p["entry_time"],
            "exit_signal_time": exit_order["signal_time"],
            "exit_time": ts[i],
            "quantity": p["quantity"],
            "entry_bar_open": p["entry_bar_open"],
            "entry_price": p["entry_price"],
            "exit_bar_open": opens[i],
            "exit_reference_price": exit_order["reference_price"],
            "exit_price": exit_price,
            "stop_price": p["stop"],
            "target_price": p["target"],
            "gross_pnl": (p["side"] * p["quantity"]
                          * (exit_order["reference_price"] - p["entry_bar_open"]) * mult),
            "slippage_cost": p["entry_slippage"] + exit_order["slippage_cost"],
            "fees": p["entry_fees"] + exit_order["fees"],
            "net_pnl": net,
            "return_pct": net / (p["notional"] + p["entry_fees"]),
            "duration": ts[i] - p["entry_time"],
            "bars_held": i - p["entry_index"],
            "exit_reason": reason,
            "ambiguous_exit": ambiguous,
        })
        position = None

    def check_levels(i: int) -> None:
        """Intrabar stop / target on bar i (see the module docstring)."""
        p = position
        side, stop, target = p["side"], p["stop"], p["target"]
        o, adverse, favorable = opens[i], (lows[i] if side == LONG else highs[i]), (
            highs[i] if side == LONG else lows[i])

        def beyond(price: float, level: float, direction: int) -> bool:
            # direction +1: price at or above level; -1: at or below
            return not np.isnan(level) and (price - level) * direction >= 0

        if beyond(o, stop, -side):
            close_position(i, "stop_loss", None, o, "stop")
        elif beyond(o, target, side):
            close_position(i, "take_profit", None, o, "limit")
        elif beyond(adverse, stop, -side):
            close_position(i, "stop_loss", None, stop, "stop",
                           ambiguous=beyond(favorable, target, side))
        elif beyond(favorable, target, side):
            close_position(i, "take_profit", None, target, "limit")

    def plan_quantity(i: int, side: int) -> tuple[int, str]:
        """Quantity for an entry decided at bar i's close (0 with a reason if none)."""
        if margined and not config.enforce_margin:
            return config.contracts or lot, ""
        if margined:
            wanted = config.contracts or lot
            equity = equity_at(closes[i])
            if position is not None:  # reversal: the exit's costs come first
                exit_price = costs.fill_price(closes[i], -position["side"])
                equity -= costs.fees(position["quantity"] * exit_price * mult,
                                     position["quantity"])
            quantity = _margin_quantity(equity * config.capital_allocation, wanted,
                                        instrument.margin_per_unit, lot)
            return quantity, "insufficient margin for one lot"
        estimate = costs.fill_price(closes[i], side)
        quantity = _affordable_quantity(cash * config.capital_allocation, estimate, costs, lot)
        return quantity, "insufficient capital for one lot"

    for i in range(n):
        # 1) Execute the order decided at the previous bar's close, at this bar's open.
        if pending is not None:
            request, pending = pending, None
            j, target = request["signal_index"], request["target"]
            same_session = sessions[i] == sessions[j]
            if position is not None and target != position["side"]:
                if not same_session:  # cannot happen: positions are flat at session end
                    raise RuntimeError(f"exit order crossed sessions at {ts[i]}")
                close_position(i, request.get("reason", "signal"), j)
            if target != FLAT and request["quantity"] > 0:
                if not same_session:
                    cancel(j, target, "signal on the session's last bar "
                                      "(signals do not carry overnight)")
                elif ts[i] - ts[j] != timeframe:
                    cancel(j, target, "next candle missing (no execution on missing data)")
                elif minute[i] >= cutoff_min[i]:
                    cancel(j, target, "execution bar at or after the entry cutoff")
                else:
                    open_position(i, j, target, request["quantity"])

        # 2) Holding-time limit, then mandatory intraday liquidation, at this bar's open.
        if (position is not None and max_hold is not None
                and ts_ns[i] - ts_ns[position["entry_index"]] >= max_hold.as_unit("ns").value):
            close_position(i, "max_holding", None)
        if position is not None and minute[i] >= flatten_min[i]:
            close_position(i, "session_close", None)

        # 2b) Intrabar stop-loss / take-profit.
        if position is not None and has_levels:
            check_levels(i)

        # 2c) Taxes in cash at the session's last bar (positions are flat by then).
        if tax is not None and in_period[i] and last_of_session[i]:
            day = sessions[i]
            paid = tax.session_end(session_net.get(day, 0.0))
            nxt = i + 1
            if nxt >= n or month_of.get(sessions[nxt]) != month_of[day]:
                tax.month_end(month_of[day], due_dates[month_of[day]])
            paid += tax.pay_due(day)
            cash -= paid
            cum_taxes += paid

        # 3) Mark to market at the close.
        if in_period[i]:
            held = position["quantity"] * position["side"] if position else 0
            if position is None:
                position_value = unrealized_pnl = 0.0
            elif margined:
                unrealized_pnl = unrealized(closes[i])
                position_value = unrealized_pnl + position["entry_fees"]
            else:
                position_value = position["quantity"] * closes[i]
                unrealized_pnl = unrealized(closes[i])
            r = row_of[i]
            book["cash"][r], book["quantity"][r] = cash, held
            book["position_value"][r], book["unrealized_pnl"][r] = position_value, unrealized_pnl
            book["realized_pnl"][r], book["cum_fees"][r] = realized, cum_fees
            book["cum_slippage"][r] = cum_slippage
            book["cum_taxes"][r] = cum_taxes
            if position is not None:  # equity at the bar's extreme against the position
                extreme = lows[i] if position["side"] == LONG else highs[i]
                book["adverse"][r] = unrealized(extreme) - unrealized(closes[i])
        if position is not None and last_of_session[i]:
            raise RuntimeError(f"position still open at the end of session {sessions[i]}")

        # 4) Decide at the close: a new target becomes an order for the next bar.
        if not in_period[i]:
            continue
        held_side = current_side()
        if (held_side == LONG and exit_long[i]) or (held_side == SHORT and exit_short[i]):
            pending = {"signal_index": i, "target": FLAT, "quantity": 0, "reason": "exit_signal"}
            continue
        if np.isnan(tgt[i]):
            continue
        desired = int(tgt[i])
        if desired == held_side:
            continue
        if desired == FLAT:
            pending = {"signal_index": i, "target": FLAT, "quantity": 0}
            continue
        if config.entries_only_when_flat and held_side != FLAT:
            continue
        limit = config.max_entries_per_session
        if limit is not None and entries_filled.get(sessions[i], 0) >= limit:
            cancel(i, desired, f"max entries per session reached ({limit})")
            quantity = 0
        elif not tradable[sessions[i]]:
            cancel(i, desired, f"session not tradable: {session_table.at[sessions[i], 'reason']}")
            quantity = 0
        else:
            quantity, reason = plan_quantity(i, desired)
            if quantity == 0:
                cancel(i, desired, reason)
        if quantity > 0 or held_side != FLAT:  # a failed reversal still exits
            pending = {"signal_index": i, "target": desired, "quantity": quantity}

    if pending is not None:  # only an entry can be left: positions are flat at the end
        cancel(pending["signal_index"], pending["target"], "no bar left to execute")

    close_in = closes[period_index]
    quantity = book["quantity"].astype(int)
    portfolio = pd.DataFrame({
        "session": sessions[period_index], "close": close_in, "cash": book["cash"],
        "quantity": quantity, "position_value": book["position_value"],
        "exposure": np.abs(quantity) * close_in * mult,
        "equity": book["cash"] + book["position_value"],
        "unrealized_pnl": book["unrealized_pnl"], "realized_pnl": book["realized_pnl"],
        "cum_fees": book["cum_fees"], "cum_slippage": book["cum_slippage"],
        "cum_taxes": book["cum_taxes"],
        "equity_low": book["cash"] + book["position_value"] + book["adverse"],
        "in_position": quantity != 0,
    }, index=ts[period_index].rename("timestamp"))
    trades_df = pd.DataFrame(trades, columns=_TRADE_COLUMNS)
    orders_df = pd.DataFrame(orders, columns=_ORDER_COLUMNS)
    filled_entries = trades_df.groupby("session").size()
    session_table["trades"] = filled_entries.reindex(session_table.index, fill_value=0)
    return BacktestResult(portfolio, trades_df, orders_df, session_table, config)


def _session_table(data, minute, start, end, flatten_min) -> pd.DataFrame:
    frame = pd.DataFrame({"session": data["session"].to_numpy(),
                          "at_or_after_flatten": minute >= flatten_min})
    grouped = frame.groupby("session")["at_or_after_flatten"]
    table = pd.DataFrame({
        "n_bars": grouped.size(),
        "has_flatten_bar": grouped.any(),
    })
    table["in_period"] = [(start <= d <= end) for d in table.index]
    table["tradable"] = table["in_period"] & table["has_flatten_bar"]
    no_flatten_bar = "no bar at or after flatten time (incomplete data)"
    table["reason"] = np.where(
        ~table["in_period"], "outside the backtest period (warm-up only)",
        np.where(~table["has_flatten_bar"], no_flatten_bar, ""),
    )
    return table


_TRADE_COLUMNS = [
    "session", "direction", "entry_signal_time", "entry_time", "exit_signal_time", "exit_time",
    "quantity", "entry_bar_open", "entry_price", "exit_bar_open", "exit_reference_price",
    "exit_price", "stop_price", "target_price", "gross_pnl", "slippage_cost", "fees", "net_pnl",
    "return_pct", "duration", "bars_held", "exit_reason", "ambiguous_exit",
]
_ORDER_COLUMNS = [
    "signal_time", "side", "action", "status", "reason", "order_type", "fill_time", "quantity",
    "bar_open", "reference_price", "fill_price", "fees", "slippage_cost",
]
