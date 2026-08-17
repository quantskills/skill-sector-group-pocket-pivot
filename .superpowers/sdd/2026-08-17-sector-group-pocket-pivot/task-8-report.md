# Task 8 implementation report

Date: 2026-08-17
Scope: deterministic stock-level pocket-pivot quality scoring

## Delivered

- Added `scoring.py` with:
  - bounded piecewise-linear interpolation for monotonic and peaked node sequences;
  - approved volume mappings and 60%/40% component weighting;
  - approved CLV, body-gain, and upper-shadow mappings with 50%/30%/20% weighting;
  - approved ATR, return-volatility, intraday-range, and latest-range contraction mappings;
  - approved MA10, MA20, and base-position mappings with 35%/35%/30% weighting;
  - empirical current-amount and prior-MA20-amount percentiles, capped at 250 preceding observations;
  - the required minimum of 20 valid observations for each liquidity percentile;
  - six-decimal component/internal-total rounding, two-decimal `display_total`, and A/B/C/WEAK grading.
- Added focused unit tests for interpolation nodes, midpoint behavior, clamping, peaked mappings, all component weights, grade boundaries, negative MA extensions, and insufficient liquidity history.
- Added Hypothesis/property coverage for interpolation score bounds across monotonic and peaked mappings.
- Added `QualityComponents.display_total` while preserving the existing frozen model and field contract.

## TDD evidence

- Wrote the requested focused tests before adding the scorer.
- RED checkpoint: the focused command failed during collection with `ModuleNotFoundError` for the missing `sector_group_pocket_pivot.scoring` module.
- GREEN checkpoint: focused scoring/property suite reached 13 passed after implementation and expectation correction.

## Verification

- `UV_CACHE_DIR=/tmp/pocket-pivot-uv-cache uv run pytest sector-group-pocket-pivot/tests/unit/test_scoring.py sector-group-pocket-pivot/tests/property/test_score_bounds.py -v`
  - `13 passed`
- `UV_CACHE_DIR=/tmp/pocket-pivot-uv-cache uv run pytest -q`
  - `106 passed`
- `UV_CACHE_DIR=/tmp/pocket-pivot-uv-cache uv run ruff check sector-group-pocket-pivot/src sector-group-pocket-pivot/tests`
  - `All checks passed!`
- `git diff --check`
  - passed
- `uv run mypy sector-group-pocket-pivot/src/sector_group_pocket_pivot/scoring.py`
  - blocked by installed NumPy stubs using Python 3.12-only syntax while the project declares Python 3.10; no scorer diagnostic was reached.

## Self-review

- Confirmed raw volume/amount are used for liquidity and volume scoring; adjusted prices/indicators are used for returns and price-quality components.
- Confirmed the signal day is excluded from the maximum down-volume comparison.
- Confirmed percentile history excludes the current row and is limited to the latest 250 preceding valid observations.
- Confirmed insufficient liquidity history returns a bounded zero liquidity component rather than fabricating a percentile.
- Confirmed all mapped components and the weighted total remain in `[0, 100]` under the configured node bounds.
- Confirmed the change is limited to Task 8 scorer/tests plus the display accessor required by the existing `QualityComponents` model.

## Notes

The environment could not initialize uv’s default cache under the restricted filesystem. Verification used `/tmp/pocket-pivot-uv-cache`; no credentials, network calls, or unrelated project files were involved.

## Task 8 fix round 1

Date: 2026-08-17

### Review finding addressed

- Added the separate approved `prior_volume_nodes` mapping (`1.2→50`, `1.5→75`, `2.0→100`) and routed it only to the prior-MA20-volume ratio. The max-down-volume ratio continues to use `volume_nodes` (`1.0→50`, `1.2→70`, `1.5→90`, `2.0→100`).
- Added tests for intermediate prior-volume ratios at `1.35` (`62.5`) and `1.75` (`87.5`), plus a score-level regression that distinguishes the mappings.

### Verification

- `UV_CACHE_DIR=/tmp/pocket-pivot-uv-cache uv run pytest sector-group-pocket-pivot/tests/unit/test_config.py::test_defaults_encode_approved_contract sector-group-pocket-pivot/tests/unit/test_scoring.py::test_prior_volume_interpolation_matches_intermediate_approved_boundaries sector-group-pocket-pivot/tests/unit/test_scoring.py::test_prior_volume_ratio_uses_separate_mapping -q`
  - `4 passed`
- `UV_CACHE_DIR=/tmp/pocket-pivot-uv-cache uv run pytest -q`
  - `109 passed in 3.38s`
- `UV_CACHE_DIR=/tmp/pocket-pivot-uv-cache uv run ruff check sector-group-pocket-pivot/src sector-group-pocket-pivot/tests`
  - `All checks passed!`
- `git diff --check`
  - passed
