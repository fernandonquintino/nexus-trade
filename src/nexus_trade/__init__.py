"""Nexus-Trade: intraday strategy research and backtesting for B3 (stocks and WIN futures)."""

from nexus_trade.backtest import (
    BacktestConfig,
    BacktestResult,
    CostModel,
    run_backtest,
    to_targets,
)
from nexus_trade.data import (
    check_coverage,
    compare_sources,
    load_file,
    load_yahoo,
    parse_timeframe,
    prepare_data,
    resample_ohlcv,
)
from nexus_trade.experiment import Experiment, ExperimentResult, run_experiment, write_report
from nexus_trade.market import CASH_EQUITY, WIN, Instrument
from nexus_trade.metrics import daily_performance, summarize
from nexus_trade.mt5 import continuous_roll_sessions, load_mt5, mt5_diagnostics
from nexus_trade.strategies import STRATEGIES, check_no_lookahead, run_strategy, strategy_slug
from nexus_trade.taxes import day_trade_taxes

__all__ = [
    "CASH_EQUITY",
    "STRATEGIES",
    "WIN",
    "BacktestConfig",
    "BacktestResult",
    "CostModel",
    "Experiment",
    "ExperimentResult",
    "Instrument",
    "check_coverage",
    "check_no_lookahead",
    "compare_sources",
    "continuous_roll_sessions",
    "daily_performance",
    "day_trade_taxes",
    "load_file",
    "load_mt5",
    "load_yahoo",
    "mt5_diagnostics",
    "parse_timeframe",
    "prepare_data",
    "resample_ohlcv",
    "run_backtest",
    "run_experiment",
    "run_strategy",
    "strategy_slug",
    "summarize",
    "to_targets",
    "write_report",
]
