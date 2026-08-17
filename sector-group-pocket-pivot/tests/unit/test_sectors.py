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

