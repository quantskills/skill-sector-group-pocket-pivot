# Task 4 Report: Compute causal indicators

## Status

DONE_WITH_CONCERNS

Implementation commit: pending until final verification and commit.

## Implementation summary

Implemented `add_indicators(panel, atr_window=20)` in
`sector-group-pocket-pivot/src/sector_group_pocket_pivot/indicators.py`.

- Sorts input by `(symbol, date)` using a stable sort and returns a fresh zero-based index.
- Computes adjusted returns and true range from the prior adjusted close within each symbol.
- Computes groupwise `atr20`, prior ATR percentage, `ma10`, and `ma20` with causal rolling windows.
- Computes `prior_volume_ma20` and `prior_amount_ma20` by shifting raw liquidity before the 20-day roll, excluding the current row.
- Computes `intraday_range`, `close_location`, `body_gain`, and `upper_shadow_ratio` from the current bar and prior close where required.
- Keeps indicator state isolated at symbol boundaries and preserves all original columns.

## RED evidence

Command:

```text
UV_CACHE_DIR=/tmp/pandaaiquant-uv-cache uv run pytest sector-group-pocket-pivot/tests/unit/test_indicators.py sector-group-pocket-pivot/tests/integration/test_indicator_causality.py -v
```

Result: collection failed with the expected missing implementation:

```text
collected 0 items / 2 errors
ModuleNotFoundError: No module named 'sector_group_pocket_pivot.indicators'
```

After the first implementation pass, the focused tests reached execution with `4 passed, 1 failed`; the remaining failure was a direct floating-point equality assertion for `0.2`. The test was corrected to use `pytest.approx`, without changing production behavior.

## GREEN and verification evidence

Focused Task 4 tests:

```text
UV_CACHE_DIR=/tmp/pandaaiquant-uv-cache uv run pytest sector-group-pocket-pivot/tests/unit/test_indicators.py sector-group-pocket-pivot/tests/integration/test_indicator_causality.py -v
```

Result: `5 passed in 1.49s`.

Full package test suite:

```text
UV_CACHE_DIR=/tmp/pandaaiquant-uv-cache uv run pytest sector-group-pocket-pivot/tests -q
```

Result: `49 passed in 2.22s`.

Static checks:

```text
UV_CACHE_DIR=/tmp/pandaaiquant-uv-cache uv run ruff check --fix sector-group-pocket-pivot/src/sector_group_pocket_pivot/indicators.py sector-group-pocket-pivot/tests/unit/test_indicators.py sector-group-pocket-pivot/tests/integration/test_indicator_causality.py
UV_CACHE_DIR=/tmp/pandaaiquant-uv-cache uv run mypy --python-version 3.12 sector-group-pocket-pivot/src/sector_group_pocket_pivot/indicators.py
git diff --check
```

Results: Ruff fixed two import-order issues and then reported no remaining issues; mypy reported `Success: no issues found in 1 source file`; `git diff --check` reported no errors.

## Changed files

- `sector-group-pocket-pivot/src/sector_group_pocket_pivot/indicators.py`
- `sector-group-pocket-pivot/tests/unit/test_indicators.py`
- `sector-group-pocket-pivot/tests/integration/test_indicator_causality.py`
- This report

## Self-review

- Confirmed true range uses the previous adjusted close rather than raw `pre_close` or a cross-symbol value.
- Confirmed liquidity means are shifted before rolling; tests include a large current-day liquidity spike that does not affect its own prior mean.
- Confirmed the deterministic fixture builder has two symbols, fixed dates, valid OHLC ranges, and deterministic liquidity values.
- Confirmed replaying the first 120 rows from the full two-symbol panel matches indicators computed from that prefix alone.
- Confirmed the first row of every symbol has no prior-dependent return, true range, or prior liquidity mean.
- Confirmed close location and upper-shadow ratios are bounded on valid non-flat bars.
- Confirmed only the three requested implementation/test files and this report are untracked before commit; no pre-existing tracked files were modified.

## Concerns

- The contract names the ATR output `atr20` while allowing `atr_window` for testability; the implementation follows that public column name exactly for all supplied windows.
- Rolling indicators require a complete window (`min_periods=window`), so warm-up rows are `NaN`; this is consistent with the downstream 60-day history/warm-up contract and avoids partial-window thresholds.
- The available runtime is Python 3.12.4 while the package declares Python 3.10+; mypy was run with the environment-compatible `--python-version 3.12` setting, as in the preceding Task 3 report.
