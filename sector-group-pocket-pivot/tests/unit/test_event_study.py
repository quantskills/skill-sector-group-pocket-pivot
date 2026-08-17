import pandas as pd
from sector_group_pocket_pivot.event_study import EventStudyContext, evaluate_event


def test_event_study_keeps_event_date_cohort() -> None:
    prices = pd.DataFrame(
        [
            {"date": "2026-01-01", "symbol": s, "adjusted_close": p}
            for s, p in (("A", 100.0), ("B", 100.0), ("C", 100.0), ("D", 100.0))
        ]
        + [
            {"date": "2026-01-02", "symbol": s, "adjusted_close": p}
            for s, p in (("A", 101.0), ("B", 102.0), ("C", 99.0), ("D", 200.0))
        ]
        + [
            {"date": "2026-01-06", "symbol": s, "adjusted_close": p}
            for s, p in (("A", 105.0), ("B", 104.0), ("C", 101.0), ("D", 300.0))
        ]
    )
    result = evaluate_event(
        EventStudyContext(
            event_date="2026-01-01",
            event_members=("A", "B", "C"),
            prices=prices,
        ),
        horizons=(1, 5, 10, 20),
    )
    assert result.event_members == ("A", "B", "C")
    assert set(result.horizons) == {1, 5, 10, 20}
    assert result.sample_size[1] == 3
    assert result.coverage[5] == 1.0


def test_missing_endpoint_is_not_forward_filled() -> None:
    prices = pd.DataFrame(
        [
            {"date": "2026-01-01", "symbol": "A", "adjusted_close": 100.0},
            {"date": "2026-01-02", "symbol": "A", "adjusted_close": 101.0},
        ]
    )
    result = evaluate_event(
        EventStudyContext("2026-01-01", ("A",), prices), horizons=(1, 5)
    )
    assert result.sample_size[1] == 1
    assert result.sample_size[5] == 0
    assert result.industry_return[5] is None
