from dataclasses import dataclass
from enum import Enum


class SignalType(str, Enum):
    BREAKOUT = "BREAKOUT"
    MA_RECLAIM = "MA_RECLAIM"
    IN_BASE = "IN_BASE"
    TREND_CONTINUATION = "TREND_CONTINUATION"


class FailureReason(str, Enum):
    INSUFFICIENT_DATA = "INSUFFICIENT_DATA"
    INELIGIBLE_SECURITY = "INELIGIBLE_SECURITY"
    CORPORATE_ACTION_MISMATCH = "CORPORATE_ACTION_MISMATCH"
    ONE_PRICE_LIMIT = "ONE_PRICE_LIMIT"
    NO_VALID_BASE = "NO_VALID_BASE"
    INSUFFICIENT_DOWN_DAYS = "INSUFFICIENT_DOWN_DAYS"
    WEAK_PRICE_ACTION = "WEAK_PRICE_ACTION"
    VOLUME_NOT_EXCEED_DOWN_DAY = "VOLUME_NOT_EXCEED_DOWN_DAY"
    LOW_VOLUME_RATIO = "LOW_VOLUME_RATIO"
    LOW_CLOSE_LOCATION = "LOW_CLOSE_LOCATION"
    OVER_EXTENDED = "OVER_EXTENDED"
    LOW_LIQUIDITY = "LOW_LIQUIDITY"


class SectorState(str, Enum):
    INSUFFICIENT_DATA = "INSUFFICIENT_DATA"
    DAILY_GROUP_RESONANCE = "DAILY_GROUP_RESONANCE"
    THREE_DAY_DIFFUSION = "THREE_DAY_DIFFUSION"
    NO_SIGNAL = "NO_SIGNAL"
    LEADER_ISOLATED = "LEADER_ISOLATED"
    ISOLATED_PIVOT = "ISOLATED_PIVOT"
    GROUP_EMERGENCE = "GROUP_EMERGENCE"


@dataclass(frozen=True)
class BaseResult:
    window: int
    base_high: float
    base_low: float
    base_range: float
    contraction_conditions: int
    normalized_slope: float


@dataclass(frozen=True)
class QualityComponents:
    volume_strength: float
    close_quality: float
    base_contraction: float
    position_quality: float
    liquidity_quality: float
    total: float
    grade: str


@dataclass(frozen=True)
class PivotResult:
    symbol: str
    analysis_date: str
    signal_type: SignalType | None = None
    primary_failure_reason: FailureReason | None = None
    all_failure_reasons: tuple[FailureReason, ...] = ()
    quality: QualityComponents | None = None
    base: BaseResult | None = None
    eligible: bool = False


@dataclass(frozen=True)
class SectorResult:
    industry_code: str
    industry_name: str
    analysis_date: str
    state: SectorState
    eligible_members: int
    signals: int
    coverage: float
    sector_rate: float
    market_rate: float
    fisher_pvalue: float | None = None
    median_quality: float | None = None
    strength_score: float | None = None
