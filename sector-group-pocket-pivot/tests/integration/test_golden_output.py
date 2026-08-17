from __future__ import annotations

from sector_group_pocket_pivot.validation import validate_offline


def test_offline_validation_passes_all_named_checks() -> None:
    result = validate_offline()

    assert result.passed is True
    assert result.checks == {
        "config": True,
        "fixture_pipeline": True,
        "schema": True,
        "causality": True,
        "golden_hashes": True,
    }


def test_identical_runs_are_byte_identical() -> None:
    first = validate_offline()
    second = validate_offline()

    assert first.artifacts == second.artifacts
