import pandas as pd
import pytest
from sector_group_pocket_pivot.eligibility import active_l2_memberships, eligible_symbols
from sector_group_pocket_pivot.errors import DataContractError


def test_out_date_is_exclusive() -> None:
    members = pd.DataFrame([{"stock_symbol": "A", "l2_code": "801001", "in_date": "20260101", "out_date": "20260601"}])
    assert active_l2_memberships(members, pd.Timestamp("2026-05-31"))["stock_symbol"].tolist() == ["A"]
    assert active_l2_memberships(members, pd.Timestamp("2026-06-01")).empty


def test_current_membership_does_not_backfill_history() -> None:
    members = pd.DataFrame([{"stock_symbol": "A", "l2_code": "801001", "in_date": "20260701", "out_date": None}])
    assert active_l2_memberships(members, pd.Timestamp("2026-06-30")).empty


def test_duplicate_active_memberships_are_rejected() -> None:
    members = pd.DataFrame([
        {"stock_symbol": "A", "l2_code": "801001", "in_date": "20260101", "out_date": None},
        {"stock_symbol": "A", "l2_code": "801002", "in_date": "20260101", "out_date": None},
    ])
    with pytest.raises(DataContractError, match="duplicate active"):
        active_l2_memberships(members, pd.Timestamp("2026-06-01"))


def test_eligibility_reconstructs_point_in_time_gates() -> None:
    analysis_date = pd.Timestamp("2026-04-30")
    dates = pd.date_range("2026-01-01", analysis_date, freq="B")
    trade_list = pd.DataFrame({"date": [analysis_date] * 6, "symbol": list("ABCDEF")})
    details = pd.DataFrame([
        {"symbol": "A", "listed_date": "20250101", "de_listed_date": None, "special_type": "N", "status": "正常"},
        {"symbol": "B", "listed_date": "20260301", "de_listed_date": None, "special_type": "N", "status": "正常"},
        {"symbol": "C", "listed_date": "20250101", "de_listed_date": "20260430", "special_type": "N", "status": "正常"},
        {"symbol": "D", "listed_date": "20250101", "de_listed_date": None, "special_type": "N", "status": "正常"},
        {"symbol": "E", "listed_date": "20250101", "de_listed_date": None, "special_type": "N", "status": "正常"},
        {"symbol": "F", "listed_date": "20250101", "de_listed_date": None, "special_type": "N", "status": "正常"},
    ])
    changes = pd.DataFrame([
        {"symbol": "E", "change_date": "20260401", "type": "ADD", "description": "ST"},
    ])
    panel = pd.concat([
        pd.DataFrame({"symbol": ["A"] * len(dates), "date": dates, "raw_volume": 100, "raw_amount": 1e8,
                      "raw_trade_status": 0, "raw_high": 11, "raw_low": 9, "adjusted_close": 10}),
        pd.DataFrame({"symbol": ["D"] * len(dates), "date": dates, "raw_volume": 100, "raw_amount": 1e8,
                      "raw_trade_status": 1, "raw_high": 11, "raw_low": 9, "adjusted_close": 10}),
        pd.DataFrame({"symbol": ["E"] * len(dates), "date": dates, "raw_volume": 100, "raw_amount": 1e8,
                      "raw_trade_status": 0, "raw_high": 11, "raw_low": 9, "adjusted_close": 10}),
        pd.DataFrame({"symbol": ["F"] * len(dates), "date": dates, "raw_volume": 100, "raw_amount": 1e8,
                      "raw_trade_status": 0, "raw_high": 11, "raw_low": 9, "adjusted_close": 10}),
    ], ignore_index=True)
    one_price = panel["symbol"].eq("F") & panel["date"].eq(analysis_date)
    panel.loc[one_price, "raw_high"] = 10
    panel.loc[one_price, "raw_low"] = 10
    eligible, rejected = eligible_symbols(analysis_date, trade_list, details, changes, panel, dates)
    assert eligible == ["A"]
    assert dict(zip(rejected["symbol"], rejected["reason_code"])) == {
        "B": "INSUFFICIENT_LISTING_HISTORY",
        "C": "DELISTED",
        "D": "SUSPENDED",
        "E": "RISK_WARNING",
        "F": "ONE_PRICE_BAR",
    }
