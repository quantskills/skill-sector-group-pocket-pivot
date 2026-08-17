"""Point-in-time orchestration for the sector pocket-pivot scan."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

import pandas as pd

from .bases import find_longest_base
from .config import RuleConfig
from .eligibility import active_l2_memberships, eligible_symbols, eligible_symbols_on_date
from .indicators import add_indicators
from .models import PivotContext, PivotResult, SectorResult, SignalType
from .normalization import align_bars, corporate_action_mismatch_symbols, normalize_daily
from .pivots import detect_pocket_pivot
from .scoring import score_pivot
from .sectors import SectorContext, classify_sector


@dataclass(frozen=True)
class ScanResult:
    """Typed, report-ready result of one analysis-date scan."""

    analysis_date: str
    rule_version: str
    data_version: str
    sectors: tuple[SectorResult, ...]
    pivots: tuple[PivotResult, ...]
    stock_rejections: tuple[dict[str, str], ...]
    quality_metrics: dict[str, int | float]


def _frame(value: Any, name: str) -> pd.DataFrame:
    if isinstance(value, pd.DataFrame):
        return value
    if value is None:
        return pd.DataFrame()
    try:
        return pd.DataFrame(value)
    except (TypeError, ValueError) as exc:
        raise TypeError(f"{name} must be tabular") from exc


def _inputs(gateway: Any, analysis_date: str) -> dict[str, pd.DataFrame]:
    if callable(getattr(gateway, "scan_inputs", None)):
        values = gateway.scan_inputs(analysis_date)
        if not isinstance(values, Mapping):
            raise TypeError("gateway.scan_inputs must return a mapping")
        return {str(key): _frame(value, str(key)) for key, value in values.items()}

    point = pd.Timestamp(analysis_date)
    start = (point - pd.Timedelta(days=260)).strftime("%Y%m%d")
    end = point.strftime("%Y%m%d")
    calendar = _frame(gateway.trade_calendar(start, end), "calendar")
    trade_list = _frame(gateway.trade_list(analysis_date), "trade_list")
    symbols = trade_list.get("symbol", trade_list.get("stock_symbol", pd.Series(dtype=str)))
    symbol_list = symbols.dropna().astype(str).tolist()
    details = gateway.stock_detail(symbol_list)
    statuses = gateway.status_changes(symbol_list, start, end)
    memberships = gateway.industry_constituents(level="L2")
    raw, adjusted = gateway.stock_bars(symbol_list, start, end)
    return {
        "calendar": calendar,
        "trade_list": trade_list,
        "details": _frame(details, "details"),
        "status_changes": _frame(statuses, "status_changes"),
        "memberships": _frame(memberships, "memberships"),
        "raw_bars": _frame(raw, "raw_bars"),
        "adjusted_bars": _frame(adjusted, "adjusted_bars"),
    }


def _calendar_dates(calendar: pd.DataFrame, point: pd.Timestamp) -> pd.DatetimeIndex:
    if "nature_date" in calendar.columns:
        dates = pd.DatetimeIndex(
            pd.to_datetime(calendar["nature_date"], errors="coerce")
        ).normalize()
    elif "date" in calendar.columns:
        dates = pd.DatetimeIndex(pd.to_datetime(calendar["date"], errors="coerce")).normalize()
    else:
        raise ValueError("calendar must contain nature_date or date")
    if any(pd.isna(dates)):
        raise ValueError("calendar contains invalid dates")
    if "is_trade" in calendar.columns:
        dates = dates[calendar["is_trade"].astype(bool).to_numpy()]
    dates = pd.DatetimeIndex(dates).drop_duplicates().sort_values()
    if point not in dates:
        raise ValueError(f"analysis date is not a trading day: {point.date().isoformat()}")
    return dates


def _membership_columns(memberships: pd.DataFrame) -> pd.DataFrame:
    result = memberships.copy()
    if "stock_symbol" not in result and "symbol" in result:
        result = result.rename(columns={"symbol": "stock_symbol"})
    if "l2_code" not in result:
        for candidate in ("industry_code", "industry", "code"):
            if candidate in result:
                result = result.rename(columns={candidate: "l2_code"})
                break
    if "l2_name" not in result:
        for candidate in ("industry_name", "name"):
            if candidate in result:
                result = result.rename(columns={candidate: "l2_name"})
                break
    required = {"stock_symbol", "l2_code", "in_date", "out_date"}
    missing = required.difference(result.columns)
    if missing:
        raise ValueError(f"memberships missing columns: {', '.join(sorted(missing))}")
    return result


def run_scan(analysis_date: str, *, gateway: Any, config: RuleConfig) -> ScanResult:
    """Run the approved data flow using an injectable online or offline gateway."""
    point = pd.to_datetime(analysis_date, format="%Y%m%d", errors="coerce")
    if pd.isna(point):
        point = pd.to_datetime(analysis_date, errors="coerce")
    if pd.isna(point):
        raise ValueError(f"invalid analysis date: {analysis_date}")
    point = pd.Timestamp(point).normalize()
    point_text = point.date().isoformat()
    values = _inputs(gateway, point.strftime("%Y%m%d"))
    calendar = _calendar_dates(values["calendar"], point)
    raw = normalize_daily(values["raw_bars"], adjusted=False)
    adjusted = normalize_daily(values["adjusted_bars"], adjusted=True)
    scanned_symbols = set(raw["symbol"].astype(str))
    mismatch_symbols = corporate_action_mismatch_symbols(
        raw,
        adjusted,
        factor_tolerance=config.adjustment_factor_tolerance,
        price_abs_tolerance=config.price_abs_tolerance,
        price_rel_tolerance=config.price_rel_tolerance,
    )
    if mismatch_symbols:
        raw = raw.loc[~raw["symbol"].isin(mismatch_symbols)].copy()
        adjusted = adjusted.loc[~adjusted["symbol"].isin(mismatch_symbols)].copy()
    panel = align_bars(
        raw,
        adjusted,
        factor_tolerance=config.adjustment_factor_tolerance,
        price_abs_tolerance=config.price_abs_tolerance,
        price_rel_tolerance=config.price_rel_tolerance,
    )
    raw_ohlc = raw.loc[:, ["symbol", "date", "open", "high", "low", "close"]].rename(
        columns={column: f"raw_{column}" for column in ("open", "high", "low", "close")}
    )
    panel = panel.merge(raw_ohlc, on=["symbol", "date"], how="left", validate="one_to_one")
    panel = add_indicators(panel)
    trade_list = values["trade_list"].copy()
    trade_symbol_column = "symbol" if "symbol" in trade_list.columns else "stock_symbol"
    trade_list = trade_list.loc[
        ~trade_list[trade_symbol_column].astype(str).isin(mismatch_symbols)
    ].copy()
    details = values["details"].copy()
    statuses = values.get("status_changes", pd.DataFrame())
    eligible, rejected = eligible_symbols(point, trade_list, details, statuses, panel, calendar)
    memberships = active_l2_memberships(_membership_columns(values["memberships"]), point)
    membership_by_symbol = memberships.set_index("stock_symbol")
    eligible_with_membership: list[str] = []
    rejected_records = [
        {"symbol": symbol, "reason_code": "CORPORATE_ACTION_MISMATCH"}
        for symbol in sorted(mismatch_symbols)
    ] + rejected.to_dict("records")
    for symbol in eligible:
        if symbol in membership_by_symbol.index:
            eligible_with_membership.append(symbol)
        else:
            rejected_records.append(
                {"symbol": symbol, "reason_code": "NO_ACTIVE_INDUSTRY_MEMBERSHIP"}
            )
    eligible = eligible_with_membership

    def evaluate(symbol: str, date: pd.Timestamp) -> PivotResult | None:
        stock_panel = (
            panel.loc[panel["symbol"].eq(symbol) & panel["date"].le(date)]
            .sort_values("date")
            .reset_index(drop=True)
        )
        analysis_rows = stock_panel.index[stock_panel["date"].eq(date)].tolist()
        if not analysis_rows:
            return None
        analysis_index = analysis_rows[0]
        base = find_longest_base(
            stock_panel,
            date,
            config.base,
            expected_market_dates=calendar[calendar <= date],
        )
        pivot_context = PivotContext(
            panel=stock_panel,
            analysis_index=analysis_index,
            base=base,
            rules=config,
            symbol=symbol,
        )
        pivot = detect_pocket_pivot(pivot_context)
        if pivot.is_strict:
            pivot = PivotResult(**{**pivot.__dict__, "quality": score_pivot(pivot_context)})
        return pivot

    pivots: list[PivotResult] = []
    for symbol in eligible:
        pivot = evaluate(symbol, point)
        if pivot is None:
            rejected_records.append({"symbol": symbol, "reason_code": "MISSING_ANALYSIS_BAR"})
            continue
        if not pivot.is_strict:
            rejected_records.append(
                {
                    "symbol": symbol,
                    "reason_code": pivot.primary_failure_reason.value
                    if pivot.primary_failure_reason
                    else "NO_SIGNAL",
                }
            )
        pivots.append(pivot)

    active = memberships.loc[memberships["stock_symbol"].isin(eligible)]
    strict_pivots = [
        item
        for item in pivots
        if item.is_strict
        and item.signal_type is not None
        and item.signal_type is not SignalType.TREND_CONTINUATION
    ]
    signal_by_symbol = {item.symbol: item for item in strict_pivots}
    all_eligible = len(eligible)
    all_signals = len(strict_pivots)
    signal_dates = tuple(calendar[calendar <= point][-3:])
    signal_sets: list[set[str]] = []
    signal_qualities: dict[str, float] = {}
    for signal_date in signal_dates:
        day_signals: set[str] = set()
        for symbol in eligible:
            pivot = evaluate(symbol, pd.Timestamp(signal_date))
            if (
                pivot is not None
                and pivot.is_strict
                and pivot.signal_type is not SignalType.TREND_CONTINUATION
            ):
                day_signals.add(symbol)
                if pivot.quality is not None:
                    signal_qualities[symbol] = pivot.quality.total
        signal_sets.append(day_signals)
    while len(signal_sets) < 3:
        signal_sets.insert(0, set())
    eligible_sets = [
        eligible_symbols_on_date(pd.Timestamp(date), eligible, details, statuses, panel, calendar)
        for date in signal_dates
    ]
    while len(eligible_sets) < 3:
        eligible_sets.insert(0, set())
    sectors: list[SectorResult] = []
    for code, group in active.groupby("l2_code", sort=True):
        members = set(group["stock_symbol"].astype(str))
        sector_signals = [
            signal_by_symbol[symbol] for symbol in members if symbol in signal_by_symbol
        ]
        quality = tuple(item.quality.total for item in sector_signals if item.quality is not None)
        sector_signal_qualities = {
            symbol: value for symbol, value in signal_qualities.items() if symbol in members
        }
        member_amounts = {
            symbol: float(
                panel.loc[
                    panel["symbol"].eq(symbol) & panel["date"].eq(point),
                    "prior_amount_ma20",
                ].iloc[0]
            )
            for symbol in members
            if not panel.loc[
                panel["symbol"].eq(symbol) & panel["date"].eq(point), "prior_amount_ma20"
            ].empty
            and pd.notna(
                panel.loc[
                    panel["symbol"].eq(symbol) & panel["date"].eq(point), "prior_amount_ma20"
                ].iloc[0]
            )
        }
        amount_ranks = pd.Series(member_amounts, dtype=float).rank(
            method="min", ascending=False, pct=True
        )
        leader_proxy = len(member_amounts) == len(members) and all(
            amount_ranks.get(item.symbol, 1.0) <= 0.20 for item in sector_signals
        )
        outside_members = set(eligible) - members
        sector_day_sets = (
            signal_sets[0] & members,
            signal_sets[1] & members,
            signal_sets[2] & members,
        )
        outside_day_sets = (
            signal_sets[0] & outside_members,
            signal_sets[1] & outside_members,
            signal_sets[2] & outside_members,
        )
        sector_eligible_day_sets = (
            eligible_sets[0] & members,
            eligible_sets[1] & members,
            eligible_sets[2] & members,
        )
        outside_eligible_day_sets = (
            eligible_sets[0] & outside_members,
            eligible_sets[1] & outside_members,
            eligible_sets[2] & outside_members,
        )
        sector_context = SectorContext(
            sector_eligible=len(members),
            sector_signals=len(sector_signals),
            all_eligible=all_eligible,
            all_signals=all_signals,
            coverage=len(members) / len(group) if len(group) else 0.0,
            signal_qualities=quality,
            current_sector_members=members,
            current_outside_members=outside_members,
            three_day_sector_sets=sector_day_sets,
            three_day_outside_sets=outside_day_sets,
            three_day_sector_signal_eligible_sets=sector_eligible_day_sets,
            three_day_outside_signal_eligible_sets=outside_eligible_day_sets,
            three_day_signal_qualities=sector_signal_qualities,
            leader_proxy=leader_proxy,
            industry_code=str(code),
            industry_name=str(group["l2_name"].iloc[0]) if "l2_name" in group else str(code),
            analysis_date=point_text,
        )
        sectors.append(classify_sector(sector_context))

    return ScanResult(
        analysis_date=point_text,
        rule_version=config.rule_version,
        data_version=config.data_version,
        sectors=tuple(sectors),
        pivots=tuple(pivots),
        stock_rejections=tuple(
            {str(row["symbol"]): str(row["reason_code"])} for row in rejected_records
        ),
        quality_metrics={
            "scanned": len(scanned_symbols),
            "eligible": len(eligible),
            "rejected": len(rejected_records),
            "corporate_action_mismatches": len(mismatch_symbols),
        },
    )
