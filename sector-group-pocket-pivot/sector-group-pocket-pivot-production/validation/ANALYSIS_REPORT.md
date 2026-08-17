# Validation analysis report

## Status

- Offline deterministic validation: available through `scripts/validate.py --offline`.
- Manual human review: **NOT_RUN**; no completed reviewer sample is recorded.
- Online PandaData validation: **NOT_RUN**; no online credentials or network run is claimed.
- Community/independent replication: **NOT_RUN**.

## Sampling contract

The Task 18 sample generator declares 20 trading days × 20 stocks per day
(400 stock-day rows) and 60 distinct industry-date combinations across 3
distinct industries. The fixture shape cannot support 30 distinct industries;
3 is the exact supported minimum. These are fixture coverage targets, not
observations of live market data. Review templates must be completed and
retained before calculating agreement. Agreement is `sum(matches) /
sum(reviewed)` over reviewed rows only. `PASS` requires all 400 stock rows and
all 30 industry-date combinations plus at least 95% agreement for both; an
incomplete review is `INCOMPLETE`, and no review file is `NOT_RUN`.

Rule provenance is `v1.0.0`; data provenance is `panda-data-v1`; the fixture
data date is `20260130`. Generated templates carry `calculated`, `manual`,
`reviewed`, `matches`, `notes`, `rule_version`, and `data_date`.

No 95% agreement claim is made in this report. Offline fixture output does not
establish live-data freshness, manual correctness, community acceptance,
execution feasibility, predictive performance, endorsement, or investment
usefulness. This repository is research and education material, not investment
advice and not a return guarantee.
