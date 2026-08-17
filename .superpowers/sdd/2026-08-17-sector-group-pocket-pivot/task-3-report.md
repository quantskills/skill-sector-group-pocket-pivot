# Task 3 Report: Normalize and align PandaData tables

## Status

DONE_WITH_CONCERNS

Implementation commit: `176c077 feat: normalize and align market data`

## Implementation summary

Implemented strict canonical daily-bar normalization and one-to-one raw/forward-adjusted alignment.

- `normalize_daily()` accepts only `YYYY-MM-DD` and `YYYYMMDD` dates, normalizes them to `datetime64[ns]`, coerces numeric fields, sorts by `(symbol, date)`, and rejects missing keys, duplicate keys, invalid OHLC relationships, nonpositive prices, non-finite values, and invalid raw liquidity/reference values.
- `align_bars()` performs an outer merge with one-to-one validation and rejects unmatched keys.
- Adjusted OHLC is emitted as `adjusted_open/high/low/close`.
- Raw `volume`, `amount`, `trade_status`, `limit_up`, `limit_down`, and `pre_close` are emitted separately as `raw_*`; raw liquidity is never replaced with adjusted values.
- Same-day open/high/low/close adjustment factors are compared with the close factor using the configured `1e-6` relative tolerance.
- Raw limit bands must enclose raw OHLC values within the existing price tolerances. Violations and inconsistent corporate-action factors raise `DataContractError("CORPORATE_ACTION_MISMATCH")`.

## RED evidence

Command:

```text
UV_CACHE_DIR=/tmp/pandaaiquant-uv-cache uv run pytest sector-group-pocket-pivot/tests/unit/test_normalization.py -x -vv
```

Result: collection failed with the expected missing API from the empty new module:

```text
ImportError: cannot import name 'align_bars' from 'sector_group_pocket_pivot.normalization'
```

After the first implementation pass, the focused tests produced `4 failed, 2 passed`. Those failures caught two real issues before completion: integer-like `YYYYMMDD` CSV dates were parsed as nanoseconds, and valid limit bands were incorrectly required to equal the daily extrema. The tests and implementation were corrected, then rerun to green.

## GREEN and verification evidence

Focused tests:

```text
UV_CACHE_DIR=/tmp/pandaaiquant-uv-cache uv run pytest sector-group-pocket-pivot/tests/unit/test_normalization.py -v
```

Result: `7 passed in 1.67s`.

Full existing suite:

```text
UV_CACHE_DIR=/tmp/pandaaiquant-uv-cache uv run pytest sector-group-pocket-pivot/tests -q
```

Result: `43 passed in 2.27s`.

Lint, type-check, and whitespace:

```text
UV_CACHE_DIR=/tmp/pandaaiquant-uv-cache uv run ruff check --fix sector-group-pocket-pivot/src/sector_group_pocket_pivot/normalization.py sector-group-pocket-pivot/tests/unit/test_normalization.py
UV_CACHE_DIR=/tmp/pandaaiquant-uv-cache uv run mypy --python-version 3.12 sector-group-pocket-pivot/src/sector_group_pocket_pivot/normalization.py
git diff --check
```

Results: `All checks passed!`; `Success: no issues found in 1 source file`; no whitespace errors.

## Changed files

- `sector-group-pocket-pivot/src/sector_group_pocket_pivot/normalization.py`
- `sector-group-pocket-pivot/tests/unit/test_normalization.py`
- `sector-group-pocket-pivot/tests/fixtures/raw_bars.csv`
- `sector-group-pocket-pivot/tests/fixtures/adjusted_bars.csv`
- This report

## Self-review

- Confirmed the raw and adjusted fixture rows align one-to-one and cover a valid two-day factor-preserving series.
- Confirmed the tests cover successful alignment, raw-field preservation, duplicate keys, missing columns, invalid OHLC, factor mismatch, unmatched keys, and contradictory raw limits.
- Confirmed corporate-action consistency is checked per row and does not reject a factor that changes between dates.
- Confirmed no adjusted volume/amount fields are introduced or used in the output.
- Confirmed Task 1 and Task 2 tests remain green and the implementation commit contains only the four Task 3 implementation/test/fixture files.

## Concerns

- The user-specified source path `.superpowers/sdd/2026-08-17-sector-group-pocket-pivot/task-3-brief.md` was not present in this nested repository. The approved Task 3 contract was available in `docs/superpowers/plans/2026-08-17-sector-group-pocket-pivot.md` and the design specification, and implementation follows those requirements.
- The repository declares Python 3.10, while the available environment runs Python 3.12. The normal mypy invocation hit an upstream NumPy stub syntax diagnostic under that mismatch; the implementation itself passed mypy with the explicit environment-compatible `--python-version 3.12` setting. Runtime tests, Ruff, and whitespace checks passed.
