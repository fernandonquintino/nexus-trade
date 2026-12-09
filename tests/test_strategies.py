"""Strategy tests: crossover logic and look-ahead detection (synthetic data)."""

import numpy as np
import pandas as pd
import pytest

from conftest import make_session
from nexus_trade.strategies import check_no_lookahead, moving_average_crossover, run_strategy


def test_crossover_signals_on_hand_built_series():
    # short=2, long=3. Closes: falling then rising then falling.
    closes = [10, 9, 8, 7, 8, 9, 10, 9, 8, 7]
    data = make_session(n=len(closes), opens=closes, closes=closes)
    out = moving_average_crossover(data, short_window=2, long_window=3)
    # index:  0    1    2    3    4     5    6    7     8    9
    # sma2:   -  9.5  8.5  7.5  7.5   8.5  9.5  9.5   8.5  7.5
    # sma3:   -    -  9.0  8.0  7.67  8.0  9.0  9.33  9.0  8.0
    # sma2 > sma3 first at index 5 (8.5 > 8.0) -> cross up; back below at index 8 -> cross down.
    assert list(out["signal"]) == [0, 0, 0, 0, 0, 1, 0, 0, -1, 0]
    assert {"sma_2", "sma_3", "signal"} <= set(out.columns)


def test_crossover_rejects_invalid_windows():
    data = make_session()
    with pytest.raises(ValueError):
        moving_average_crossover(data, short_window=21, long_window=9)


def test_crossover_has_no_lookahead():
    rng = np.random.default_rng(42)
    closes = 10 + np.cumsum(rng.normal(0, 0.05, 84))
    data = make_session(opens=closes, closes=closes)
    assert check_no_lookahead(moving_average_crossover, data,
                              {"short_window": 3, "long_window": 8}) > 0


def test_lookahead_check_catches_a_leaky_strategy():
    def peeks_at_next_close(data):
        rising_next = data["close"].shift(-1) > data["close"]  # uses the FUTURE
        return pd.DataFrame({"signal": rising_next.astype(int)}, index=data.index)

    rng = np.random.default_rng(0)
    closes = 10 + np.cumsum(rng.normal(0, 0.05, 84))
    data = make_session(opens=closes, closes=closes)
    with pytest.raises(AssertionError, match="Look-ahead detected"):
        check_no_lookahead(peeks_at_next_close, data, {})


def test_run_strategy_validates_contract():
    data = make_session()
    with pytest.raises(ValueError, match="signal"):
        run_strategy(lambda d: pd.DataFrame({"x": 0}, index=d.index), data, {})
    with pytest.raises(ValueError, match="Unknown strategy"):
        run_strategy("does_not_exist", data, {})
