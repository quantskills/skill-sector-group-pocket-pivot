# Task 12 report

Implemented pipeline orchestration and structured reporting on `main`.

## Delivered

- Added `run_scan()` and typed `ScanResult` orchestration over the existing causal domain modules.
- Added injectable offline fixture-gateway support plus PandaData gateway fallback ordering.
- Added point-in-time calendar, eligibility, membership, indicator, base, pivot, quality, and sector-state flow.
- Added stock rejection records and scan quality metrics.
- Added `references/output.schema.json` with closed-world stable objects and nullable finite numeric fields.
- Added structured sector summaries with count/rate, quality, and statistics evidence classes.
- Added constrained Chinese Markdown rendering with date, coverage, evidence, warnings, and research-only disclaimer.
- Added compatibility properties `sector_code` and `pocket_pivot_count` to `SectorResult`.
- Added fixture integration coverage for resonance, insufficient data, zero market rate, and no-signal runs.
- Added reporting tests for schema validation, mandatory Markdown content, and nonfinite-number rejection.

## Verification

```text
Focused Task 12 tests: 5 passed
Full test suite: 146 passed, 1 skipped
Ruff: All checks passed
Mypy (pipeline/reporting, Python 3.12): Success: no issues found
git diff --check: passed
```

The one skipped test is the existing opt-in PandaData online smoke test.

## Task 12 fix round 2

Fixed historical three-day diffusion eligibility by exposing `eligible_symbols_on_date()`, which reuses the same point-in-time listing-age, risk-status, history, liquidity, suspension, and two-sided-bar gates as current-date eligibility. The pipeline now derives each historical `eligible_sets` entry through that helper instead of checking only for bar existence. Added risk-status counterexamples at both eligibility-unit and pipeline-integration levels.

Verification:

```text
Focused eligibility/sector/pipeline tests: 23 passed
Full test suite: 151 passed, 1 skipped
Ruff: All checks passed
git diff --check: passed
```

## Task 12 fix round 1

Closed the remaining Task 12 pipeline and reporting gaps:

- The fixture pipeline now evaluates the three latest trading dates, derives signal-date eligibility, populates sector/outside three-day signal sets and quality members, and computes the `liquidity_leader_proxy` from prior-20-day mean amount ranks. `THREE_DAY_DIFFUSION` is now reachable through the fixture path.
- Corporate-action mismatches are identified by symbol before alignment, excluded from the decision panel, retained as `CORPORATE_ACTION_MISMATCH` rejection records, and counted in `quality_metrics`.
- Reporting finite-value validation now accepts `numbers.Real` subclasses, including NumPy numeric scalars, and applies `math.isfinite` consistently.
- Added regressions for fixture three-day diffusion, mismatch capture/reporting, and NumPy nonfinite reporting values.

Verification:

```text
Focused Task 12 tests: 8 passed
Full test suite: 149 passed, 1 skipped
Ruff: All checks passed
Mypy (pipeline/reporting, Python 3.12): Success: no issues found in 2 source files
git diff --check: passed
```
