# Validation analysis report

## Status

- Offline deterministic validation: available through `scripts/validate.py --offline`.
- Manual human review: **UNVERIFIED**; no completed reviewer sample is recorded.
- Online PandaData validation: **UNVERIFIED_NOT_RUN**; no online credentials or network run is claimed.
- Community/independent replication: **UNVERIFIED**.

## Sampling contract

The Task 18 sample generator declares 20 trading days × 20 stocks per day
(400 stock-day rows) and 60 industry-date combinations. These are fixture
coverage targets, not observations of live market data. Review templates must
be completed and retained before calculating agreement. Agreement is exact
nonblank reference/manual label matches divided by comparable rows; `PASS`
requires at least 95%, while zero reviewed rows remains `UNVERIFIED`.

No 95% agreement claim is made in this report. Offline fixture output does not
establish live-data freshness, manual correctness, community acceptance,
execution feasibility, predictive performance, endorsement, or investment
usefulness. This repository is research and education material, not investment
advice and not a return guarantee.
