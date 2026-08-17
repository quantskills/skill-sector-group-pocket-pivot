"""Deterministic candidate-base evaluation and longest-base selection."""

from __future__ import annotations

from collections.abc import Iterable
from math import inf

import numpy as np
import pandas as pd

from .config import BaseRules
from .models import BaseResult

_PRICE_COLUMNS = ("adjusted_open", "adjusted_high", "adjusted_low", "adjusted_close")


def _ratio(numerator: float, denominator: float) -> float:
    if denominator == 0.0:
        return 1.0 if numerator == 0.0 else inf
    return numerator / denominator


def _safe_std(values: pd.Series) -> float:
    if len(values) < 2:
        return 0.0
    return float(values.std(ddof=1))


def _multi_day_returns(close: pd.Series, days: int) -> pd.Series:
    finite_close = close.notna() & np.isfinite(close)
    complete_window = (
        finite_close.astype(int).rolling(days + 1, min_periods=days + 1).sum().eq(days + 1)
    )
    returns = close.div(close.shift(days)).sub(1.0)
    return returns.where(complete_window)


def _market_dates(
    history: pd.DataFrame,
    analysis_date: pd.Timestamp,
    expected_market_dates: Iterable[object] | None,
) -> pd.DatetimeIndex:
    supplied = expected_market_dates
    if supplied is None:
        supplied = history.attrs.get("expected_market_dates")
    if supplied is not None:
        dates = pd.DatetimeIndex(pd.to_datetime(list(supplied))).normalize()
        return dates[dates < analysis_date].drop_duplicates().sort_values()
    observed = pd.DatetimeIndex(pd.to_datetime(history["date"])).normalize()
    observed = observed[observed < analysis_date].drop_duplicates().sort_values()
    return observed


def _empty_result(reasons: tuple[str, ...], diagnostics: dict[str, object]) -> BaseResult:
    return BaseResult(
        window=None,
        base_high=float("nan"),
        base_low=float("nan"),
        base_range=float("nan"),
        contraction_conditions=0,
        normalized_slope=float("nan"),
        valid=False,
        diagnostics=diagnostics,
        validity_reasons=reasons,
    )


