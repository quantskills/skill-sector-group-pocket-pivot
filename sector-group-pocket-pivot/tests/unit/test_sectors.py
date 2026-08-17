import pytest
from sector_group_pocket_pivot.models import SectorState
from sector_group_pocket_pivot.sectors import SectorContext, classify_sector


def _context(**overrides: object) -> SectorContext:
    values: dict[str, object] = {
        "sector_eligible": 10,
        "sector_signals": 3,
        "all_eligible": 100,
        "all_signals": 5,
        "coverage": 1.0,
        "signal_qualities": (70.0, 70.0, 65.0),
        "three_day_sector_sets": ({"a", "b"}, {"b", "c"}, {"d", "e"}),
        "three_day_outside_sets": ({"x"}, {"y"}, {"z"}),
        "current_sector_members": {"a", "b", "c", "d", "e", "f", "g", "h", "i", "j"},
        "current_outside_members": set(range(90)),
        "three_day_sector_signal_eligible_sets": ({"a", "b"}, {"b", "c"}, {"d", "e"}),
        "three_day_outside_signal_eligible_sets": ({"x"}, {"y"}, {"z"}),
        "three_day_signal_qualities": {"a": 70.0, "b": 70.0, "c": 70.0, "d": 70.0, "e": 70.0},
    }
    values.update(overrides)
    return SectorContext(**values)


def test_daily_resonance_precedes_three_day_state() -> None:
    assert classify_sector(_context()).state is SectorState.DAILY_GROUP_RESONANCE


def test_insufficient_coverage_has_highest_priority() -> None:
    assert classify_sector(_context(coverage=0.89)).state is SectorState.INSUFFICIENT_DATA


def test_three_day_diffusion_requires_no_two_consecutive_declines() -> None:
    context = _context(sector_eligible=20, sector_signals=0, signal_qualities=())
    result = classify_sector(context)
    assert result.state is SectorState.THREE_DAY_DIFFUSION

    declining = _context(
        sector_eligible=20,
        sector_signals=0,
        signal_qualities=(),
        three_day_sector_sets=({"a", "b", "c"}, {"a", "b"}, {"a"}),
    )
    assert classify_sector(declining).state is not SectorState.THREE_DAY_DIFFUSION


def test_leader_proxy_is_not_confirmed_for_two_high_quality_signals() -> None:
    result = classify_sector(
        _context(
            sector_signals=2,
            signal_qualities=(80.0, 90.0),
            leader_proxy=True,
            three_day_sector_sets=(set(), set(), set()),
            three_day_outside_sets=(set(), set(), set()),
        )
    )
    assert result.state is SectorState.LEADER_ISOLATED
    assert result.liquidity_leader_proxy is True


def test_explicit_empty_analysis_date_membership_is_not_omitted() -> None:
    result = classify_sector(
        _context(
            sector_signals=0,
            all_signals=0,
            current_sector_members=set(),
            three_day_sector_sets=({"a", "b"}, set(), set()),
            three_day_sector_signal_eligible_sets=({"a", "b"}, set(), set()),
        )
    )
    assert result.state is SectorState.NO_SIGNAL
    assert result.three_day_sector_unique == 0
    assert result.three_day_coverage == 0.0


def test_three_day_signals_require_signal_date_eligibility() -> None:
    result = classify_sector(
        _context(
            sector_signals=0,
            all_signals=0,
            three_day_sector_sets=({"a", "b"}, {"c"}, {"d"}),
            three_day_sector_signal_eligible_sets=({"b"}, {"c"}, {"d"}),
        )
    )
    assert result.state is not SectorState.THREE_DAY_DIFFUSION
    assert result.three_day_sector_unique == 3


def test_three_day_signals_without_eligibility_are_rejected() -> None:
    values = {
        "three_day_sector_sets": ({"a"}, set(), set()),
        "three_day_sector_signal_eligible_sets": None,
    }
    with pytest.raises(ValueError, match="signal eligibility"):
        SectorContext(**{**_context().__dict__, **values})
