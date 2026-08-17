# Task 9 report

Implemented ex-sector group statistics and sector-state classification on `main`.

## Delivered

- Added `statistics.py` with ex-sector rates, one-sided `scipy.stats.fisher_exact` significance, rate multiple, JSON-safe zero-market handling, and diagnostic Z-score.
- Added `sectors.py` with daily resonance and three-day diffusion classification.
- Applied the approved thresholds and exact priority:
  `INSUFFICIENT_DATA`, `DAILY_GROUP_RESONANCE`, `THREE_DAY_DIFFUSION`, `NO_SIGNAL`, `LEADER_ISOLATED`, `ISOLATED_PIVOT`, `GROUP_EMERGENCE`.
- Fixed three-day member sets to analysis-date eligible members, de-duplicated signals, computed `new_1/new_2/new_3`, used the approved Fisher table, and exposed `liquidity_leader_proxy` explicitly.
- Extended `SectorResult` with the statistics and diffusion diagnostics needed by the classifier.
- Added focused unit tests for statistics, thresholds, state priority, zero market rate, and diffusion decline behavior.

## Verification

- Focused tests: 7 passed.
- Full test suite: 116 passed.
- Ruff: passed.
- Mypy for new modules: passed.

## Commit

`feat: classify sector pocket pivot resonance`
