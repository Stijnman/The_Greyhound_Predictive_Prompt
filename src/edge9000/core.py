"""Transparent probability, expected-value and paper-ledger primitives.

These functions are arithmetic helpers, not a source of predictive probabilities.
"""
from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from math import isfinite


def _probability(value: float, name: str = "probability") -> float:
    if not isfinite(value) or not 0.0 <= value <= 1.0:
        raise ValueError(f"{name} must be finite and between 0 and 1")
    return value


def implied_probability(decimal_odds: float) -> float:
    """Raw bookmaker implied probability; includes margin."""
    if not isfinite(decimal_odds) or decimal_odds <= 1.0:
        raise ValueError("decimal_odds must be finite and greater than 1")
    return 1.0 / decimal_odds


def devig_two_way(odds_a: float, odds_b: float) -> tuple[float, float]:
    """Proportional-margin removal for a two-outcome market."""
    a, b = implied_probability(odds_a), implied_probability(odds_b)
    total = a + b
    return a / total, b / total


def expected_value(probability: float, decimal_odds: float) -> float:
    """Expected net return per unit stake, assuming a binary win/loss market."""
    p = _probability(probability)
    implied_probability(decimal_odds)  # validates odds
    return p * decimal_odds - 1.0


def full_kelly_fraction(probability: float, decimal_odds: float) -> float:
    """Non-negative full-Kelly fraction; extremely sensitive to probability error."""
    p = _probability(probability)
    implied_probability(decimal_odds)
    b = decimal_odds - 1.0
    return max(0.0, (p * decimal_odds - 1.0) / b)


@dataclass(frozen=True)
class PaperBet:
    """One pre-registered binary-market prediction."""
    stake: float
    decimal_odds: float
    outcome: int  # 1 = win, 0 = loss

    def __post_init__(self) -> None:
        if not isfinite(self.stake) or self.stake <= 0:
            raise ValueError("stake must be finite and positive")
        implied_probability(self.decimal_odds)
        if self.outcome not in (0, 1):
            raise ValueError("outcome must be 0 or 1")

    @property
    def profit(self) -> float:
        return self.stake * (self.decimal_odds - 1.0) if self.outcome else -self.stake


@dataclass(frozen=True)
class LedgerSummary:
    bets: int
    total_staked: float
    net_profit: float
    roi: float
    max_drawdown: float


def evaluate_ledger(bets: Iterable[PaperBet]) -> LedgerSummary:
    """Evaluate settled paper bets in chronological order."""
    rows = list(bets)
    staked = sum(b.stake for b in rows)
    profit = sum(b.profit for b in rows)
    equity = peak = drawdown = 0.0
    for bet in rows:
        equity += bet.profit
        peak = max(peak, equity)
        drawdown = max(drawdown, peak - equity)
    return LedgerSummary(
        bets=len(rows),
        total_staked=staked,
        net_profit=profit,
        roi=(profit / staked) if staked else 0.0,
        max_drawdown=drawdown,
    )
