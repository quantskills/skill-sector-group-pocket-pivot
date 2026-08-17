# Task 18 Manual Validation Implementation Plan

> **For agentic workers:** Use the repository's TDD workflow. Steps use checkbox syntax for tracking.

**Goal:** Add deterministic manual-validation sampling, reviewer templates, agreement/status calculations, and an honest no-online analysis report for the sector-group Pocket Pivot Skill.

**Architecture:** Keep sampling and agreement calculations as pure, offline Python functions. A script will materialize stock-day and industry-date samples, blank reviewer templates, a status JSON, and a Markdown report from a declared fixture. No network access or online success is inferred.

**Tech Stack:** Python 3.10+, pandas, pytest, JSON, Markdown, and the existing package CLI conventions.

---

### Task 1: Define manual-validation behavior with failing tests

**Files:**
- Create: `sector-group-pocket-pivot/tests/unit/test_manual_validation.py`
- Create: `sector-group-pocket-pivot/src/sector_group_pocket_pivot/manual_validation.py`

- [x] Test deterministic 20-day/20-stock sampling and 30 industry-date sampling.
- [x] Test agreement rates and `NOT_RUN`/`INCOMPLETE`/`FAIL`/`PASS` status boundaries.
- [x] Run the focused tests and observe the expected missing-module failure.

### Task 2: Implement the pure validation API

**Files:**
- Create: `sector-group-pocket-pivot/src/sector_group_pocket_pivot/manual_validation.py`

- [x] Implement stable keyed sampling with explicit coverage errors.
- [x] Implement exact-label agreement and status calculation without claiming agreement when no reviewer rows exist.
- [x] Run the focused tests until green.

### Task 3: Add fixture/template materialization and CLI script

**Files:**
- Create: `sector-group-pocket-pivot/tests/fixtures/manual_validation/sample_fixture.json`
- Create: `sector-group-pocket-pivot/tests/fixtures/manual_validation/stock_review_template.csv`
- Create: `sector-group-pocket-pivot/tests/fixtures/manual_validation/industry_review_template.csv`
- Create: `sector-group-pocket-pivot/sector-group-pocket-pivot/scripts/sample_validation.py`
- Modify: `sector-group-pocket-pivot/tests/unit/test_manual_validation.py`

- [x] Materialize at least 400 stock-day rows and 30 industry-date rows from the deterministic fixture specification.
- [x] Write blank review templates with explicit reference/manual columns.
- [x] Generate status JSON and Markdown while keeping online and human review status explicit.
- [x] Test the script in a temporary output directory.

### Task 4: Document and verify honest status

**Files:**
- Create: `sector-group-pocket-pivot/sector-group-pocket-pivot-production/validation/ANALYSIS_REPORT.md`
- Modify: `sector-group-pocket-pivot/references/manual_validation.md`
- Create: `task-18-report.md`

- [x] Document sample scope, agreement formula, status meanings, and the no-online boundary.
- [x] Run focused tests, the full test suite, offline validation, Ruff, and `git diff --check`.
- [x] Self-review the diff and commit the Task 18 changes on `main`.
