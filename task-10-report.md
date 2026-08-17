# Task 10 report

Implemented group strength scoring and fixed-cohort event-study metrics on `main`.

## Delivered

- Added `GroupScoreContext`, `GroupScore`, `average_rank_percentile`, and `score_group`.
- Applied the approved group weights: trigger rate 0.30, market excess 0.25, median quality 0.20, breadth 0.15, and price confirmation 0.10.
- Added rate-multiple and `-log10(p)` market-excess scoring, singleton rank percentile behavior of 50, breadth scoring, and the three-component price confirmation aggregate.
- Added `EventStudyContext`, `EventStudyResult`, and `evaluate_event` for fixed event-date cohorts.
- Added equal-weight industry returns, all-A returns, excess return, win rate, maximum adverse excursion, sample size, and per-horizon coverage for exact 1/5/10/20-day endpoints.
- Missing endpoint prices are excluded; no forward fill is performed.
- Added unit and causality tests proving future price rows can change forward metrics without changing the event-date cohort.

## Verification

```text
Focused tests: 6 passed
Full test suite: 125 passed
Ruff: All checks passed
Mypy event_study.py: Success: no issues found
```

The existing repository-wide typing debt remains in the pre-existing `PivotContext`/pandas annotations in `scoring.py`; it was not expanded into unrelated refactoring.

## Task 10 fix round 1

Addressed review findings:

- `market_excess` is now exactly `0.60 * rate_score + 0.40 * p_score`, with `p_score = clip(-log10(p) / 3, 0, 1) * 100`.
- Breadth is now exactly `0.60 * current_participation + 0.40 * three_day_coverage`.
- Price confirmation is now exactly `0.40 / 0.30 / 0.30` across its three components.
- Event horizons select the nth observed trading-date endpoint after the event; calendar offsets are not used.
- An omitted all-A benchmark is explicitly unavailable: all-A and excess returns are `None`, never industry-price reuse.
- Added regression tests for all four formulas, weekend endpoint selection, missing benchmarks, and future-price causality.

## Fix-round verification

```text
UV_CACHE_DIR=/tmp/pandaaiquant-uv-cache uv run pytest sector-group-pocket-pivot/tests/unit/test_group_scoring.py sector-group-pocket-pivot/tests/unit/test_event_study.py sector-group-pocket-pivot/tests/integration/test_event_study_causality.py -q
9 passed in 1.38s

UV_CACHE_DIR=/tmp/pandaaiquant-uv-cache uv run ruff check sector-group-pocket-pivot/src sector-group-pocket-pivot/tests
All checks passed!

UV_CACHE_DIR=/tmp/pandaaiquant-uv-cache uv run pytest sector-group-pocket-pivot/tests -q
128 passed in 4.92s

## Task 10 fix round 2

Addressed the remaining scoring review findings:

- Fisher `p=0` now uses `max(p, 1e-12)` before `-log10` scoring, so the clipped p-score is 100.
- Current participation is normalized against the specified 30% target before the 60/40 breadth blend; both breadth components are scored on the 0–100 scale.
- Added edge regressions for zero Fisher p-values and participation below, at, and above the target.
```
