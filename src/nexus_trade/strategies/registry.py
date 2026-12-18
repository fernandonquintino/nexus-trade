"""Strategy contract, registry, report slugs and the look-ahead check.

A strategy is a plain function ``strategy(data, **params) -> DataFrame`` that:

* receives clean OHLCV bars (see ``nexus_trade.data``),
* returns a DataFrame on the same index with any indicator columns (used for charts)
  and an integer ``signal`` column: ``1`` = go long, ``-1`` = go short where the instrument
  allows it (e.g. WIN futures) or exit long otherwise (cash equities), ``0`` = nothing.
  A strategy may instead return a ``target`` column (+1 long, -1 short, 0 flat, NaN = keep)
  to express "exit to flat" explicitly; the engine then ignores ``signal``.
  Optional boolean ``exit_long`` / ``exit_short`` columns close only a position of that
  direction (mean reversion: "exit the long when price is back at the mean"); an exit takes
  priority over an entry on the same bar, so exits never reverse implicitly.
* uses, for the value at bar *t*, only information available at the close of bar *t*.

Strategies know nothing about orders, sizing, costs or capital: the backtesting engine
decides whether and when a signal becomes an order (always at a *later* bar).

To add a strategy, create a module in ``nexus_trade/strategies/`` and decorate the function
with ``@register(...)``; every module of the package is imported automatically.
"""

import inspect
from collections.abc import Callable
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

Strategy = Callable[..., pd.DataFrame]


@dataclass(frozen=True)
class StrategySpec:
    """A registered strategy and what the reports need to describe it.

    name:          registry key (``run_strategy("moving_average_crossover", ...)``).
    slug_prefix:   start of report file names (``moving_average``).
    description:   plain-language description of the rules, used in reports.
    abbreviations: parameter name -> short label used in report file names.
    execution:     engine rules this strategy is defined with, used as ``Experiment`` defaults:
                   ``entries_only_when_flat``, ``max_entries_per_session``,
                   ``stop_loss_points``, ``take_profit_points``, ``max_holding_minutes``.
    min_bars:      (resolved params, bar length in minutes) -> bars a session needs up to and
                   including its first possible signal bar, when indicators restart every
                   session (feasibility checks); None = no such limit.
    """

    name: str
    func: Strategy
    slug_prefix: str
    description: str
    abbreviations: dict[str, str] = field(default_factory=dict)
    execution: dict = field(default_factory=dict)
    min_bars: Callable[[dict, int], int | None] | None = None


STRATEGIES: dict[str, Strategy] = {}
SPECS: dict[str, StrategySpec] = {}


EXECUTION_KEYS = {"entries_only_when_flat", "max_entries_per_session", "stop_loss_points",
                  "take_profit_points", "max_holding_minutes"}


def register(name: str, slug_prefix: str, description: str,
             abbreviations: dict[str, str] | None = None, execution: dict | None = None,
             min_bars: Callable[[dict, int], int | None] | None = None,
             ) -> Callable[[Strategy], Strategy]:
    """Decorator: register a strategy function under ``name``."""
    unknown = set(execution or {}) - EXECUTION_KEYS
    if unknown:
        raise ValueError(f"strategy {name!r}: unknown execution settings {sorted(unknown)}")
    def decorator(func: Strategy) -> Strategy:
        if name in SPECS and SPECS[name].func is not func:
            raise ValueError(f"strategy {name!r} is already registered")
        abbreviations_ = dict(abbreviations or {})
        params = [p for p in inspect.signature(func).parameters if p != "data"]
        missing = [p for p in params if p not in abbreviations_]
        if missing:
            raise ValueError(f"strategy {name!r}: no abbreviation for parameters {missing}")
        SPECS[name] = StrategySpec(name, func, slug_prefix, inspect.cleandoc(description),
                                   abbreviations_, dict(execution or {}), min_bars)
        STRATEGIES[name] = func
        return func
    return decorator