def evaluate_candidate(
    history: pd.DataFrame,
    analysis_date: object,
    window: int,
    rules: BaseRules,
    *,
    expected_market_dates: Iterable[object] | None = None,
) -> BaseResult:
    """Evaluate one base ending on the last market row before ``analysis_date``."""
    if window <= 0:
        raise ValueError("window must be positive")
    anchor = pd.Timestamp(analysis_date).normalize()
    if "date" not in history:
        return _empty_result(("INSUFFICIENT_DATA",), {"analysis_date": anchor})

    frame = history.copy()
    frame["date"] = pd.to_datetime(frame["date"]).dt.normalize()
    frame = frame.loc[frame["date"] < anchor].sort_values("date", kind="mergesort")
    dates = _market_dates(frame, anchor, expected_market_dates)
    if len(dates) < window:
        return _empty_result(
            ("INSUFFICIENT_COVERAGE",),
            {"analysis_date": anchor, "base_count": len(dates), "required_count": window},
        )
    indexed = frame.drop_duplicates("date").set_index("date").reindex(dates)
    candidate = indexed.iloc[-window:].copy()
    valid_ohlc = candidate.loc[:, _PRICE_COLUMNS].notna().all(axis=1)
    base_count = len(candidate)
    ohlc_count = int(valid_ohlc.sum())
    full_close = indexed["adjusted_close"]
    full_previous_close = full_close.shift(1)
    full_true_range = pd.concat(
        [
            indexed["adjusted_high"].sub(indexed["adjusted_low"]),
            indexed["adjusted_high"].sub(full_previous_close).abs(),
            indexed["adjusted_low"].sub(full_previous_close).abs(),
        ],
        axis=1,
    ).max(axis=1, skipna=False)
    full_atr20 = full_true_range.rolling(20, min_periods=20).mean()
    close = candidate["adjusted_close"]
    previous_close = full_previous_close.iloc[-window:]
    returns = close.div(previous_close).sub(1.0)
    true_range = full_true_range.iloc[-window:]
    valid_returns = returns.notna() & np.isfinite(returns)
    valid_tr = true_range.notna() & np.isfinite(true_range)
    return_count = int(valid_returns.sum())
    tr_count = int(valid_tr.sum())

    base_high = (
        float(candidate.loc[valid_ohlc, "adjusted_high"].max()) if ohlc_count else float("nan")
    )
    base_low = (
        float(candidate.loc[valid_ohlc, "adjusted_low"].min()) if ohlc_count else float("nan")
    )
    base_range = _ratio(base_high - base_low, base_low) if ohlc_count else float("nan")

    valid_rows = candidate.loc[valid_ohlc].copy()
    valid_close = valid_rows["adjusted_close"]
    valid_tr_series = true_range.loc[valid_ohlc].dropna()
    intraday = candidate["adjusted_high"].sub(candidate["adjusted_low"]).div(previous_close)
    intraday = intraday.replace([np.inf, -np.inf], np.nan)

    half = window // 2
    front = candidate.iloc[:half]
    back = candidate.iloc[-half:] if half else candidate.iloc[0:0]
    front_tr = true_range.iloc[:half]
    back_tr = true_range.iloc[-half:] if half else true_range.iloc[0:0]
    front_ret = returns.iloc[:half]
    back_ret = returns.iloc[-half:] if half else returns.iloc[0:0]
    front_intraday = intraday.iloc[:half]
    back_intraday = intraday.iloc[-half:] if half else intraday.iloc[0:0]

    atr_ratio = _ratio(float(back_tr.mean()), float(front_tr.mean()))
    volatility_ratio = _ratio(_safe_std(back_ret), _safe_std(front_ret))
    intraday_ratio = _ratio(float(back_intraday.mean()), float(front_intraday.mean()))
    latest = close.iloc[-5:].dropna()
    latest_range = (
        _ratio(float(latest.max() - latest.min()), float(latest.min())) if len(latest) else inf
    )
    latest_range_ratio = _ratio(latest_range, base_range)

    ma20 = full_close.rolling(20, min_periods=1).mean()
    candidate_ma20 = ma20.iloc[-window:]
    slope = (
        float(np.polyfit(np.arange(len(candidate_ma20)), candidate_ma20.to_numpy(float), 1)[0])
        if len(candidate_ma20) >= 2
        else 0.0
    )
    normalized_slope = _ratio(slope, float(candidate_ma20.mean()))
    five_return_series = _multi_day_returns(close, 5)
    five_return = (
        float(five_return_series.iloc[-1])
        if pd.notna(five_return_series.iloc[-1])
        else float("nan")
    )
    three_return_series = _multi_day_returns(close, 3).dropna()
    three_returns = three_return_series.to_numpy(float)
    max_three_return = float(np.max(three_returns)) if len(three_returns) else float("nan")

    reasons: list[str] = []
    if (
        ohlc_count / base_count < rules.min_coverage
        or return_count / base_count < rules.min_coverage
        or tr_count / base_count < rules.min_coverage
    ):
        reasons.append("INSUFFICIENT_COVERAGE")
    atr_percent_prior = _ratio(
        float(full_atr20.iloc[-1])
        if pd.notna(full_atr20.iloc[-1])
        else float(valid_tr_series.mean())
        if len(valid_tr_series)
        else 0.0,
        float(full_previous_close.iloc[-1])
        if pd.notna(full_previous_close.iloc[-1])
        else float(valid_close.iloc[-1])
        if len(valid_close)
        else 0.0,
    )
    adaptive_range_gate = max(rules.max_range, 4.0 * atr_percent_prior)
    if not np.isfinite(base_range) or base_range > adaptive_range_gate:
        reasons.append("RANGE_GATE")
    contraction_flags = {
        "atr_ratio": atr_ratio <= rules.max_atr_ratio,
        "volatility_ratio": volatility_ratio <= rules.max_volatility_ratio,
        "intraday_range_ratio": intraday_ratio <= rules.max_intraday_range_ratio,
        "latest_range_ratio": latest_range_ratio < rules.latest_range_ratio,
    }
    contraction_conditions = sum(contraction_flags.values())
    if contraction_conditions < rules.min_contraction_conditions:
        reasons.append("INSUFFICIENT_CONTRACTION")
    if (
        not np.isfinite(atr_ratio)
        or not np.isfinite(volatility_ratio)
        or not np.isfinite(intraday_ratio)
        or not np.isfinite(latest_range_ratio)
    ):
        reasons.append("ZERO_DENOMINATOR")
    if not np.isfinite(normalized_slope) or normalized_slope < rules.min_normalized_slope:
        reasons.append("MA20_SLOPE")
    if not np.isfinite(five_return) or five_return > rules.max_six_day_return:
        reasons.append("FIVE_RETURN_LIMIT")
    if not np.isfinite(max_three_return) or max_three_return > rules.max_three_day_return:
        reasons.append("THREE_RETURN_LIMIT")

    diagnostics: dict[str, object] = {
        "analysis_date": anchor,
        "base_count": base_count,
        "front_count": len(front),
        "back_count": len(back),
        "front_dates": front.index.tolist(),
        "back_dates": back.index.tolist(),
        "ohlc_count": ohlc_count,
        "return_count": return_count,
        "true_range_count": tr_count,
        "coverage": {
            "ohlc": ohlc_count / base_count,
            "returns": return_count / base_count,
            "true_range": tr_count / base_count,
        },
        "base_high": base_high,
        "base_low": base_low,
        "base_range": base_range,
        "atr20_percent_prior": atr_percent_prior,
        "adaptive_range_gate": adaptive_range_gate,
        "atr_ratio": atr_ratio,
        "volatility_ratio": volatility_ratio,
        "intraday_range_ratio": intraday_ratio,
        "latest_range": latest_range,
        "latest_range_ratio": latest_range_ratio,
        "contraction_flags": contraction_flags,
        "normalized_slope": normalized_slope,
        "five_return": five_return,
        "five_return_count": int(five_return_series.notna().sum()),
        "three_returns": three_returns.tolist(),
        "three_return_count": len(three_returns),
        "max_three_return": max_three_return,
        "reasons": tuple(reasons),
        "end_date": candidate.index[-1],
    }
    return BaseResult(
        window=window,
        base_high=base_high,
        base_low=base_low,
        base_range=base_range,
        contraction_conditions=contraction_conditions,
        normalized_slope=normalized_slope,
        valid=not reasons,
        end_date=candidate.index[-1],
        diagnostics=diagnostics,
        validity_reasons=tuple(reasons),
    )


def find_longest_base(
    history: pd.DataFrame,
    analysis_date: object,
    rules: BaseRules,
    *,
    expected_market_dates: Iterable[object] | None = None,
) -> BaseResult:
    """Return the first valid candidate in the configured longest-to-shortest order."""
    results: dict[int, BaseResult] = {}
    for window in rules.windows:
        result = evaluate_candidate(
            history, analysis_date, window, rules, expected_market_dates=expected_market_dates
        )
        results[window] = result
        if result.valid:
            return result
    reasons_by_window = {window: result.validity_reasons for window, result in results.items()}
    diagnostics: dict[str, object] = {
        "analysis_date": pd.Timestamp(analysis_date).normalize(),
        "candidates": results,
        "reasons_by_window": reasons_by_window,
    }
    return _empty_result(
        tuple(
            dict.fromkeys(
                reason for result in results.values() for reason in result.validity_reasons
            )
        ),
        diagnostics,
    )
