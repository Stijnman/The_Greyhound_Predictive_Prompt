"""Transparent multi-runner Elo baseline for greyhound race rankings.

The model is deliberately simple and must be calibrated on a chronological holdout
before its softmax outputs are interpreted as reliable probabilities.
"""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from math import exp, isfinite, log


class GreyhoundElo:
    """Pairwise Elo ratings updated from complete finishing orders."""

    _LOG_10 = log(10.0)

    def __init__(self, initial_rating: float = 1500.0, k_factor: float = 24.0) -> None:
        if not isfinite(initial_rating):
            raise ValueError("initial_rating must be finite")
        if not isfinite(k_factor) or k_factor <= 0:
            raise ValueError("k_factor must be finite and positive")
        self.initial_rating = float(initial_rating)
        self.k_factor = float(k_factor)
        self._ratings: dict[str, float] = {}

    def rating(self, dog_id: str) -> float:
        """Return a dog's current rating without changing model state."""
        self._validate_dog_id(dog_id)
        return self._ratings.get(dog_id, self.initial_rating)

    def predict_win_probabilities(self, dog_ids: Sequence[str]) -> dict[str, float]:
        """Return field-normalised rating probabilities (uncalibrated baseline)."""
        if len(dog_ids) < 2:
            raise ValueError("a race must contain at least two runners")
        if len(set(dog_ids)) != len(dog_ids):
            raise ValueError("dog_ids must be unique within a race")
        for dog_id in dog_ids:
            self._validate_dog_id(dog_id)

        ratings = {dog_id: self.rating(dog_id) for dog_id in dog_ids}
        max_rating = max(ratings.values())
        strengths = {
            dog_id: exp((value - max_rating) * self._LOG_10 / 400.0)
            for dog_id, value in ratings.items()
        }
        total_strength = sum(strengths.values())
        return {
            dog_id: strength / total_strength
            for dog_id, strength in strengths.items()
        }

    def update_race(self, finishing_positions: Mapping[str, int]) -> dict[str, float]:
        """Update ratings after a settled race, using pairwise finishing order.

        Equal positions are treated as dead heats. Call races strictly in
        chronological order; never update from an unsettled or future result.
        """
        if len(finishing_positions) < 2:
            raise ValueError("a settled race needs at least two runners")
        for dog_id, position in finishing_positions.items():
            self._validate_dog_id(dog_id)
            if isinstance(position, bool) or not isinstance(position, int) or position < 1:
                raise ValueError("finishing positions must be positive integers")
            self._ratings.setdefault(dog_id, self.initial_rating)

        dog_ids = list(finishing_positions)
        race_size = len(dog_ids)
        pair_k = self.k_factor / (race_size - 1)
        deltas = {dog_id: 0.0 for dog_id in dog_ids}
        before = {dog_id: self._ratings[dog_id] for dog_id in dog_ids}

        for index, dog_a in enumerate(dog_ids):
            for dog_b in dog_ids[index + 1:]:
                rating_a = before[dog_a]
                rating_b = before[dog_b]
                exponent = (rating_b - rating_a) * self._LOG_10 / 400.0
                if exponent >= 50:
                    expected_a = 0.0
                elif exponent <= -50:
                    expected_a = 1.0
                else:
                    expected_a = 1.0 / (1.0 + exp(exponent))

                position_a = finishing_positions[dog_a]
                position_b = finishing_positions[dog_b]
                actual_a = (
                    1.0 if position_a < position_b
                    else 0.0 if position_a > position_b
                    else 0.5
                )
                delta = pair_k * (actual_a - expected_a)
                deltas[dog_a] += delta
                deltas[dog_b] -= delta

        for dog_id, delta in deltas.items():
            self._ratings[dog_id] += delta
        return {dog_id: self._ratings[dog_id] for dog_id in dog_ids}

    def snapshot(self) -> dict[str, float]:
        """Return a stable copy of all ratings learned so far."""
        return dict(sorted(self._ratings.items()))

    @staticmethod
    def _validate_dog_id(dog_id: str) -> None:
        if not isinstance(dog_id, str) or not dog_id.strip():
            raise ValueError("dog_id must be a non-empty string")
        if dog_id != dog_id.strip():
            raise ValueError("dog_id must not contain surrounding whitespace")
