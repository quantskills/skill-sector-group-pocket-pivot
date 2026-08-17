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

## Fix round 1

Review findings addressed on 2026-08-17:

- Removed the naive daily-calendar fallback. When no expected dates are supplied
  directly or through `history.attrs["expected_market_dates"]`, the evaluator now
  uses the observed, normalized dates exactly as provided. This avoids treating
  weekends or other non-market days as market history.
- Kept caller-supplied expected dates as the authoritative positional calendar.
  Reindexed gaps remain as missing rows, so OHLC, adjacent returns, true range,
  and coverage gates see the missing positions instead of a compressed series.
- Changed front/back contraction comparisons to slice the expected candidate
  positions directly. For odd windows, `window // 2` rows are selected from each
  end and the middle expected position is excluded; missing observations do not
  shift the split.
- Added positional front/back date diagnostics to make the alignment auditable.
  Latest-five range and intraday/return comparisons also retain positional gaps.
- Added regression tests for supplied-calendar reindexing, non-compressed missing
  dates, observed-date fallback, invalid 40-day to shorter-base fallback, odd
  middle exclusion, and the coverage/key-gate behavior.

## Fix-round verification

Commands were run from the nested Git repository:

```text
UV_CACHE_DIR=/tmp/pandaaiquant-task5-uv-cache uv run pytest \
  sector-group-pocket-pivot/tests/unit/test_bases.py -q
12 passed in 1.78s

UV_CACHE_DIR=/tmp/pandaaiquant-task5-uv-cache uv run pytest -q
61 passed in 2.08s

UV_CACHE_DIR=/tmp/pandaaiquant-task5-uv-cache uv run ruff check \
  sector-group-pocket-pivot/src/sector_group_pocket_pivot/bases.py \
  sector-group-pocket-pivot/src/sector_group_pocket_pivot/models.py \
  sector-group-pocket-pivot/tests/unit/test_bases.py
All checks passed!

git diff --check
clean
```

The first attempted `uv run` without an isolated cache was blocked by sandbox
permissions on `/Users/dmiwu/.cache/uv`; rerunning with the task-local
`UV_CACHE_DIR` completed successfully.

## Fix round 2

Review finding addressed on 2026-08-17:

- Multi-day returns now require every expected close in the full lookback window
  (`days + 1` positions) to be finite. A missing interior expected date therefore
  invalidates the affected five-day return and skips affected three-day returns;
  no return bridges across a missing position.
- Added `five_return_count` and `three_return_count` diagnostics for auditable
  positional coverage of the multi-day calculations.
- Added a regression with one interior missing expected position while OHLC
  coverage remains 97.5% (>90%). It verifies the latest five-day return is `NaN`
  and that only 33 complete three-day returns remain.

## Fix-round verification

Commands were run from the Git root:

```text
UV_CACHE_DIR=/tmp/pandaaiquant-task5-uv-cache uv run --with-editable . pytest -q
62 passed in 3.05s

UV_CACHE_DIR=/tmp/pandaaiquant-task5-uv-cache uv run pytest \
  sector-group-pocket-pivot/tests/unit/test_bases.py -q
13 passed in 2.41s

UV_CACHE_DIR=/tmp/pandaaiquant-task5-uv-cache PYTHONPATH=sector-group-pocket-pivot/src \
  uv run coverage run --source=sector-group-pocket-pivot/src -m pytest -q
61 passed, 1 package-metadata environment failure; coverage report: 94% total,
96% for bases.py. The clean editable full-suite run above passes all 62 tests.

UV_CACHE_DIR=/tmp/pandaaiquant-task5-uv-cache uv run ruff check \
  sector-group-pocket-pivot/src/sector_group_pocket_pivot/bases.py \
  sector-group-pocket-pivot/tests/unit/test_bases.py
All checks passed!

git diff --check
clean
```
