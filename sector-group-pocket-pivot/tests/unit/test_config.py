from pathlib import Path

import pytest
from sector_group_pocket_pivot.config import load_config
from sector_group_pocket_pivot.errors import ConfigurationError

DEFAULTS = Path("sector-group-pocket-pivot/config/defaults.yml")


def test_defaults_encode_approved_contract() -> None:
    config = load_config(DEFAULTS)
    assert config.rule_version == "v1.0.0"
    assert config.data_version == "panda-data-v1"
    assert config.base.windows == (40, 30, 20, 15)
    assert config.base.min_contraction_conditions == 2
    assert config.pivot.min_close_location == 0.60
    assert config.group.min_fisher_pvalue == 0.05
    assert config.score.quality_weights == (0.30, 0.25, 0.20, 0.15, 0.10)


def test_invalid_weights_are_rejected(tmp_path: Path) -> None:
    path = tmp_path / "bad.yml"
    path.write_text("rule_version: v1\nquality_weights: {volume: 1.0}\n", encoding="utf-8")
    with pytest.raises(ConfigurationError):
        load_config(path)


@pytest.mark.parametrize(
    ("key", "value"),
    [
        ("base.windows", [20, 20, 10]),
        ("base.atr_coverage", 1.1),
        ("pivot.min_close_location", -0.1),
        ("pivot.min_signal_amount", 0),
    ],
)
def test_invalid_rule_values_are_rejected(tmp_path: Path, key: str, value: object) -> None:
    path = tmp_path / "bad.yml"
    path.write_text(
        "rule_version: v1.0.0\ndata_version: panda-data-v1\n"
        f"{key.split('.')[0]}:\n  {key.split('.')[1]}: {value!r}\n",
        encoding="utf-8",
    )
    with pytest.raises(ConfigurationError):
        load_config(path)


def test_loaded_configuration_is_immutable() -> None:
    config = load_config(DEFAULTS)
    with pytest.raises(AttributeError):
        config.rule_version = "v2.0.0"  # type: ignore[misc]
