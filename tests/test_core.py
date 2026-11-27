import pytest

from edge9000.core import (
    PaperBet,
    devig_two_way,
    evaluate_ledger,
    expected_value,
    full_kelly_fraction,
    implied_probability,
)


def test_implied_probability():
    assert implied_probability(2.0) == pytest.approx(0.5)


def test_devig_two_way():
    a, b = devig_two_way(1.8, 2.0)
    assert a + b == pytest.approx(1.0)
    assert a == pytest.approx((1 / 1.8) / ((1 / 1.8) + (1 / 2.0)))


def test_expected_value():
    assert expected_value(0.55, 2.0) == pytest.approx(0.10)


def test_kelly_zero_when_no_edge():
    assert full_kelly_fraction(0.5, 2.0) == 0.0


def test_ledger_metrics():
    result = evaluate_ledger([
        PaperBet(10, 2.0, 1),
        PaperBet(10, 2.0, 0),
    ])
    assert result.bets == 2
    assert result.total_staked == 20
    assert result.net_profit == 0
    assert result.roi == 0
    assert result.max_drawdown == 10


@pytest.mark.parametrize("odds", [1.0, 0.0, -2.0, float("inf")])
def test_invalid_odds_rejected(odds):
    with pytest.raises(ValueError):
        implied_probability(odds)
