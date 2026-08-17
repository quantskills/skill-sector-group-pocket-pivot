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
