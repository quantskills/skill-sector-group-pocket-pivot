"""Point-in-time stock and Shenwan L2 eligibility reconstruction."""

from __future__ import annotations

from collections.abc import Iterable

import pandas as pd

from .errors import DataContractError


def _date(value: object) -> pd.Timestamp:
    parsed = pd.to_datetime(value, format="%Y%m%d", errors="coerce")
    if pd.isna(parsed):
        parsed = pd.to_datetime(value, errors="coerce")
    if pd.isna(parsed):
        raise DataContractError(f"invalid date: {value}")
    return pd.Timestamp(parsed).normalize()


def _dates(values: Iterable[object]) -> pd.DatetimeIndex:
    return pd.DatetimeIndex([_date(value) for value in values]).sort_values().unique()


def _symbol_column(frame: pd.DataFrame, *names: str) -> str:
    for name in names:
        if name in frame.columns:
            return name
    raise DataContractError(f"missing symbol column; expected one of {', '.join(names)}")


def active_l2_memberships(members: pd.DataFrame, analysis_date: pd.Timestamp) -> pd.DataFrame:
    """Return memberships active at ``analysis_date`` using a half-open interval."""
    required = {"stock_symbol", "l2_code", "in_date", "out_date"}
    missing = required.difference(members.columns)
    if missing:
        raise DataContractError(f"missing membership columns: {', '.join(sorted(missing))}")

    result = members.copy()
    result["in_date"] = result["in_date"].map(_date)
    result["out_date"] = result["out_date"].map(
        lambda value: pd.NaT if pd.isna(value) else _date(value)
    )
    point = _date(analysis_date)
    active = result["in_date"].le(point) & (
        result["out_date"].isna() | result["out_date"].gt(point)
    )
    result = result.loc[active].copy()
    if result["stock_symbol"].duplicated().any():
        raise DataContractError("duplicate active stock/L2 membership")
    return result.sort_values(["stock_symbol", "l2_code"], kind="mergesort").reset_index(drop=True)


def _point_symbols(trade_list: pd.DataFrame, point: pd.Timestamp) -> list[str]:
    if "date" not in trade_list.columns:
        raise DataContractError("missing trade-list date column")
    symbol_column = _symbol_column(trade_list, "symbol", "stock_symbol")
    try:
        dates = trade_list["date"].map(_date)
    except DataContractError as exc:
        raise DataContractError("invalid trade-list date") from exc
    result = trade_list.loc[dates.eq(point)]
    return sorted(result[symbol_column].dropna().astype(str).unique().tolist())


def _risk_warning(symbol_changes: pd.DataFrame, symbol: str, point: pd.Timestamp) -> bool:
    if symbol_changes.empty:
        return False
    symbol_column = _symbol_column(symbol_changes, "symbol", "stock_symbol", "name")
    events = symbol_changes.loc[symbol_changes[symbol_column].astype(str).eq(symbol)].copy()
    if "change_date" not in events.columns:
        return False
    try:
        events["_change_date"] = events["change_date"].map(_date)
    except DataContractError as exc:
        raise DataContractError("invalid status-change date") from exc
    events = events.loc[events["_change_date"].le(point)].copy()
    if events.empty:
        return False
    events["_event_text"] = events.apply(
        lambda event: " ".join(
            str(event.get(column, "")) for column in ("type", "description", "name")
        ),
        axis=1,
    )
    events["_is_removal"] = (
        events["_event_text"]
        .str.upper()
        .map(
            lambda text: int(
                any(
                    token in text
                    for token in ("REMOVE", "DELETE", "CANCEL", "解除", "撤销", "取消")
                )
            )
        )
    )
    # No source timestamp is available, so removals precede additions on a
    # shared date, and the remaining event text provides a stable tie-break.
    events = events.sort_values(["_change_date", "_is_removal", "_event_text"], kind="mergesort")
    active = False
    for _, event in events.iterrows():
        text = event["_event_text"].upper()
        if not any(token in text for token in ("ST", "RISK", "退市整理", "特别处理")):
            continue
        if any(token in text for token in ("REMOVE", "DELETE", "CANCEL", "解除", "撤销", "取消")):
            active = False
        else:
            active = True
    return active


def eligible_symbols(
    analysis_date: pd.Timestamp,
    trade_list: pd.DataFrame,
    details: pd.DataFrame,
    status_changes: pd.DataFrame,
    panel: pd.DataFrame,
    calendar: pd.DataFrame | Iterable[object],
    min_listing_days: int = 60,
) -> tuple[list[str], pd.DataFrame]:
    """Reconstruct the eligible stock universe and deterministic rejection reasons."""
    point = _date(analysis_date)
    universe = _point_symbols(trade_list, point)
    return _eligible_from_universe(
        point, universe, details, status_changes, panel, calendar, min_listing_days
    )


