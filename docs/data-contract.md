# Data contract: timestamped predictions

The engine currently accepts a local CSV ledger. It does not scrape bookmaker pages, connect to bwin, place wagers, or supply real-time odds. A provider adapter can be added later without changing this contract.

## Required columns

| Column | Meaning |
|---|---|
| prediction_id | Unique immutable ID for this prediction |
| event_id | Stable event identifier from the chosen data source |
| sport | Normalised sport name |
| competition | League, tour or competition |
| market | Market type, e.g. match winner |
| selection | Selected outcome |
| bookmaker | Source of the quoted decimal odds |
| captured_at | Timestamp when probability and odds were recorded |
| event_start | Scheduled event start |
| odds | Decimal odds captured at prediction time |
| estimated_probability | Model probability between 0 and 1 |
| outcome | Blank for pending, 1 for win, 0 for loss |
| closing_odds | Optional final available decimal price for the same selection |
| model_version | Immutable model/version identifier |

Timestamps must be ISO-8601 with an explicit UTC offset (for example `2026-11-27T18:30:00Z`). The ingestion layer rejects naive timestamps and any prediction recorded at or after event start. Pushes, voids, dead heats and non-binary settlement cases must be normalised by a sport-specific adapter before entering this binary-market evaluator; do not silently label them as losses.

## Data integrity rules

- Store the original provider payload and retrieval timestamp separately when a provider adapter is introduced.
- Never overwrite an earlier odds snapshot. Append a new row with a new prediction ID.
- Record model version, feature cutoff and source for every prediction.
- Do not use closing odds, final lineups, results or post-event statistics as pre-event model features.
- Keep competitions and market definitions consistent across train/test periods.
- Split by distinct event time, keeping every market/selection for the same event in the same partition. The evaluator rejects inconsistent scheduled start times for a repeated event ID.
- Deduplicate by prediction ID; preserve event ID for grouping related markets.
- Keep pending predictions in the ledger but exclude them from settled performance metrics.

## Evaluation definitions

- Brier score: mean squared error of the probability forecast; lower is better.
- Log loss: penalises confident incorrect predictions; lower is better.
- Flat-stake ROI: net result assuming one unit staked on every settled prediction, divided by settled count.
- Price CLV: `captured_odds / closing_odds - 1`; positive means the captured price was larger than the closing price for the same selection. This is a price comparison, not proof of predictive skill.
- 95% ROI uncertainty: deterministic event-cluster bootstrap, resampling whole `event_id` groups to avoid treating multiple selections from one event as independent. The engine suppresses the interval below 30 settled event clusters.

Metrics are descriptive. A small or selected sample is not evidence of a durable edge. Reports must always show sample size and uncertainty intervals before any conclusions.
