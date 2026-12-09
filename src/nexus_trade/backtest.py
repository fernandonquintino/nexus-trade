"""Bar-by-bar intraday backtesting engine for B3 cash equities (long-only, flat overnight).

Execution model (also documented in README "Execution assumptions"):

1. The signal of bar t is read at the close of bar t. The resulting market order fills at
   the OPEN of the next bar, with adverse slippage (buy above, sell below the open) and
   fees on both sides. A signal never fills on the bar that produced it.
2. Entries fill only if the next bar belongs to the same session, follows without a
   missing candle, starts before ``entry_cutoff``, the session is tradable and inside
   [start, end]. Otherwise the order is cancelled and logged with the reason.
   Signals never carry over to another session.
3. Exits fill at the open of the next available bar of the same session.
4. Open positions are liquidated at the open of the first bar at or after
   ``flatten_time`` (exit reason ``session_close``).
5. A session is tradable only if its data contains a bar at or after ``flatten_time``,
   so a liquidation price exists. Holding a position at a session's last bar raises.
6. Quantity is chosen at decision time from the signal bar's close: the largest multiple
   of ``lot_size`` whose cost, including fees and slippage, fits in
   ``cash * capital_allocation``. At the fill, it is reduced if the actual cost exceeds the
   available cash, or the order is cancelled. Cash never goes negative; no leverage.
7. Bars before ``start`` only warm up indicators: no orders, no portfolio rows.
"""

import math
from dataclasses import dataclass
from datetime import date, time

import numpy as np
import pandas as pd

from nexus_trade.data import infer_timeframe
from nexus_trade.market import STANDARD_LOT

BUY, SELL = 1, -1


@dataclass(frozen=True)
class CostModel:
    """Execution costs, applied to every executed order (entry and exit).

    fixed_per_order:  BRL per order (e.g. brokerage).
    proportional_bps: basis points of traded value (e.g. B3 fees).
    slippage_bps:     adverse price move versus the bar open, in basis points.
    """

    fixed_per_order: float
    proportional_bps: float
    slippage_bps: float

    def __post_init__(self):
        if min(self.fixed_per_order, self.proportional_bps, self.slippage_bps) < 0:
            raise ValueError("costs must be non-negative")

    def fees(self, traded_value: float) -> float:
        return self.fixed_per_order + traded_value * self.proportional_bps / 10_000

    def fill_price(self, bar_open: float, side: int) -> float:
        return bar_open * (1 + side * self.slippage_bps / 10_000)


@dataclass(frozen=True)
class BacktestConfig:
    initial_capital: float
    costs: CostModel
    capital_allocation: float = 0.95
    lot_size: int = STANDARD_LOT
    start: date | str | None = None
    end: date | str | None = None
    entry_cutoff: time | str = "16:30"
    flatten_time: time | str = "16:45"

    def __post_init__(self):
        if self.initial_capital <= 0:
            raise ValueError("initial_capital must be positive")
        if not 0 < self.capital_allocation <= 1:
            raise ValueError("capital_allocation must be in (0, 1]; leverage is not supported")
        if not isinstance(self.lot_size, int) or self.lot_size < 1:
            raise ValueError("lot_size must be a positive integer")
        if _as_time(self.entry_cutoff) > _as_time(self.flatten_time):
            raise ValueError("entry_cutoff must not be later than flatten_time")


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
    """Largest multiple of lot_size with quantity*price + fees <= budget."""
    per_share = price * (1 + costs.proportional_bps / 10_000)
    shares = (budget - costs.fixed_per_order) / per_share
    if shares <= 0:
        return 0
    return math.floor(shares / lot_size) * lot_size


