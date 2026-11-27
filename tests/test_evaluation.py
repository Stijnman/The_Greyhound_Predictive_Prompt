from dataclasses import replace
from datetime import UTC, datetime, timedelta
from math import log

import pytest

from edge9000.evaluation import (
    Prediction,
    chronological_split,
    evaluate_predictions,
    load_predictions_csv,
    report_json,
)


def make_prediction(index, days, probability, odds, outcome, closing=None):
    start = datetime(2026, 1, 1, tzinfo=UTC) + timedelta(days=days)
    return Prediction(
        prediction_id=f"p-{index}",
        event_id=f"e-{index}",
        sport="football",
        competition="test league",
        market="match winner",
        selection="home",
        bookmaker="synthetic-book",
        captured_at=start - timedelta(hours=2),
        event_start=start,
        odds=odds,
        estimated_probability=probability,
        outcome=outcome,
        closing_odds=closing,
        model_version="test-1",
    )


def test_evaluation_metrics_and_clv():
    rows = [
        make_prediction(1, 1, 0.6, 2.0, 1, 1.8),
        make_prediction(2, 2, 0.4, 2.0, 0),
        make_prediction(3, 3, 0.7, 2.0, None),
    ]
    report = evaluate_predictions(rows)
    assert report.total_predictions == 3
    assert report.settled_predictions == 2
    assert report.pending_predictions == 1
    assert report.brier_score == pytest.approx(0.16)
    assert report.log_loss == pytest.approx(-log(0.6))
    assert report.flat_stake_roi == pytest.approx(0.0)
    assert report.mean_price_clv == pytest.approx((2.0 / 1.8) - 1.0)
    assert report.average_predicted_probability == pytest.approx(0.5)
    assert report.observed_win_rate == pytest.approx(0.5)


def test_empty_settled_ledger_has_no_fake_metrics():
    report = evaluate_predictions([make_prediction(1, 1, 0.55, 1.9, None)])
    assert report.settled_predictions == 0
    assert report.brier_score is None
    assert report.flat_stake_roi is None


def test_rejects_prediction_at_or_after_event_start():
    start = datetime(2026, 1, 1, tzinfo=UTC)
    with pytest.raises(ValueError, match="before event_start"):
        Prediction(
            prediction_id="p", event_id="e", sport="tennis", competition="x",
            market="winner", selection="A", bookmaker="book",
            captured_at=start, event_start=start, odds=2.0,
            estimated_probability=0.5, outcome=None,
        )


def test_rejects_naive_datetime():
    start = datetime(2026, 1, 1)
    with pytest.raises(ValueError, match="timezone-aware"):
        Prediction(
            prediction_id="p", event_id="e", sport="tennis", competition="x",
            market="winner", selection="A", bookmaker="book",
            captured_at=start, event_start=start + timedelta(hours=1),
            odds=2.0, estimated_probability=0.5, outcome=None,
        )


def test_chronological_split_is_ordered():
    rows = [
        make_prediction(3, 3, 0.5, 2.0, 1),
        make_prediction(1, 1, 0.5, 2.0, 0),
        make_prediction(2, 2, 0.5, 2.0, 1),
        make_prediction(4, 4, 0.5, 2.0, 0),
    ]
    train, test = chronological_split(rows, 0.5)
    assert [row.event_id for row in train] == ["e-1", "e-2"]
    assert [row.event_id for row in test] == ["e-3", "e-4"]


def test_csv_loader_requires_timezone_and_deduplicates(tmp_path):
    csv_file = tmp_path / "predictions.csv"
    csv_file.write_text(
        "prediction_id,event_id,sport,competition,market,selection,bookmaker,"
        "captured_at,event_start,odds,estimated_probability,outcome,closing_odds,model_version\n"
        "p1,e1,football,league,winner,home,book,"
        "2026-01-01T10:00:00Z,2026-01-01T12:00:00Z,2.1,0.52,1,2.0,m1\n",
        encoding="utf-8",
    )
    rows = load_predictions_csv(csv_file)
    assert len(rows) == 1
    assert rows[0].estimated_probability == pytest.approx(0.52)
    assert '"settled_predictions": 1' in report_json(evaluate_predictions(rows))

    csv_file.write_text(
        csv_file.read_text(encoding="utf-8") +
        "p1,e2,football,league,winner,home,book,"
        "2026-01-01T10:00:00Z,2026-01-01T12:00:00Z,2.1,0.52,0,2.0,m1\n",
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="duplicate prediction_id"):
        load_predictions_csv(csv_file)


def test_roi_uncertainty_requires_independent_event_sample():
    rows = [
        make_prediction(index, index, 0.52, 2.0, index % 2, 1.95)
        for index in range(1, 31)
    ]
    report = evaluate_predictions(rows)
    assert report.independent_event_clusters == 30
    assert report.roi_ci95_lower is not None
    assert report.roi_ci95_upper is not None
    assert report.roi_ci95_lower <= report.roi_ci95_upper


def test_small_sample_does_not_get_misleading_roi_interval():
    rows = [make_prediction(index, index, 0.52, 2.0, index % 2) for index in range(1, 10)]
    report = evaluate_predictions(rows)
    assert report.roi_ci95_lower is None
    assert report.roi_ci95_upper is None


def test_chronological_split_keeps_all_markets_for_same_event_together():
    rows = [
        make_prediction(1, 1, 0.55, 2.0, 1),
        make_prediction(2, 2, 0.55, 2.0, 0),
        make_prediction(3, 3, 0.55, 2.0, 1),
        make_prediction(4, 4, 0.55, 2.0, 0),
    ]
    rows.append(replace(rows[0], prediction_id="p-1-total", market="total_goals"))
    train, test = chronological_split(rows, 0.5)
    train_ids = {row.prediction_id for row in train}
    test_ids = {row.prediction_id for row in test}
    assert {"p-1", "p-1-total"} <= train_ids
    assert "p-1" not in test_ids
    assert "p-1-total" not in test_ids


def test_chronological_split_rejects_moving_event_start_for_same_event():
    rows = [
        make_prediction(1, 1, 0.55, 2.0, 1),
        replace(make_prediction(2, 2, 0.55, 2.0, 0), event_id="e-1"),
        make_prediction(3, 3, 0.55, 2.0, 1),
    ]
    with pytest.raises(ValueError, match="inconsistent event_start"):
        chronological_split(rows, 0.5)
