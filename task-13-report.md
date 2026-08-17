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
