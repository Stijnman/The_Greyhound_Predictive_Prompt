"""Chronological evaluation utilities for pre-registered binary-market predictions."""
from __future__ import annotations

import csv
import json
from dataclasses import asdict, dataclass
from datetime import datetime
from math import log
from pathlib import Path
from typing import Any


def _parse_timestamp(value: str, field: str) -> datetime:
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError(f"{field} must be an ISO-8601 timestamp") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError(f"{field} must include a timezone offset")
    return parsed


@dataclass(frozen=True)
class Prediction:
    prediction_id: str
    event_id: str
    sport: str
    competition: str
    market: str
    selection: str
    bookmaker: str
    captured_at: datetime
    event_start: datetime
    odds: float
    estimated_probability: float
    outcome: int | None
    closing_odds: float | None = None
    model_version: str = "unknown"

    def __post_init__(self) -> None:
        required = (
            "prediction_id", "event_id", "sport", "competition",
            "market", "selection", "bookmaker", "model_version",
        )
        for field in required:
            if not getattr(self, field).strip():
                raise ValueError(f"{field} must not be empty")
        for field in ("captured_at", "event_start"):
            value = getattr(self, field)
            if value.tzinfo is None or value.utcoffset() is None:
                raise ValueError(f"{field} must be timezone-aware")
        if self.captured_at >= self.event_start:
            raise ValueError("prediction must be captured before event_start")
        if self.odds <= 1 or not self.odds < float("inf"):
            raise ValueError("odds must be finite and greater than 1")
        if not 0 <= self.estimated_probability <= 1:
            raise ValueError("estimated_probability must be between 0 and 1")
        if self.outcome not in (None, 0, 1):
            raise ValueError("outcome must be blank/pending, 0/loss or 1/win")
        if self.closing_odds is not None and (
            self.closing_odds <= 1 or not self.closing_odds < float("inf")
        ):
            raise ValueError("closing_odds must be finite and greater than 1")


@dataclass(frozen=True)
class EvaluationReport:
    total_predictions: int
    settled_predictions: int
    pending_predictions: int
    brier_score: float | None
    log_loss: float | None
    flat_stake_roi: float | None
    mean_price_clv: float | None
    average_predicted_probability: float | None
    observed_win_rate: float | None


def load_predictions_csv(path: str | Path) -> list[Prediction]:
    """Load a timestamped CSV. Timestamps must include timezone information."""
    rows: list[Prediction] = []
    seen_ids: set[str] = set()
    required = {
        "prediction_id", "event_id", "sport", "competition", "market",
        "selection", "bookmaker", "captured_at", "event_start", "odds",
        "estimated_probability", "outcome", "closing_odds", "model_version",
    }
    with Path(path).open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        missing = required - set(reader.fieldnames or [])
        if missing:
            raise ValueError(f"CSV missing required columns: {', '.join(sorted(missing))}")
        for line_number, row in enumerate(reader, start=2):
            try:
                prediction_id = row["prediction_id"].strip()
                if prediction_id in seen_ids:
                    raise ValueError(f"duplicate prediction_id: {prediction_id}")
                seen_ids.add(prediction_id)
                outcome_text = row["outcome"].strip().lower()
                outcome = None if outcome_text in ("", "pending", "na") else int(outcome_text)
                closing_text = row["closing_odds"].strip()
                rows.append(Prediction(
                    prediction_id=prediction_id,
                    event_id=row["event_id"].strip(),
                    sport=row["sport"].strip().lower(),
                    competition=row["competition"].strip(),
                    market=row["market"].strip(),
                    selection=row["selection"].strip(),
                    bookmaker=row["bookmaker"].strip(),
                    captured_at=_parse_timestamp(row["captured_at"], "captured_at"),
                    event_start=_parse_timestamp(row["event_start"], "event_start"),
                    odds=float(row["odds"]),
                    estimated_probability=float(row["estimated_probability"]),
                    outcome=outcome,
                    closing_odds=float(closing_text) if closing_text else None,
                    model_version=row["model_version"].strip() or "unknown",
                ))
            except (TypeError, ValueError) as exc:
                raise ValueError(f"Invalid CSV row {line_number}: {exc}") from exc
    return rows


def evaluate_predictions(predictions: list[Prediction]) -> EvaluationReport:
    """Evaluate settled binary predictions; pending entries are excluded from metrics."""
    settled = [item for item in predictions if item.outcome is not None]
    pending = len(predictions) - len(settled)
    if not settled:
        return EvaluationReport(len(predictions), 0, pending, None, None, None, None, None, None)

    eps = 1e-15
    brier = sum(
        (item.estimated_probability - int(item.outcome)) ** 2 for item in settled
    ) / len(settled)
    log_loss = -sum(
        int(item.outcome) * log(max(item.estimated_probability, eps))
        + (1 - int(item.outcome)) * log(max(1 - item.estimated_probability, eps))
        for item in settled
    ) / len(settled)
    net_units = sum(
        item.odds - 1 if item.outcome == 1 else -1 for item in settled
    )
    clv_values = [
        item.odds / item.closing_odds - 1
        for item in settled if item.closing_odds is not None
    ]
    return EvaluationReport(
        total_predictions=len(predictions),
        settled_predictions=len(settled),
        pending_predictions=pending,
        brier_score=brier,
        log_loss=log_loss,
        flat_stake_roi=net_units / len(settled),
        mean_price_clv=(sum(clv_values) / len(clv_values)) if clv_values else None,
        average_predicted_probability=(
            sum(item.estimated_probability for item in settled) / len(settled)
        ),
        observed_win_rate=sum(int(item.outcome) for item in settled) / len(settled),
    )


def chronological_split(
    predictions: list[Prediction], train_fraction: float = 0.7
) -> tuple[list[Prediction], list[Prediction]]:
    """Split by event start time; no random shuffling and no temporal overlap."""
    if not 0 < train_fraction < 1:
        raise ValueError("train_fraction must be strictly between 0 and 1")
    ordered = sorted(predictions, key=lambda item: item.event_start)
    split_at = int(len(ordered) * train_fraction)
    if split_at < 1 or split_at >= len(ordered):
        raise ValueError("at least two predictions are required for a chronological split")
    train, test = ordered[:split_at], ordered[split_at:]
    if max(item.event_start for item in train) > min(item.event_start for item in test):
        raise RuntimeError("chronological split invariant violated")
    return train, test


def report_json(report: EvaluationReport) -> str:
    """Stable JSON representation suitable for CLI output and CI artifacts."""
    return json.dumps(asdict(report), indent=2, sort_keys=True)
