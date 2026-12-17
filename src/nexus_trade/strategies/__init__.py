"""Trading strategies: one module per strategy, registered with ``@register``.

Every module in this package is imported on first use, so adding a strategy means adding a
file (see ``registry`` for the contract and ``moving_average`` for an example).
"""

import importlib
import pkgutil

from nexus_trade.strategies.registry import (
    SPECS,
    STRATEGIES,
    Strategy,
    StrategySpec,
    check_no_lookahead,
    get_spec,
    get_strategy,
    register,
    resolved_params,
    run_strategy,
    strategy_slug,
)

for _module in pkgutil.iter_modules(__path__):
    if _module.name != "registry":
        importlib.import_module(f"{__name__}.{_module.name}")

from nexus_trade.strategies.moving_average import moving_average_crossover  # noqa: E402

__all__ = [
    "SPECS",
    "STRATEGIES",
    "Strategy",
    "StrategySpec",
    "check_no_lookahead",
    "get_spec",
    "get_strategy",
    "moving_average_crossover",
    "register",
    "resolved_params",
    "run_strategy",
    "strategy_slug",
]
