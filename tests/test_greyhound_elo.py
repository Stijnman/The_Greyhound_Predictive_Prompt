import pytest

from edge9000.greyhound_elo import GreyhoundElo


def test_equal_rated_runners_get_equal_probabilities():
    model = GreyhoundElo()
    probabilities = model.predict_win_probabilities(["dog-a", "dog-b", "dog-c", "dog-d"])
    assert probabilities == pytest.approx({
        "dog-a": 0.25,
        "dog-b": 0.25,
        "dog-c": 0.25,
        "dog-d": 0.25,
    })
    assert sum(probabilities.values()) == pytest.approx(1.0)


def test_winner_gains_and_last_place_loses_rating():
    model = GreyhoundElo(k_factor=24)
    before_sum = sum(model.snapshot().values())
    updated = model.update_race({
        "dog-a": 1,
        "dog-b": 2,
        "dog-c": 3,
        "dog-d": 4,
    })
    assert updated["dog-a"] > 1500
    assert updated["dog-d"] < 1500
    assert sum(updated.values()) == pytest.approx(6000.0)
    assert before_sum == 0.0


def test_dead_heat_between_equal_rated_runners_is_neutral():
    model = GreyhoundElo()
    updated = model.update_race({"dog-a": 1, "dog-b": 1})
    assert updated["dog-a"] == pytest.approx(1500.0)
    assert updated["dog-b"] == pytest.approx(1500.0)


def test_rating_advantage_changes_normalised_probabilities():
    model = GreyhoundElo()
    model.update_race({"dog-a": 1, "dog-b": 2})
    probabilities = model.predict_win_probabilities(["dog-a", "dog-b", "dog-c"])
    assert probabilities["dog-a"] > probabilities["dog-b"]
    assert probabilities["dog-b"] > probabilities["dog-c"]
    assert sum(probabilities.values()) == pytest.approx(1.0)


@pytest.mark.parametrize(
    "positions",
    [
        {"dog-a": 1},
        {"dog-a": 1, "dog-b": 0},
        {"dog-a": 1, "dog-a ": 2},
        {"": 1, "dog-b": 2},
    ],
)
def test_invalid_race_data_is_rejected(positions):
    model = GreyhoundElo()
    with pytest.raises(ValueError):
        model.update_race(positions)


def test_duplicate_runner_rejected_for_probability_prediction():
    with pytest.raises(ValueError, match="unique"):
        GreyhoundElo().predict_win_probabilities(["dog-a", "dog-a"])
