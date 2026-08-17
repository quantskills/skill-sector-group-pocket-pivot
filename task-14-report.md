# Task 14 report

Implemented deterministic offline validation, golden artifacts, and production placeholders on `main`.

## Delivered

- Added `validate_offline()` with named checks: `config`, `fixture_pipeline`, `schema`, `causality`, and `golden_hashes`.
- Added a deterministic in-process fixture gateway; validation never requires PandaData credentials or network access.
- Added canonical UTF-8 JSON serialization with sorted keys, stable separators, and `allow_nan=False`.
- Added reviewed golden `sector_summary.json`, `report.md`, and SHA-256 `hashes.json` artifacts.
- Added repeat-run byte-identity and named-check integration tests.
- Wired `sector-pocket-pivot validate --offline` / `scripts/validate.py --offline` to print each check and return a nonzero status on failure.
- Added empty `latest/`, `history/`, and `validation/` production directories.

## Verification

```text
Focused golden tests: 2 passed
Offline CLI: all 5 checks PASS, exit 0
Ruff: All checks passed
Full test suite: 166 passed, 1 skipped
git diff --check: passed
```

The skipped test is the existing opt-in PandaData online smoke test. Implemented under the requested Luna medium scope.

## Task 14 fix round 1

Hardened `validate_offline()` so configuration, fixture, artifact-generation, schema,
causality, and golden-check failures are contained and reported as failed validation
checks. The result always includes the five named check keys, and the config check runs
independently of artifact generation. Added a regression covering malformed config and a
broken fixture.

Verification:

```text
Focused golden tests: 4 passed
Full test suite: 168 passed, 1 skipped
Ruff: All checks passed
git diff --check: passed
```
