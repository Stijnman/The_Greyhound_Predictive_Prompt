# Data-source and licensing review

**Reviewed: 27 November 2026.** This is a conservative source-selection note, not legal advice. Terms can change; re-check the source terms before acquiring or processing data.

## Greyhound racing

### TrapStats

- Its published data page says the formerly free 90-day CSV sample stopped being published in November 2026. Files already downloaded retain their stated CC BY 4.0 licence.
- Current full-history and live API/file access is licensed. The provider distinguishes research use from redistribution and model-training rights.
- The provider also reports that none of its tested strategies beat the starting-price market in its nine-month test, and that its own model was less well calibrated than the market. This is the provider's report about its own tests, not proof that every possible model must fail.

References:
- https://trapstats.co.uk/en/data
- https://trapstats.co.uk/en/api
- https://trapstats.co.uk/en/help/how-predictions-work

### Greyhound Racing API

- Its public documentation describes a free-key endpoint for yesterday's settled results.
- Historical results from 1 January 2020 are described as requiring an archive pass.
- A yesterday-only free feed is useful for checking ingestion, but not enough to train and validate a durable model across seasons.

Reference:
- https://greyhoundracingapi.com/documentation/results

## Football results and odds

### Football-Data.co.uk

- The site publishes historical Belgian Jupiler League match results, statistics and odds in CSV format.
- Its data overview says the free files are intended for private individuals, not commercial or data-training products using automated bots, scrapers or AI.
- This project therefore does not automatically download or train on those files. Obtain written permission or use a dataset whose licence explicitly permits the intended automated model-training use.

References:
- https://www.football-data.co.uk/belgiumm.php
- https://www.football-data.co.uk/data

## Historical odds

The Odds API documents historical odds snapshots, but states that historical data is available on paid usage plans. It is not treated as a free historical source.

Reference:
- https://the-odds-api.com/historical-odds-data/

## Current project decision

No external historical dataset is currently connected. The repository contains synthetic fixtures only. Do not treat synthetic fixtures as evidence of predictive performance.

The next valid routes are:
1. Import a historical CSV the user already owns or is licensed to use.
2. Obtain a written data licence that permits private model training and the required storage.
3. Use a free endpoint only for pipeline smoke tests and clearly label its limited time coverage.

Do not scrape around access controls, reuse data outside its licence, or claim a model has an edge before a proper chronological out-of-sample test.
