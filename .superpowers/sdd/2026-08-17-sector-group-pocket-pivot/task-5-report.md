# Task 5 Report: Detect the longest valid base

Date: 2026-08-17
Status: implemented

## Scope

Implemented deterministic longest-valid-base evaluation in
`sector-group-pocket-pivot/src/sector_group_pocket_pivot/bases.py` and added the
requested fixture-driven unit coverage in `sector-group-pocket-pivot/tests/`.

## Implementation

- Added `evaluate_candidate(history, analysis_date, window, rules, *, expected_market_dates=None)`.
- Added `find_longest_base(...)`, which evaluates `rules.windows` in their configured
  order and returns the first valid candidate.
- Restricts all input rows to dates strictly before `analysis_date`.
- Supports caller-supplied expected market dates, including `history.attrs["expected_market_dates"]`;
  without a supplied calendar, it uses a deterministic daily calendar to expose gaps.
- Reindexes candidates without forward-filling prices, liquidity, or missing rows.
- Enforces OHLC, adjacent-return, and true-range coverage against `base.min_coverage`.
- Computes and records base high/low/range, adaptive ATR20 range gate, front/back counts,
  ATR ratio, return-volatility ratio, intraday-range ratio, latest-five range ratio,
  contraction flags/count, normalized MA20 OLS slope, five-return gain, and every
  computable three-return gain.
- Uses safe denominator semantics: `0/0` produces `1.0`; nonzero divided by zero
  produces positive infinity and fails the associated gate.
- Keeps all candidate-level diagnostics and validity reasons. If no candidate passes,
  the returned result includes per-window results and `reasons_by_window`.

## Model compatibility

Extended the frozen `BaseResult` with `valid`, `end_date`, `diagnostics`, and
`validity_reasons`, while retaining the original constructor fields. Added the
read-only `length` property used by the task contract. Existing model callers that
construct `BaseResult` with the prior fields remain compatible.

## Tests and fixtures

Added `tests/unit/test_bases.py` covering:

- valid 40-day longest-window selection;
- odd 15-day half comparison with the middle observation excluded;
- no valid base and complete failure diagnostics;
- safe zero-denominator behavior;
- insufficient coverage from missing rows;
- accelerating three-return rejection;
- downtrend MA20-slope rejection;
- strict pre-analysis-date causality.

Added `tests/fixtures/base_cases.csv` with deterministic cases for each scenario.

## Verification

Commands run from the nested Git repository:

```text
UV_CACHE_DIR=/tmp/pandaaiquant-task5-uv-cache uv run pytest -q
57 passed

UV_CACHE_DIR=/tmp/pandaaiquant-task5-uv-cache uv run ruff check \
  sector-group-pocket-pivot/src/sector_group_pocket_pivot/bases.py \
  sector-group-pocket-pivot/src/sector_group_pocket_pivot/models.py \
  sector-group-pocket-pivot/tests/unit/test_bases.py
All checks passed!

git diff --check
clean
```

The configured mypy invocation is currently blocked by the installed NumPy stub:
the environment reports `Type statement is only supported in Python 3.12 and greater`
from `numpy/__init__.pyi` while the project config targets Python 3.10. This is an
environment/dependency compatibility issue, not a reported base-module diagnostic.

## Self-review notes

- No network access, mutable global state, or future rows are used.
- Candidate selection is stable because it uses the immutable configured window order.
- Multi-day return checks preserve missing dates rather than compressing across gaps.
- Existing 57-test suite remains green after the final formula and diagnostics review.