def run_backtest(
    data: pd.DataFrame, signals: pd.Series | pd.DataFrame, config: BacktestConfig
) -> BacktestResult:
    """Simulate the strategy signals on clean bars from ``prepare_data``."""
    if isinstance(signals, pd.DataFrame):
        signals = signals["signal"]
    if "session" not in data.columns:
        raise ValueError("data must come from prepare_data (missing 'session' column)")
    if not signals.index.equals(data.index):
        raise ValueError("signals must have the same index as data")
    if not signals.isin([-1, 0, 1]).all():
        raise ValueError("signals must be -1, 0 or 1")

    costs = config.costs
    ts = data.index
    n = len(data)
    sessions = data["session"].to_numpy()
    opens = data["open"].to_numpy(dtype=float)
    closes = data["close"].to_numpy(dtype=float)
    sig = signals.to_numpy(dtype=int)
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

    def cancel(signal_index: int, side: int, reason: str) -> None:
        orders.append({
            "signal_time": ts[signal_index], "side": "buy" if side == BUY else "sell",
            "status": "cancelled", "reason": reason, "fill_time": pd.NaT, "quantity": 0,
            "bar_open": np.nan, "fill_price": np.nan, "fees": 0.0, "slippage_cost": 0.0,
        })

    def fill(i: int, side: int, quantity: int, reason: str, signal_index: int | None) -> dict:
        nonlocal cash, cum_fees, cum_slippage
        price = costs.fill_price(opens[i], side)
        value = quantity * price
        fees = costs.fees(value)
        slippage = quantity * abs(price - opens[i])
        cash += -value - fees if side == BUY else value - fees
        cum_fees += fees
        cum_slippage += slippage
        order = {
            "signal_time": ts[signal_index] if signal_index is not None else pd.NaT,
            "side": "buy" if side == BUY else "sell", "status": "filled", "reason": reason,
            "fill_time": ts[i], "quantity": quantity, "bar_open": opens[i],
            "fill_price": price, "fees": fees, "slippage_cost": slippage,
        }
        orders.append(order)
        return order

    def close_position(i: int, reason: str, signal_index: int | None) -> None:
        nonlocal position, realized
        p = position
        exit_order = fill(i, SELL, p["quantity"], reason, signal_index)
        net = p["quantity"] * exit_order["fill_price"] - exit_order["fees"] - p["cost_basis"]
        realized += net
        trades.append({
            "session": sessions[i],
            "entry_signal_time": p["signal_time"],
            "entry_time": p["entry_time"],
            "exit_signal_time": exit_order["signal_time"],
            "exit_time": ts[i],
            "quantity": p["quantity"],
            "entry_bar_open": p["entry_bar_open"],
            "entry_price": p["entry_price"],
            "exit_bar_open": opens[i],
            "exit_price": exit_order["fill_price"],
            "gross_pnl": p["quantity"] * (opens[i] - p["entry_bar_open"]),
            "slippage_cost": p["entry_slippage"] + exit_order["slippage_cost"],
            "fees": p["entry_fees"] + exit_order["fees"],
            "net_pnl": net,
            "return_pct": net / p["cost_basis"],
            "duration": ts[i] - p["entry_time"],
            "bars_held": i - p["entry_index"],
            "exit_reason": reason,
        })
        position = None

    for i in range(n):
        # 1) Execute the order decided at the previous bar's close, at this bar's open.
        if pending is not None:
            request, pending = pending, None
            j, side = request["signal_index"], request["side"]
            same_session = sessions[i] == sessions[j]
            if side == SELL:
                if not same_session:  # cannot happen: positions are flat at session end
                    raise RuntimeError(f"exit order crossed sessions at {ts[i]}")
                close_position(i, "signal", j)
            elif not same_session:
                cancel(j, BUY, "signal on the session's last bar (signals do not carry overnight)")
            elif ts[i] - ts[j] != timeframe:
                cancel(j, BUY, "next candle missing (no execution on missing data)")
            elif minute[i] >= cutoff_min:
                cancel(j, BUY, "execution bar at or after the entry cutoff")
            else:
                price = costs.fill_price(opens[i], BUY)
                quantity = request["quantity"]
                if quantity * price + costs.fees(quantity * price) > cash:
                    quantity = _affordable_quantity(cash, price, costs, config.lot_size)
                if quantity == 0:
                    cancel(j, BUY, "insufficient capital at execution price")
                else:
                    order = fill(i, BUY, quantity, "signal", j)
                    position = {
                        "signal_time": ts[j], "entry_time": ts[i], "entry_index": i,
                        "quantity": quantity, "entry_bar_open": opens[i],
                        "entry_price": order["fill_price"], "entry_fees": order["fees"],
                        "entry_slippage": order["slippage_cost"],
                        "cost_basis": quantity * order["fill_price"] + order["fees"],
                    }

        # 2) Mandatory intraday liquidation.
        if position is not None and minute[i] >= flatten_min:
            close_position(i, "session_close", None)

        # 3) Mark to market at the close.
        quantity_held = position["quantity"] if position else 0
        if in_period[i]:
            position_value = quantity_held * closes[i]
            rows.append({
                "timestamp": ts[i], "session": sessions[i], "close": closes[i], "cash": cash,
                "quantity": quantity_held, "position_value": position_value,
                "equity": cash + position_value,
                "unrealized_pnl": position_value - position["cost_basis"] if position else 0.0,
                "realized_pnl": realized, "cum_fees": cum_fees, "cum_slippage": cum_slippage,
                "in_position": quantity_held > 0,
            })
        if position is not None and last_of_session[i]:
            raise RuntimeError(f"position still open at the end of session {sessions[i]}")

        # 4) Decide at the close: signals become orders for the next bar.
        if not in_period[i] or sig[i] == 0:
            continue
        if sig[i] == SELL and position is not None:
            pending = {"signal_index": i, "side": SELL}
        elif sig[i] == BUY and position is None:
            if not tradable[sessions[i]]:
                cancel(i, BUY, f"session not tradable: {session_table.at[sessions[i], 'reason']}")
                continue
            estimate = costs.fill_price(closes[i], BUY)
            budget = cash * config.capital_allocation
            quantity = _affordable_quantity(budget, estimate, costs, config.lot_size)
            if quantity == 0:
                cancel(i, BUY, "insufficient capital for one lot")
            else:
                pending = {"signal_index": i, "side": BUY, "quantity": quantity}

    if pending is not None:
        cancel(pending["signal_index"], pending["side"], "no bar left to execute")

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
    "session", "entry_signal_time", "entry_time", "exit_signal_time", "exit_time", "quantity",
    "entry_bar_open", "entry_price", "exit_bar_open", "exit_price", "gross_pnl",
    "slippage_cost", "fees", "net_pnl", "return_pct", "duration", "bars_held", "exit_reason",
]
_ORDER_COLUMNS = [
    "signal_time", "side", "status", "reason", "fill_time", "quantity", "bar_open",
    "fill_price", "fees", "slippage_cost",
]
