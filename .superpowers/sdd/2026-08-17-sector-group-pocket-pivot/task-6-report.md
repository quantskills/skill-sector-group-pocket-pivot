# Task 6 implementation report

Date: 2026-08-17
Scope: point-in-time stock eligibility and Shenwan Level-2 membership reconstruction

## Delivered

- Added `active_l2_memberships(members, analysis_date)`.
  - Uses the half-open interval `in_date <= analysis_date < out_date`.
  - Treats null `out_date` as open-ended.
  - Normalizes compact and ISO dates to normalized pandas timestamps.
  - Rejects multiple active L2 rows for the same stock with `DataContractError` instead of double-counting.
  - Returns deterministic stock/L2 ordering.
- Added `eligible_symbols(...)` returning `(eligible_symbol_list, rejection_table)`.
  - Restricts the universe to the analysis-date trade list.
  - Applies listing and delisting dates without backfilling current status into history.
  - Reconstructs risk-warning state from status changes available on or before the analysis date, including add/remove transitions.
  - Applies listing-age and valid-price-history requirements using the supplied trading calendar.
  - Rejects missing analysis bars, suspension, non-positive volume/amount, and one-price bars.
  - Emits stable `reason_code` values in a deterministic rejection table.

## Tests and TDD evidence

- Added unit coverage for exclusive out dates, future membership non-backfill, duplicate active memberships, listing/delisting, risk-warning, suspension, one-price, and history gates.
- Added an integration causality test proving a future membership is absent at an earlier analysis date.
- Wrote tests before the implementation and ran the requested focused suite red: collection failed with the expected missing `eligibility` module.
- Focused suite after implementation: 5 passed.
- Full suite: 67 passed.
- Ruff check on the changed source and tests: passed.
- `git diff --check`: passed.

## Notes

The first pytest invocation could not initialize uv's default home-directory cache under the restricted environment; reruns used `UV_CACHE_DIR=/tmp/pandaaiquant-uv-cache`. This did not affect test collection or project files.

## Fix round 1

Date: 2026-08-17

Review findings addressed:

- `_point_symbols` now requires a `date` column and raises `DataContractError` for missing or invalid trade-list dates; it never falls back to an undated universe.
- Valid historical bars are filtered to `listed_date <= bar_date <= analysis_date`, preventing pre-listing rows from satisfying the history gate.
- Risk-status events on the same date are sorted by a canonical removal-before-addition ordering plus event text, making reconstruction independent of input row order.
- Added regression tests for ST removal, future status/panel rows, same-day status row-order invariance, missing trade-list date column/value, and listing-bounded valid history.

Verification:

- `UV_CACHE_DIR=/tmp/pandaaiquant-uv-cache uv run pytest sector-group-pocket-pivot/tests/unit/test_eligibility.py sector-group-pocket-pivot/tests/integration/test_membership_causality.py -v`
  - `11 passed in 1.38s`
- `UV_CACHE_DIR=/tmp/pandaaiquant-uv-cache uv run pytest -q`
  - `73 passed in 2.48s`
- `UV_CACHE_DIR=/tmp/pandaaiquant-uv-cache uv run ruff check sector-group-pocket-pivot/src/sector_group_pocket_pivot/eligibility.py sector-group-pocket-pivot/tests/unit/test_eligibility.py sector-group-pocket-pivot/tests/integration/test_membership_causality.py`
  - `All checks passed!`
- `git diff --check`
  - passed
