"""Gains and losses per period: hand-computed sums, groupings and the chart."""

from datetime import date

import pandas as pd
import pytest

from nexus_trade.metrics import PERIODS, gains_losses
from nexus_trade.report_figures import gains_losses_chart

DAYS = [date(2024, 11, 4), date(2024, 11, 29), date(2024, 12, 2), date(2025, 1, 6),
        date(2025, 4, 1), date(2025, 7, 1)]
TRADES = pd.DataFrame(
    [(DAYS[0], 100.0), (DAYS[0], -40.0), (DAYS[1], -10.0), (DAYS[3], 25.0), (DAYS[3], 0.0),
     (DAYS[5], -70.0)], columns=["session", "net_pnl"])


def test_months_add_wins_and_losses_apart():
    t = gains_losses(TRADES, DAYS)
    assert t.index.tolist() == ["2024-11", "2024-12", "2025-01", "2025-04", "2025-07"]
    assert t["gains"].tolist() == [100, 0, 25, 0, 0]
    assert t["losses"].tolist() == [-50, 0, 0, 0, -70]
    assert t["net"].tolist() == [50, 0, 25, 0, -70]
    assert t["trades"].tolist() == [3, 0, 2, 0, 1]  # a month without trades stays, at zero
    assert t["start"].tolist() == [DAYS[0], DAYS[2], DAYS[3], DAYS[4], DAYS[5]]


@pytest.mark.parametrize("by, labels, net", [
    ("week", ["2024-11-04", "2024-11-25", "2024-12-02", "2025-01-06", "2025-03-31",
              "2025-06-30"], [60, -10, 0, 25, 0, -70]),
    ("quarter", ["2024Q4", "2025Q1", "2025Q2", "2025Q3"], [50, 25, 0, -70]),
    ("half", ["2024H2", "2025H1", "2025H2"], [50, 25, -70]),
    ("year", ["2024", "2025"], [50, -45]),
    (lambda d: "before" if d < date(2025, 1, 1) else "after", ["before", "after"], [50, -45]),
])
def test_other_periods(by, labels, net):
    t = gains_losses(TRADES, DAYS, by)
    assert t.index.tolist() == labels and t["net"].tolist() == net
    assert (t["gains"] + t["losses"]).tolist() == net


def test_order_does_not_depend_on_the_input():
    shuffled = gains_losses(TRADES.iloc[::-1], DAYS[::-1])
    pd.testing.assert_frame_equal(shuffled, gains_losses(TRADES, DAYS))


def test_no_trades_and_bad_input():
    empty = gains_losses(TRADES.iloc[:0], DAYS)
    assert len(empty) == 5 and not empty[["gains", "losses", "net", "trades"]].to_numpy().any()
    with pytest.raises(ValueError, match="by must be one of"):
        gains_losses(TRADES, DAYS, "decade")
    with pytest.raises(ValueError, match="outside"):
        gains_losses(TRADES, DAYS[1:])


def test_chart_is_written_for_every_period(tmp_path):
    for by in PERIODS:
        t = gains_losses(TRADES, DAYS, by)
        one = gains_losses_chart({"A": t}, "One", tmp_path / f"{by}.png", by)
        assert one.stat().st_size > 5000
    shorter = gains_losses(TRADES.iloc[:3], DAYS[:2])  # a strategy that stopped early
    path = gains_losses_chart({"A": gains_losses(TRADES, DAYS), "B": shorter}, "Two",
                              tmp_path / "two.png", split=date(2025, 1, 1))
    assert path.stat().st_size > 5000
