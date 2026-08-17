# Task 13 report

Implemented atomic publication and the CLI surface on `main`.

## Delivered

- Added schema-validated staged publication with chunked SHA-256 hashes, fsync, rollback-safe `latest/` replacement, and `MANIFEST.json` metadata.
- Added published-output validation for required artifacts, schema validity, validation status, and hash mismatches.
- Added `scan`, `event-study`, and `validate` CLI subcommands with explicit date validation, online opt-in, output/config/industry options, and nonzero error codes.
- Added strict offline fixture-directory mode. `--offline-fixture` rejects files and requires canonical CSV tables; it never falls back to the network.
- Added thin `scripts/scan.py`, `scripts/event_study.py`, and `scripts/validate.py` entry points.
- Added publication, hash-integrity, rollback, CLI date, fixture-path, and validation-mode tests.

## Verification

```text
Focused Task 13 tests: 6 passed
Full test suite: 157 passed, 1 skipped
Ruff: All checks passed
git diff --check: passed
```

The skipped test is the existing opt-in PandaData online smoke test. A direct mypy check remains constrained by the environment: `jsonschema` stubs are not installed, and the installed NumPy stubs require Python 3.12 while the project configuration targets Python 3.10.

## Task 13 fix round 1

Closed the review findings for the Luna medium scope:

- Publication validation now requires exact filesystem/manifest artifact-set parity and verifies both SHA-256 and recorded byte counts.
- Atomic replacement fsyncs the output directory after renames, restores and fsyncs the prior publication on failure, and performs non-masking backup/staging cleanup.
- Event-study CLI modes are explicit and mutually exclusive; offline fixtures honor the fixture event date and requested start/end range.
- Scan range selection now consumes the fixture or PandaData gateway trade calendar and filters `is_trade`, with no `bdate_range` synthesis.
- Added regressions for manifest completeness/bytes, directory fsync, event-study mode/range handling, and `is_trade` calendar filtering.

Verification:

```text
Focused publication/CLI/event-study/pipeline tests: 21 passed
Full test suite: 162 passed, 1 skipped
Ruff: All checks passed
git diff --check: passed
```

## Task 13 fix round 2

Closed the inverted date-range review finding for the Luna medium scope:

- `_date_args` now rejects `--start-date` later than `--end-date` through argparse for both `scan` and `event-study`, yielding an error and code 2 before fixture or online work begins.
- Added a parametrized CLI regression covering both commands.

Verification:

```text
Focused CLI tests: 8 passed
Ruff: All checks passed
git diff --check: passed
```