def get_strategy(strategy: str | Strategy) -> Strategy:
    """Look up a registered strategy by name, or return a callable unchanged."""
    if callable(strategy):
        return strategy
    try:
        return STRATEGIES[strategy]
    except KeyError:
        available = sorted(STRATEGIES)
        raise ValueError(f"Unknown strategy {strategy!r}; available: {available}") from None


def get_spec(strategy: str | Strategy) -> StrategySpec:
    """The registered spec of a strategy given by name or function."""
    if callable(strategy):
        for spec in SPECS.values():
            if spec.func is strategy:
                return spec
        raise ValueError(f"{getattr(strategy, '__name__', strategy)!r} is not registered; "
                         "decorate it with @register(...)")
    get_strategy(strategy)  # raises a helpful error for unknown names
    return SPECS[strategy]


def resolved_params(strategy: str | Strategy, params: dict) -> dict:
    """All parameters in signature order, with defaults filled in."""
    signature = inspect.signature(get_strategy(strategy))
    bound = signature.bind_partial(None, **params)
    bound.apply_defaults()
    return {k: v for k, v in bound.arguments.items() if k != "data"}


def strategy_slug(strategy: str | Strategy, params: dict) -> str:
    """Report file stem, e.g. ``moving_average_sw_9_lw_21`` (``_rs`` if reset_each_session).

    Every parameter appears in signature order with defaults filled in, as ``abbr_value``;
    booleans appear as a bare ``abbr`` only when True.
    """
    spec = get_spec(strategy)
    parts = [spec.slug_prefix]
    for name, value in resolved_params(spec.func, params).items():
        abbr = spec.abbreviations[name]
        if isinstance(value, bool):
            if value:
                parts.append(abbr)
        else:
            text = f"{value:g}" if isinstance(value, float) else str(value)
            parts.append(f"{abbr}_{text.replace('.', 'p').replace('-', 'm')}")
    return "_".join(parts)


def run_strategy(strategy: str | Strategy, data: pd.DataFrame, params: dict) -> pd.DataFrame:
    """Run a strategy and check that its output follows the contract."""
    out = get_strategy(strategy)(data, **params)
    if not isinstance(out, pd.DataFrame) or "signal" not in out.columns:
        raise ValueError("a strategy must return a DataFrame with a 'signal' column")
    if not out.index.equals(data.index):
        raise ValueError("strategy output must use the same index as the input data")
    if not out["signal"].isin([-1, 0, 1]).all():
        raise ValueError("signal values must be -1, 0 or 1")
    if "target" in out.columns and not out["target"].dropna().isin([-1, 0, 1]).all():
        raise ValueError("target values must be -1, 0, 1 or NaN")
    for column in ("exit_long", "exit_short"):
        if column in out.columns and (out[column].dtype != bool):
            raise ValueError(f"{column} must be a boolean column")
    return out


def check_no_lookahead(
    strategy: str | Strategy, data: pd.DataFrame, params: dict, n_checks: int = 25
) -> int:
    """Detect look-ahead bias by re-running the strategy on truncated histories.

    For evenly spaced cut points k, the strategy is run on ``data[:k]`` and its output
    must equal the full-history output on those same rows. Any difference means a value
    at some bar depended on later bars. Returns the number of cut points checked;
    raises ``AssertionError`` on the first violation.
    """
    full = run_strategy(strategy, data, params)
    cuts = np.unique(np.linspace(2, len(data), num=min(n_checks, len(data) - 1), dtype=int))
    for k in cuts:
        partial = run_strategy(strategy, data.iloc[:k], params)
        expected = full.iloc[:k]
        try:
            pd.testing.assert_frame_equal(partial, expected, check_dtype=False)
        except AssertionError as exc:
            raise AssertionError(
                f"Look-ahead detected: output up to {data.index[k - 1]} changes when later "
                f"bars are added.\n{exc}"
            ) from None
    return len(cuts)