def eligible_symbols_on_date(
    analysis_date: pd.Timestamp,
    symbols: Iterable[str],
    details: pd.DataFrame,
    status_changes: pd.DataFrame,
    panel: pd.DataFrame,
    calendar: pd.DataFrame | Iterable[object],
    min_listing_days: int = 60,
) -> set[str]:
    """Return symbols passing the same point-in-time gates on one historical date."""
    eligible, _ = _eligible_from_universe(
        _date(analysis_date),
        sorted({str(symbol) for symbol in symbols}),
        details,
        status_changes,
        panel,
        calendar,
        min_listing_days,
    )
    return set(eligible)


def _eligible_from_universe(
    point: pd.Timestamp,
    universe: list[str],
    details: pd.DataFrame,
    status_changes: pd.DataFrame,
    panel: pd.DataFrame,
    calendar: pd.DataFrame | Iterable[object],
    min_listing_days: int,
) -> tuple[list[str], pd.DataFrame]:
    """Apply all point-in-time eligibility gates to a supplied candidate universe."""
    if min_listing_days < 1:
        raise ValueError("min_listing_days must be positive")
    detail_symbol = _symbol_column(details, "symbol", "stock_symbol")
    detail_by_symbol = details.assign(_symbol=details[detail_symbol].astype(str)).set_index(
        "_symbol"
    )
    panel = panel.copy()
    panel["date"] = panel["date"].map(_date)
    panel["symbol"] = panel["symbol"].astype(str)
    panel = panel.loc[panel["date"].le(point)]
    if isinstance(calendar, pd.DataFrame):
        calendar_values = (
            calendar.loc[calendar["is_trade"].astype(bool), "nature_date"]
            if "is_trade" in calendar.columns
            else calendar["nature_date"]
        )
    else:
        calendar_values = calendar
    market_dates = _dates(calendar_values)
    market_dates = market_dates[market_dates <= point]
    reasons: list[dict[str, str]] = []
    eligible: list[str] = []

    for symbol in universe:
        reason: str | None = None
        detail = detail_by_symbol.loc[symbol] if symbol in detail_by_symbol.index else None
        if detail is None:
            reason = "MISSING_SECURITY_DETAIL"
        else:
            listed = _date(detail["listed_date"])
            delisted = detail.get("de_listed_date")
            if listed > point:
                reason = "NOT_LISTED"
            elif pd.notna(delisted) and _date(delisted) <= point:
                reason = "DELISTED"
            elif _risk_warning(status_changes, symbol, point):
                reason = "RISK_WARNING"
            else:
                rows = panel.loc[panel["symbol"].eq(symbol) & panel["date"].eq(point)]
                history = panel.loc[panel["symbol"].eq(symbol) & panel["date"].ge(listed)].copy()
                valid_history = history.loc[
                    history["raw_volume"].gt(0)
                    & history["raw_amount"].gt(0)
                    & history["raw_high"].gt(history["raw_low"])
                    & history["adjusted_close"].notna()
                ]
                listing_days = int(((market_dates >= listed) & (market_dates <= point)).sum())
                if listing_days < min_listing_days:
                    reason = "INSUFFICIENT_LISTING_HISTORY"
                elif len(valid_history) < min_listing_days:
                    reason = "INSUFFICIENT_PRICE_HISTORY"
                elif rows.empty:
                    reason = "MISSING_ANALYSIS_BAR"
                else:
                    row = rows.iloc[0]
                    status = row.get("raw_trade_status", 0)
                    suspended = (
                        isinstance(status, str)
                        and status.upper() in {"SUSPENDED", "SUSPEND", "停牌"}
                    ) or (not isinstance(status, str) and status != 0)
                    if suspended:
                        reason = "SUSPENDED"
                    elif (
                        float(row.get("raw_volume", 0)) <= 0 or float(row.get("raw_amount", 0)) <= 0
                    ):
                        reason = "NON_POSITIVE_LIQUIDITY"
                    elif float(row.get("raw_high", 0)) <= float(row.get("raw_low", 0)):
                        reason = "ONE_PRICE_BAR"
        if reason is None:
            eligible.append(symbol)
        else:
            reasons.append({"symbol": symbol, "reason_code": reason})
    return eligible, pd.DataFrame(reasons, columns=["symbol", "reason_code"])
