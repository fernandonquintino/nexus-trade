"""Nexus-Trade: intraday strategy research and backtesting for B3 equities."""

from nexus_trade.backtest import BacktestConfig, BacktestResult, CostModel, run_backtest
from nexus_trade.data import (
    check_coverage,
    compare_sources,
    load_file,
    load_yahoo,
    parse_timeframe,
    prepare_data,
    resample_ohlcv,
)
from nexus_trade.metrics import daily_performance, summarize
from nexus_trade.mt5 import load_mt5, mt5_diagnostics
from nexus_trade.strategies import STRATEGIES, check_no_lookahead, run_strategy

__all__ = [
    "STRATEGIES",
    "BacktestConfig",
    "BacktestResult",
    "CostModel",
    "check_coverage",
    "check_no_lookahead",
    "compare_sources",
    "daily_performance",
    "load_file",
    "load_mt5",
    "load_yahoo",
    "mt5_diagnostics",
    "parse_timeframe",
    "prepare_data",
    "resample_ohlcv",
    "run_backtest",
    "run_strategy",
    "summarize",
]
