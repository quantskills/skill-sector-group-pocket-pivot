from dataclasses import replace

import pytest
from sector_group_pocket_pivot.scoring import (
    GroupScoreContext,
    average_rank_percentile,
    score_group,
)


@pytest.fixture
def group_context() -> GroupScoreContext:
    return GroupScoreContext(
        industry_rates=(0.04, 0.08, 0.12, 0.20),
        sector_rate=0.20,
        market_rate=0.05,
        rate_multiple=4.0,
        fisher_pvalue=0.01,
        median_quality=80.0,
        breadth=0.40,
        price_confirmation_components=(75.0, 80.0, 85.0),
    )


def test_isolated_state_has_no_group_score(group_context: GroupScoreContext) -> None:
    assert score_group(replace(group_context, industry_rates=(0.20,), sector_rate=0.20)) is None


def test_group_score_uses_approved_weights(group_context: GroupScoreContext) -> None:
    result = score_group(group_context)
    assert result is not None
    assert result.total == pytest.approx(
        0.30 * result.trigger_rate
        + 0.25 * result.market_excess
        + 0.20 * result.median_quality
        + 0.15 * result.breadth
        + 0.10 * result.price_confirmation
    )


def test_average_rank_percentile_is_fifty_for_one_industry() -> None:
    context = GroupScoreContext(
        industry_rates=(0.20,),
        sector_rate=0.20,
        market_rate=0.05,
        rate_multiple=4.0,
        fisher_pvalue=0.01,
        median_quality=70.0,
        breadth=0.20,
        price_confirmation_components=(50.0, 50.0, 50.0),
    )
    assert average_rank_percentile(context.sector_rate, context.industry_rates) == 50.0
