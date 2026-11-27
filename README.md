# Project Edge 9000

A research-first, multi-sport probability and value-analysis engine. It does **not** place bets, promise profit, or treat model probabilities as facts. Initial operation is paper trading only.

## Objectives
- Analyse football, tennis, basketball and ice hockey as separate model domains.
- Compare independently estimated probabilities with decimal odds.
- Account for bookmaker margin using market-implied probabilities.
- Record predictions before outcomes and evaluate out-of-sample performance.
- Promote no model to real-money use without robust, independently verified evidence.

## Current implementation
- Decimal-odds validation and implied probability.
- Two-way market de-vigging.
- Expected value and fractional-Kelly sizing calculations.
- Strict paper-bet ledger evaluation with ROI and drawdown.
- Unit tests for core calculations.

## Non-negotiable research rules
1. Chronological train/validation/test splits; never random-shuffle time series.
2. Features must be available at prediction time. No result leakage.
3. Store timestamped odds snapshots and immutable predictions.
4. Report calibration (Brier score/log loss), ROI, closing-line value, sample size and uncertainty.
5. Segment performance by sport, league, market and odds band.
6. Do not infer a profitable edge from a small sample.
7. No martingale, loss chasing, automated deposits or automated wagering.

## Quick start
```bash
python -m pip install -e ".[dev]"
pytest
```

## Core formulas
For decimal odds O and estimated win probability p:
- Implied probability: 1 / O
- Expected return per unit stake: p * O - 1
- Two-way de-vigged probability: (1/O1) / ((1/O1) + (1/O2))
- Full Kelly fraction: (p*O - 1) / (O - 1), floored at zero

Kelly is highly sensitive to probability error. The engine defaults to zero staking recommendation; sizing is a research output only and must not be interpreted as a recommendation to gamble.

## Status
Research scaffold only. No historical data ingestion, sport-specific model, live odds feed, or verified predictive edge has been implemented yet.