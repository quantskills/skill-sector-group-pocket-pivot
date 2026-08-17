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

## Fix round 1

Addressed review findings:

- Fixed-date membership inputs now use `None` for omission, so an explicit empty `set()` remains empty and cannot fall back to the legacy eligible count.
- Added per-signal-day sector and outside eligibility sets to `SectorContext`. Three-day signals are intersected with the eligibility set for their own signal date before current-date membership filtering. Non-empty signal sets without matching eligibility input, or eligibility tuples with the wrong three-day shape, raise `ValueError`.
- Added regressions for explicit empty fixed-date membership, signal-date eligibility counterexample, and missing signal-date eligibility validation.

### Verification

```text
UV_CACHE_DIR=/tmp/pandaaiquant-uv-cache uv run pytest sector-group-pocket-pivot/tests/unit/test_statistics.py sector-group-pocket-pivot/tests/unit/test_sectors.py sector-group-pocket-pivot/tests/unit/test_eligibility.py sector-group-pocket-pivot/tests/integration/test_membership_causality.py -v
21 passed in 3.14s

UV_CACHE_DIR=/tmp/pandaaiquant-uv-cache uv run pytest -q
119 passed in 4.67s

UV_CACHE_DIR=/tmp/pandaaiquant-uv-cache uv run ruff check sector-group-pocket-pivot/src sector-group-pocket-pivot/tests
All checks passed!

UV_CACHE_DIR=/tmp/pandaaiquant-uv-cache uv run mypy --python-version 3.12 sector-group-pocket-pivot/src/sector_group_pocket_pivot/sectors.py sector-group-pocket-pivot/src/sector_group_pocket_pivot/statistics.py
Success: no issues found in 2 source files
```

The repository-wide mypy command remains blocked by pre-existing typing errors in other modules (50 errors across `models.py`, `scoring.py`, `eligibility.py`, `pivots.py`, and `bases.py`); the changed module and its direct statistics dependency type-check cleanly.
