"""Deterministic stock-level pocket-pivot quality scoring."""

from __future__ import annotations

from collections.abc import Sequence
from itertools import pairwise
from math import isfinite

import pandas as pd

from .models import BaseResult, PivotContext, QualityComponents


def interpolate_score(value: float, nodes: Sequence[tuple[float, float]]) -> float:
    """Linearly interpolate a score, clamping to the first/last node.

    The x values must be strictly increasing.  Y values may rise or fall,
    which is required for position quality's peaked mapping.
    """
    if not nodes:
        raise ValueError("nodes must not be empty")
    if not isfinite(value):
        raise ValueError("value must be finite")
    if len(nodes) == 1:
        return float(nodes[0][1])
    if value <= nodes[0][0]:
        return float(nodes[0][1])
    if value >= nodes[-1][0]:
        return float(nodes[-1][1])
    for (left_x, left_y), (right_x, right_y) in pairwise(nodes):
        if value <= right_x:
            fraction = (value - left_x) / (right_x - left_x)
            return float(left_y + fraction * (right_y - left_y))
    return float(nodes[-1][1])


def grade_for_total(total: float) -> str:
    if total >= 80.0:
        return "A"
    if total >= 65.0:
        return "B"
    if total >= 50.0:
        return "C"
    return "WEAK"


def _score_rules(rules: object) -> object:
    return getattr(rules, "score", rules)


def _float(row: pd.Series, name: str) -> float:
    value = row.get(name, float("nan"))
    try:
        return float(value)
    except (TypeError, ValueError):
        return float("nan")


def _mapped(value: float, nodes: Sequence[tuple[float, float]]) -> float:
    if not isfinite(value):
        return 0.0
    return interpolate_score(value, nodes)


def _base_rows(context: PivotContext) -> pd.DataFrame:
    panel = context.panel
    position = int(panel.index.get_loc(context.analysis_index))
    history = panel.iloc[:position]
    base = context.base
    if base is None or base.window is None:
        return history.iloc[0:0]
    return history.tail(base.window)


def _max_down_volume(rows: pd.DataFrame) -> float:
    if "adjusted_return" not in rows or "raw_volume" not in rows:
        return float("nan")
    down = rows.loc[rows["adjusted_return"] < 0, "raw_volume"].dropna()
    return float(down.max()) if not down.empty else float("nan")


def _percentile(current: float, history: pd.Series) -> float:
    values = pd.to_numeric(history, errors="coerce").dropna().tail(250)
    if not isfinite(current) or len(values) < 20:
        return 0.0
    return float(values.le(current).sum() / len(values) * 100.0)


def _liquidity_quality(row: pd.Series, history: pd.DataFrame) -> float:
    amount = _float(row, "raw_amount")
    current_ma20 = _float(row, "prior_amount_ma20")
    amount_percentile = _percentile(amount, history.get("raw_amount", pd.Series(dtype=float)))
    ma_percentile = _percentile(
        current_ma20, history.get("prior_amount_ma20", pd.Series(dtype=float))
    )
    return round((amount_percentile + ma_percentile) / 2.0, 6)


def score_pivot(context: PivotContext) -> QualityComponents:
    """Score one pivot context using the configured, versioned mappings."""
    if not isinstance(context.panel, pd.DataFrame):
        raise TypeError("PivotContext.panel must be a pandas DataFrame")
    row = context.analysis_row
    position = int(context.panel.index.get_loc(context.analysis_index))
    history = context.panel.iloc[:position]
    base_rows = _base_rows(context)
    score = _score_rules(context.rules)
    base = context.base
    diagnostics = base.diagnostics if isinstance(base, BaseResult) else {}

    max_down_volume = _max_down_volume(base_rows)
    volume_ratio = _float(row, "raw_volume") / max_down_volume if max_down_volume else float("nan")
    prior_volume_ratio = _float(row, "raw_volume") / _float(row, "prior_volume_ma20")
    volume = 0.60 * _mapped(volume_ratio, score.volume_nodes) + 0.40 * _mapped(
        prior_volume_ratio, score.prior_volume_nodes
    )

    close = 0.50 * _mapped(_float(row, "close_location"), score.close_location_nodes)
    close += 0.30 * _mapped(_float(row, "body_gain"), score.body_gain_nodes)
    close += 0.20 * _mapped(_float(row, "upper_shadow_ratio"), score.upper_shadow_nodes)

    contraction_values = [
        diagnostics.get("atr_ratio", float("nan")),
        diagnostics.get("volatility_ratio", float("nan")),
        diagnostics.get("intraday_range_ratio", float("nan")),
        diagnostics.get("latest_range_ratio", float("nan")),
    ]
    contraction = sum(
        _mapped(float(value), score.contraction_nodes if index < 3 else score.latest_range_nodes)
        for index, value in enumerate(contraction_values)
    ) / 4.0

    close_value = _float(row, "adjusted_close")
    ma10_extension = max(0.0, close_value / _float(row, "ma10") - 1.0)
    ma20_extension = max(0.0, close_value / _float(row, "ma20") - 1.0)
    base_position = float("nan")
    if base is not None and base.base_high != base.base_low:
        base_position = (close_value - base.base_low) / (base.base_high - base.base_low)
    position = 0.35 * _mapped(ma10_extension, ((0.0, 100.0), (0.05, 80.0), (0.10, 50.0)))
    position += 0.35 * _mapped(ma20_extension, ((0.0, 100.0), (0.075, 80.0), (0.15, 50.0)))
    position += 0.30 * _mapped(base_position, score.position_nodes)

    liquidity = _liquidity_quality(row, history)
    components = [volume, close, contraction, position, liquidity]
    total = round(sum(weight * value for weight, value in zip(score.quality_weights, components)), 6)
    return QualityComponents(
        volume_strength=round(volume, 6),
        close_quality=round(close, 6),
        base_contraction=round(contraction, 6),
        position_quality=round(position, 6),
        liquidity_quality=liquidity,
        total=total,
        grade=grade_for_total(total),
    )
