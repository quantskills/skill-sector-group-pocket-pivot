from __future__ import annotations

from pathlib import Path

from sector_group_pocket_pivot.cli import main


def test_cli_rejects_incomplete_date_range(capsys) -> None:
    code = main(["scan", "--start-date", "20260801"])
    assert code == 2
    assert "--end-date" in capsys.readouterr().err


def test_cli_rejects_single_csv_as_offline_fixture(tmp_path: Path, capsys) -> None:
    fixture = tmp_path / "raw_bars.csv"
    fixture.write_text("date,symbol\n20260812,000001.SZ\n", encoding="utf-8")
    code = main(["scan", "--date", "20260812", "--offline-fixture", str(fixture)])
    assert code == 2
    assert "directory" in capsys.readouterr().err


def test_cli_validate_requires_explicit_mode(capsys) -> None:
    code = main(["validate"])
    assert code == 2
    assert "--offline" in capsys.readouterr().err
