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
8. Optional broker forced close (Clear's "zeragem compulsoria"): if ``broker_close_time`` is set
   and ``flatten_time`` is at or after it, the broker is the one closing the position, so each
   ``session_close`` exit also pays ``forced_close_fee_per_unit`` per share/contract
   (exit reason ``broker_forced_close``). Off by default: the strategy flattens itself first.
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
    instrument: Instrument = CASH_EQUITY
    contracts: int | None = None  # margin-traded only; None: one lot
    forced_close_fee_per_unit: float = 0.0  # e.g. Clear's R$ 20.00 per contract
    broker_close_time: time | str | None = None  # the broker's forced-close cut-off

    def __post_init__(self):
        if self.initial_capital <= 0:
            raise ValueError("initial_capital must be positive")
        if not 0 < self.capital_allocation <= 1:
            raise ValueError("capital_allocation must be in (0, 1]")
        if self.lot_size is not None and (not isinstance(self.lot_size, int) or self.lot_size < 1):
            raise ValueError("lot_size must be a positive integer")
        if _as_time(self.entry_cutoff) > _as_time(self.flatten_time):
            raise ValueError("entry_cutoff must not be later than flatten_time")
        if self.forced_close_fee_per_unit < 0:
            raise ValueError("forced_close_fee_per_unit must be non-negative")
        if self.forced_close_fee_per_unit > 0 and self.broker_close_time is None:
            raise ValueError("forced_close_fee_per_unit needs broker_close_time")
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
    closes = data["close"].to_numpy(dtype=float)
    tgt = targets.to_numpy(dtype=float)
    minute = np.asarray(ts.hour * 60 + ts.minute)
    timeframe = infer_timeframe(data)
    cutoff_min = _minutes(_as_time(config.entry_cutoff))
    flatten_min = _minutes(_as_time(config.flatten_time))
    start = pd.Timestamp(config.start).date() if config.start else sessions[0]
    end = pd.Timestamp(config.end).date() if config.end else sessions[-1]
    in_period = (sessions >= start) & (sessions <= end)
    if not in_period.any():
        raise ValueError(f"no bars between {start} and {end}")

    session_table = _session_table(data, minute, start, end, flatten_min)
    tradable = session_table["tradable"].to_dict()
    last_of_session = np.append(sessions[1:] != sessions[:-1], True)

    cash = float(config.initial_capital)
    position: dict | None = None
    pending: dict | None = None
    realized = cum_fees = cum_slippage = 0.0
    rows, trades, orders = [], [], []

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
            "status": "cancelled", "reason": reason, "fill_time": pd.NaT, "quantity": 0,
            "bar_open": np.nan, "fill_price": np.nan, "fees": 0.0, "slippage_cost": 0.0,
        })

    def fill(i: int, side: int, quantity: int, action: str, reason: str,
             signal_index: int | None) -> dict:
        nonlocal cum_fees, cum_slippage
        price = costs.fill_price(opens[i], side)
        fees = costs.fees(quantity * price * mult, quantity)
        slippage = quantity * abs(price - opens[i]) * mult
        cum_fees += fees
        cum_slippage += slippage
        order = {
            "signal_time": ts[signal_index] if signal_index is not None else pd.NaT,
            "side": side_name(side), "action": action, "status": "filled", "reason": reason,
            "fill_time": ts[i], "quantity": quantity, "bar_open": opens[i],
            "fill_price": price, "fees": fees, "slippage_cost": slippage,
        }
        orders.append(order)
        return order

    def open_position(i: int, j: int, side: int, quantity: int) -> None:
        nonlocal cash, position
        price = costs.fill_price(opens[i], side)
        if margined:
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
        position = {
            "side": side, "signal_time": ts[j], "entry_time": ts[i], "entry_index": i,
            "quantity": quantity, "entry_bar_open": opens[i], "entry_price": order["fill_price"],
            "entry_fees": order["fees"], "entry_slippage": order["slippage_cost"],
            "notional": notional,
        }

    def close_position(i: int, reason: str, signal_index: int | None) -> None:
        nonlocal cash, position, realized, cum_fees
        p = position
        if reason == "session_close" and config.broker_closes:
            reason = "broker_forced_close"
        exit_order = fill(i, -p["side"], p["quantity"], "exit", reason, signal_index)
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
            "exit_price": exit_price,
            "gross_pnl": p["side"] * p["quantity"] * (opens[i] - p["entry_bar_open"]) * mult,
            "slippage_cost": p["entry_slippage"] + exit_order["slippage_cost"],
            "fees": p["entry_fees"] + exit_order["fees"],
            "net_pnl": net,
            "return_pct": net / (p["notional"] + p["entry_fees"]),
            "duration": ts[i] - p["entry_time"],
            "bars_held": i - p["entry_index"],
            "exit_reason": reason,
        })
        position = None

    def plan_quantity(i: int, side: int) -> tuple[int, str]:
        """Quantity for an entry decided at bar i's close (0 with a reason if none)."""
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
                close_position(i, "signal", j)
            if target != FLAT and request["quantity"] > 0:
                if not same_session:
                    cancel(j, target, "signal on the session's last bar "
                                      "(signals do not carry overnight)")
                elif ts[i] - ts[j] != timeframe:
                    cancel(j, target, "next candle missing (no execution on missing data)")
                elif minute[i] >= cutoff_min:
                    cancel(j, target, "execution bar at or after the entry cutoff")
                else:
                    open_position(i, j, target, request["quantity"])

        # 2) Mandatory intraday liquidation.
        if position is not None and minute[i] >= flatten_min:
            close_position(i, "session_close", None)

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
            rows.append({
                "timestamp": ts[i], "session": sessions[i], "close": closes[i], "cash": cash,
                "quantity": held, "position_value": position_value,
                "exposure": abs(held) * closes[i] * mult,
                "equity": cash + position_value, "unrealized_pnl": unrealized_pnl,
                "realized_pnl": realized, "cum_fees": cum_fees, "cum_slippage": cum_slippage,
                "in_position": held != 0,
            })
        if position is not None and last_of_session[i]:
            raise RuntimeError(f"position still open at the end of session {sessions[i]}")

        # 4) Decide at the close: a new target becomes an order for the next bar.
        if not in_period[i] or np.isnan(tgt[i]):
            continue
        desired, held_side = int(tgt[i]), current_side()
        if desired == held_side:
            continue
        if desired == FLAT:
            pending = {"signal_index": i, "target": FLAT, "quantity": 0}
            continue
        if not tradable[sessions[i]]:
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

    portfolio = pd.DataFrame(rows).set_index("timestamp")
    trades_df = pd.DataFrame(trades, columns=_TRADE_COLUMNS)
    orders_df = pd.DataFrame(orders, columns=_ORDER_COLUMNS)
    filled_entries = trades_df.groupby("session").size()
    session_table["trades"] = filled_entries.reindex(session_table.index, fill_value=0)
    return BacktestResult(portfolio, trades_df, orders_df, session_table, config)


def _session_table(data, minute, start, end, flatten_min) -> pd.DataFrame:
    frame = pd.DataFrame({"session": data["session"].to_numpy(), "minute": minute})
    grouped = frame.groupby("session")["minute"]
    table = pd.DataFrame({
        "n_bars": grouped.size(),
        "has_flatten_bar": grouped.max() >= flatten_min,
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
    "quantity", "entry_bar_open", "entry_price", "exit_bar_open", "exit_price", "gross_pnl",
    "slippage_cost", "fees", "net_pnl", "return_pct", "duration", "bars_held", "exit_reason",
]
_ORDER_COLUMNS = [
    "signal_time", "side", "action", "status", "reason", "fill_time", "quantity", "bar_open",
    "fill_price", "fees", "slippage_cost",
]
