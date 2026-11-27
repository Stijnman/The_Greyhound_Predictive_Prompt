# Project Edge 9000

A research-first sports probability and value-analysis engine. The initial implementation is deliberately **paper-trading only**: it does not place bets, connect to bwin, promise profit, or treat estimated probabilities as facts.

## Current implementation

- Validated decimal odds, implied probabilities and two-way de-vigging.
- Expected-value and Kelly arithmetic helpers.
- Strict prediction ledger with timezone validation and a pre-event timestamp guard.
- CSV ingestion with required-column checks and duplicate-ID rejection.
- Chronological train/test splitting (no random shuffling).
- Settled-ledger metrics: Brier score, log loss, flat-unit ROI, price CLV and calibration summaries.
- Deterministic event-cluster bootstrap ROI interval; suppressed below 30 settled independent events.
- CLI: `edge9000 evaluate examples/synthetic_predictions.csv`.
- Automated tests and GitHub Actions CI.

## Quick start

```bash
python -m pip install -e ".[dev]"
pytest -q
edge9000 evaluate examples/synthetic_predictions.csv
```

The example CSV is explicitly **synthetic test data**. It is not historical evidence and must never be cited as model performance.

## Research protocol

1. Obtain licensed or otherwise lawfully usable historical event, participant and odds data.
2. Keep raw source payloads, retrieval timestamps and immutable odds snapshots.
3. Build sport-specific features that existed before each event.
4. Split chronologically by event time; use rolling-origin / walk-forward validation.
5. Compare model predictions with de-vigged market probabilities.
6. Evaluate Brier score, log loss, calibration, flat-stake ROI, price CLV, drawdown and uncertainty.
7. Segment by sport, competition, market and odds range; account for correlated selections.
8. Require robust out-of-sample results over multiple periods before considering any real-money use.

## Data contract and source rights

See [docs/data-contract.md](docs/data-contract.md) and [docs/DATA_SOURCES_AND_RIGHTS.md](docs/DATA_SOURCES_AND_RIGHTS.md). No licensed historical dataset or live provider is connected yet. A prediction is rejected if its capture timestamp is not timezone-aware or is not earlier than event start. Pending rows remain in the ledger but do not enter settled metrics. Pushes, voids, dead heats and other non-binary settlement cases need sport-specific normalisation; they must not be silently treated as losses.

## Important limits

- No live data provider or historical database is connected yet.
- No sport-specific model has been trained or validated.
- No profitable edge has been demonstrated.
- Kelly calculations are mathematical diagnostics only and are unsafe when probabilities are poorly estimated.
- The €9,000 figure is an aspiration, not a forecast or achievable guarantee.

The system should prefer no prediction over unsupported confidence and should never chase losses, use martingales, automate deposits or place wagers.
