# Sector Group Pocket Pivot Resonance Scanner Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a complete, deterministic, point-in-time-safe QuantSkills repository that detects A-share stock pocket pivots, aggregates them into Shenwan Level-2 sector resonance states, and publishes validated research artifacts.

**Architecture:** Use a pure domain package over canonical pandas tables, with PandaData isolated behind a gateway. Keep raw volume/amount separate from forward-adjusted prices, version every rule in YAML, test causality and edge cases offline, and publish atomically only after schema and integrity validation.

**Tech Stack:** Python 3.10+, pandas, NumPy, SciPy, PyYAML, jsonschema, PyArrow, pytest, Hypothesis, Ruff, mypy, and the optional `panda_data` SDK for online validation.

---

## File map

The implementation creates these focused units under `sector-group-pocket-pivot/`:

- `src/sector_group_pocket_pivot/config.py`: immutable configuration and YAML loading.
- `src/sector_group_pocket_pivot/models.py`: enums and result dataclasses.
- `src/sector_group_pocket_pivot/errors.py`: typed configuration, data, gateway, and publication failures.
- `src/sector_group_pocket_pivot/normalization.py`: canonical PandaData table schemas and one-to-one bar alignment.
- `src/sector_group_pocket_pivot/eligibility.py`: point-in-time universe, risk status, and L2 membership.
- `src/sector_group_pocket_pivot/indicators.py`: adjusted returns, TR/ATR, moving averages, and raw liquidity metrics.
- `src/sector_group_pocket_pivot/bases.py`: candidate-base evaluation and longest-base selection.
- `src/sector_group_pocket_pivot/pivots.py`: strict signal gates, failure reasons, and signal typing.
- `src/sector_group_pocket_pivot/scoring.py`: piecewise stock and group scoring.
- `src/sector_group_pocket_pivot/statistics.py`: ex-sector rates, Fisher exact test, and Z-score.
- `src/sector_group_pocket_pivot/sectors.py`: daily and three-day state classification.
- `src/sector_group_pocket_pivot/event_study.py`: fixed-cohort forward research metrics.
- `src/sector_group_pocket_pivot/data_gateway.py`: PandaData calls and credential boundary.
- `src/sector_group_pocket_pivot/pipeline.py`: scan orchestration.
- `src/sector_group_pocket_pivot/reporting.py`: structured outputs and evidence-constrained Markdown.
- `src/sector_group_pocket_pivot/publication.py`: manifest hashes and atomic publication.
- `src/sector_group_pocket_pivot/validation.py`: offline/online preflight checks.
- `src/sector_group_pocket_pivot/cli.py`: scan, event-study, and validation commands.

The repository root contains runtime declarations and community documentation. The inner directory contains the executable Skill contract, configuration, references, scripts, tests, and fixtures. The production directory contains only validated artifacts and tracked placeholders.

## Task 1: Create the installable package and test harness

**Files:**
- Create: `pyproject.toml`
- Create: `.gitignore`
- Create: `sector-group-pocket-pivot/src/sector_group_pocket_pivot/__init__.py`
- Create: `sector-group-pocket-pivot/tests/unit/test_package.py`

- [ ] **Step 1: Write the failing import and metadata test**

```python
from importlib.metadata import version

import sector_group_pocket_pivot as package


def test_package_exports_version() -> None:
    assert package.__version__ == version("sector-group-pocket-pivot")
```

- [ ] **Step 2: Run the test and verify RED**

Run: `uv run pytest sector-group-pocket-pivot/tests/unit/test_package.py -v`

Expected: FAIL because the project and import package do not exist.

- [ ] **Step 3: Add packaging and the minimal package export**

Use this project configuration:

```toml
[build-system]
requires = ["hatchling>=1.25"]
build-backend = "hatchling.build"

[project]
name = "sector-group-pocket-pivot"
version = "0.1.0"
requires-python = ">=3.10"
dependencies = [
  "jsonschema>=4.23",
  "numpy>=1.26",
  "pandas>=2.2",
  "pyarrow>=16",
  "pyyaml>=6.0",
  "scipy>=1.13",
]

[project.optional-dependencies]
dev = ["hypothesis>=6.110", "mypy>=1.11", "pytest>=8.3", "ruff>=0.6", "pandas-stubs>=2.2"]

[project.scripts]
sector-pocket-pivot = "sector_group_pocket_pivot.cli:main"

[tool.hatch.build.targets.wheel]
packages = ["sector-group-pocket-pivot/src/sector_group_pocket_pivot"]

[tool.pytest.ini_options]
testpaths = ["sector-group-pocket-pivot/tests"]
markers = ["online: requires PandaData credentials and explicit opt-in"]

[tool.ruff]
line-length = 100
target-version = "py310"

[tool.mypy]
python_version = "3.10"
strict = true
packages = ["sector_group_pocket_pivot"]
mypy_path = "sector-group-pocket-pivot/src"
```

Create `__init__.py` as:

```python
from importlib.metadata import PackageNotFoundError, version

try:
    __version__ = version("sector-group-pocket-pivot")
except PackageNotFoundError:
    __version__ = "0+unknown"

__all__ = ["__version__"]
```

Ignore `.venv/`, caches, build output, generated reports, credentials, and production payloads while retaining `.gitkeep` files.

- [ ] **Step 4: Install dependencies and verify GREEN**

Run: `uv sync --extra dev`

Run: `uv run pytest sector-group-pocket-pivot/tests/unit/test_package.py -v`

Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add pyproject.toml .gitignore sector-group-pocket-pivot/src sector-group-pocket-pivot/tests/unit/test_package.py uv.lock
git commit -m "build: scaffold sector pocket pivot package"
```

## Task 2: Define immutable configuration, enums, and errors

**Files:**
- Create: `sector-group-pocket-pivot/config/defaults.yml`
- Create: `sector-group-pocket-pivot/src/sector_group_pocket_pivot/config.py`
- Create: `sector-group-pocket-pivot/src/sector_group_pocket_pivot/models.py`
- Create: `sector-group-pocket-pivot/src/sector_group_pocket_pivot/errors.py`
- Test: `sector-group-pocket-pivot/tests/unit/test_config.py`
- Test: `sector-group-pocket-pivot/tests/unit/test_models.py`

- [ ] **Step 1: Write failing configuration and enum tests**

```python
from pathlib import Path

import pytest

from sector_group_pocket_pivot.config import load_config
from sector_group_pocket_pivot.errors import ConfigurationError
from sector_group_pocket_pivot.models import FailureReason, SectorState, SignalType


DEFAULTS = Path("sector-group-pocket-pivot/config/defaults.yml")


def test_defaults_encode_approved_contract() -> None:
    config = load_config(DEFAULTS)
    assert config.rule_version == "v1.0.0"
    assert config.base.windows == (40, 30, 20, 15)
    assert config.base.min_contraction_conditions == 2
    assert config.pivot.min_close_location == 0.60
    assert config.group.min_fisher_pvalue == 0.05


def test_invalid_weights_are_rejected(tmp_path: Path) -> None:
    path = tmp_path / "bad.yml"
    path.write_text("rule_version: v1\nquality_weights: {volume: 1.0}\n", encoding="utf-8")
    with pytest.raises(ConfigurationError):
        load_config(path)


def test_public_enums_are_stable() -> None:
    assert SignalType.BREAKOUT.value == "BREAKOUT"
    assert FailureReason.NO_VALID_BASE.value == "NO_VALID_BASE"
    assert SectorState.DAILY_GROUP_RESONANCE.value == "DAILY_GROUP_RESONANCE"
```

- [ ] **Step 2: Run tests and verify RED**

Run: `uv run pytest sector-group-pocket-pivot/tests/unit/test_config.py sector-group-pocket-pivot/tests/unit/test_models.py -v`

Expected: FAIL with missing modules.

- [ ] **Step 3: Implement configuration and stable domain types**

Define frozen dataclasses `BaseRules`, `PivotRules`, `GroupRules`, `ScoreRules`, and `RuleConfig`. `load_config(path)` must parse YAML, convert windows to a tuple, verify all `[0,1]` fractions, strictly decreasing window order, positive liquidity thresholds, and quality/group weights summing to one within `1e-9`.

Define string enums exactly as specified, plus frozen dataclasses `BaseResult`, `PivotResult`, `SectorResult`, and `QualityComponents`. Define:

```python
class PocketPivotError(Exception):
    """Base project exception."""


class ConfigurationError(PocketPivotError):
    """Invalid or internally inconsistent rule configuration."""


class DataContractError(PocketPivotError):
    """Input violates a canonical data contract."""


class GatewayError(PocketPivotError):
    """PandaData access failed without exposing credentials."""


class PublicationError(PocketPivotError):
    """Validated artifacts could not be published atomically."""
```

Populate `defaults.yml` with every approved threshold, interpolation node, tolerance, reason priority, state priority, `rule_version: v1.0.0`, and `data_version: panda-data-v1`.

- [ ] **Step 4: Verify GREEN and type-check**

Run: `uv run pytest sector-group-pocket-pivot/tests/unit/test_config.py sector-group-pocket-pivot/tests/unit/test_models.py -v`

Run: `uv run mypy sector-group-pocket-pivot/src/sector_group_pocket_pivot/config.py sector-group-pocket-pivot/src/sector_group_pocket_pivot/models.py`

Expected: all PASS.

- [ ] **Step 5: Commit**

```bash
git add sector-group-pocket-pivot/config sector-group-pocket-pivot/src/sector_group_pocket_pivot/{config,models,errors}.py sector-group-pocket-pivot/tests/unit/test_{config,models}.py
git commit -m "feat: define versioned rule contract"
```

## Task 3: Normalize and align PandaData tables

**Files:**
- Create: `sector-group-pocket-pivot/src/sector_group_pocket_pivot/normalization.py`
- Create: `sector-group-pocket-pivot/tests/unit/test_normalization.py`
- Create: `sector-group-pocket-pivot/tests/fixtures/raw_bars.csv`
- Create: `sector-group-pocket-pivot/tests/fixtures/adjusted_bars.csv`

- [ ] **Step 1: Write failing contract tests**

```python
import pandas as pd
import pytest

from sector_group_pocket_pivot.errors import DataContractError
from sector_group_pocket_pivot.normalization import align_bars, normalize_daily


def test_align_bars_keeps_adjusted_prices_and_raw_liquidity() -> None:
    raw = pd.DataFrame(
        [
            {
                "date": "20260812",
                "symbol": "000001.SZ",
                "open": 10.0,
                "high": 11.0,
                "low": 9.8,
                "close": 10.8,
                "pre_close": 10.0,
                "volume": 100.0,
                "amount": 1080.0,
                "trade_status": 0,
                "limit_up": 11.0,
                "limit_down": 9.0,
            }
        ]
    )
    adjusted = pd.DataFrame(
        [
            {
                "date": "20260812",
                "symbol": "000001.SZ",
                "open": 5.0,
                "high": 5.5,
                "low": 4.9,
                "close": 5.4,
            }
        ]
    )
    panel = align_bars(
        normalize_daily(raw, adjusted=False), normalize_daily(adjusted, adjusted=True)
    )
    assert panel.loc[0, "adjusted_close"] == 5.4
    assert panel.loc[0, "raw_volume"] == 100.0
    assert panel.loc[0, "raw_amount"] == 1080.0


def test_duplicate_symbol_date_is_rejected() -> None:
    frame = pd.DataFrame(
        [{"date": "20260812", "symbol": "000001.SZ", "open": 1, "high": 1, "low": 1, "close": 1}]
        * 2
    )
    with pytest.raises(DataContractError, match="duplicate"):
        normalize_daily(frame, adjusted=True)
```

- [ ] **Step 2: Run tests and verify RED**

Run: `uv run pytest sector-group-pocket-pivot/tests/unit/test_normalization.py -v`

Expected: FAIL with missing normalization functions.

- [ ] **Step 3: Implement strict normalization and alignment**

Implement `normalize_daily(frame, adjusted)` to require the documented columns, parse dates to normalized `datetime64[ns]`, coerce prices to floats, sort by `(symbol,date)`, and reject null keys, duplicate keys, nonpositive OHLC, or `high < max(open,close,low)` / `low > min(open,close,high)`.

Implement `align_bars(raw, adjusted)` as a validated `merge(..., validate="one_to_one")`. Rename adjusted OHLC to `adjusted_*`, raw volume/amount/limits/status to `raw_*`, calculate four same-day adjustment factors, and raise `DataContractError("CORPORATE_ACTION_MISMATCH")` when their relative deviation exceeds `1e-6`.

- [ ] **Step 4: Verify GREEN**

Run: `uv run pytest sector-group-pocket-pivot/tests/unit/test_normalization.py -v`

Expected: PASS, including factor inconsistency and missing-column cases.

- [ ] **Step 5: Commit**

```bash
git add sector-group-pocket-pivot/src/sector_group_pocket_pivot/normalization.py sector-group-pocket-pivot/tests/unit/test_normalization.py sector-group-pocket-pivot/tests/fixtures
git commit -m "feat: normalize and align market data"
```

## Task 4: Compute causal indicators

**Files:**
- Create: `sector-group-pocket-pivot/src/sector_group_pocket_pivot/indicators.py`
- Create: `sector-group-pocket-pivot/tests/unit/test_indicators.py`
- Create: `sector-group-pocket-pivot/tests/integration/test_indicator_causality.py`

- [ ] **Step 1: Write failing numeric and causality tests**

```python
import pandas as pd
from pandas.testing import assert_frame_equal

from sector_group_pocket_pivot.indicators import add_indicators


def test_true_range_uses_previous_adjusted_close() -> None:
    panel = pd.DataFrame(
        {
            "symbol": ["A"] * 3,
            "date": pd.date_range("2026-01-01", periods=3),
            "adjusted_open": [10, 12, 11],
            "adjusted_high": [11, 13, 12],
            "adjusted_low": [9, 11, 10],
            "adjusted_close": [10, 12, 11],
            "raw_volume": [100, 200, 150],
            "raw_amount": [1e8, 2e8, 1.5e8],
        }
    )
    result = add_indicators(panel, atr_window=2)
    assert result.loc[1, "true_range"] == 3.0


def test_future_rows_do_not_change_past_indicators() -> None:
    full = make_panel(80)
    past = add_indicators(full.iloc[:60].copy(), atr_window=20)
    replay = add_indicators(full.copy(), atr_window=20).iloc[:60]
    assert_frame_equal(past.reset_index(drop=True), replay.reset_index(drop=True))
```

Define `make_panel` in the test as a deterministic fixture builder with valid OHLC and liquidity columns.

- [ ] **Step 2: Run tests and verify RED**

Run: `uv run pytest sector-group-pocket-pivot/tests/unit/test_indicators.py sector-group-pocket-pivot/tests/integration/test_indicator_causality.py -v`

Expected: FAIL because `add_indicators` is absent.

- [ ] **Step 3: Implement groupwise causal rolling indicators**

Implement `add_indicators(panel, atr_window=20)` by sorting `(symbol,date)` and using groupwise `shift(1)` for previous adjusted close. Add `adjusted_return`, `true_range`, `atr20`, `atr20_percent_prior`, `ma10`, `ma20`, `prior_volume_ma20`, `prior_amount_ma20`, `intraday_range`, `close_location`, `body_gain`, and `upper_shadow_ratio`. Prior volume/amount means must shift before rolling; current MA10/MA20 may include the current close.

- [ ] **Step 4: Verify GREEN and property bounds**

Run: `uv run pytest sector-group-pocket-pivot/tests/unit/test_indicators.py sector-group-pocket-pivot/tests/integration/test_indicator_causality.py -v`

Expected: PASS with no future-data difference.

- [ ] **Step 5: Commit**

```bash
git add sector-group-pocket-pivot/src/sector_group_pocket_pivot/indicators.py sector-group-pocket-pivot/tests/unit/test_indicators.py sector-group-pocket-pivot/tests/integration/test_indicator_causality.py
git commit -m "feat: compute causal market indicators"
```

## Task 5: Detect the longest valid base

**Files:**
- Create: `sector-group-pocket-pivot/src/sector_group_pocket_pivot/bases.py`
- Create: `sector-group-pocket-pivot/tests/unit/test_bases.py`
- Create: `sector-group-pocket-pivot/tests/fixtures/base_cases.csv`

- [ ] **Step 1: Write failing base-selection tests**

```python
from sector_group_pocket_pivot.bases import find_longest_base
from sector_group_pocket_pivot.config import load_config


def test_selects_longest_valid_window(base_panel, defaults_path) -> None:
    result = find_longest_base(
        base_panel, base_panel["date"].max(), load_config(defaults_path).base
    )
    assert result.valid is True
    assert result.length == 40
    assert result.end_date < base_panel["date"].max()


def test_odd_window_excludes_middle_only_from_half_comparison(base_panel_15, defaults_path) -> None:
    result = find_longest_base(
        base_panel_15, base_panel_15["date"].max(), load_config(defaults_path).base
    )
    assert result.diagnostics["front_count"] == 7
    assert result.diagnostics["back_count"] == 7
    assert result.diagnostics["base_count"] == 15
```

- [ ] **Step 2: Run tests and verify RED**

Run: `uv run pytest sector-group-pocket-pivot/tests/unit/test_bases.py -v`

Expected: FAIL with missing base detector.

- [ ] **Step 3: Implement candidate evaluation and deterministic selection**

Implement `evaluate_candidate(history, analysis_date, window, rules) -> BaseResult` and `find_longest_base(...) -> BaseResult`. Use only rows before `analysis_date`; reindex against expected market dates supplied by the caller; enforce 90% coverage; compute adjusted high/low, the adaptive range gate, four contraction diagnostics, normalized MA20 OLS slope, five-return gain, and every rolling three-return gain. Preserve every raw diagnostic and validity reason in the result.

- [ ] **Step 4: Verify GREEN and edge cases**

Run: `uv run pytest sector-group-pocket-pivot/tests/unit/test_bases.py -v`

Expected: PASS for valid 40-day, valid 15-day, no-base, zero-denominator, missing-row, accelerating, and downtrend fixtures.

- [ ] **Step 5: Commit**

```bash
git add sector-group-pocket-pivot/src/sector_group_pocket_pivot/bases.py sector-group-pocket-pivot/tests/unit/test_bases.py sector-group-pocket-pivot/tests/fixtures/base_cases.csv
git commit -m "feat: detect deterministic consolidation bases"
```

## Task 6: Reconstruct point-in-time eligibility and L2 membership

**Files:**
- Create: `sector-group-pocket-pivot/src/sector_group_pocket_pivot/eligibility.py`
- Create: `sector-group-pocket-pivot/tests/unit/test_eligibility.py`
- Create: `sector-group-pocket-pivot/tests/integration/test_membership_causality.py`

- [ ] **Step 1: Write failing point-in-time tests**

```python
import pandas as pd

from sector_group_pocket_pivot.eligibility import active_l2_memberships, eligible_symbols


def test_out_date_is_exclusive() -> None:
    members = pd.DataFrame(
        [{"stock_symbol": "A", "l2_code": "801001", "in_date": "20260101", "out_date": "20260601"}]
    )
    assert active_l2_memberships(members, pd.Timestamp("2026-05-31"))["stock_symbol"].tolist() == [
        "A"
    ]
    assert active_l2_memberships(members, pd.Timestamp("2026-06-01")).empty


def test_current_membership_does_not_backfill_history() -> None:
    members = pd.DataFrame(
        [{"stock_symbol": "A", "l2_code": "801001", "in_date": "20260701", "out_date": None}]
    )
    assert active_l2_memberships(members, pd.Timestamp("2026-06-30")).empty
```

- [ ] **Step 2: Run tests and verify RED**

Run: `uv run pytest sector-group-pocket-pivot/tests/unit/test_eligibility.py sector-group-pocket-pivot/tests/integration/test_membership_causality.py -v`

Expected: FAIL with missing eligibility functions.

- [ ] **Step 3: Implement eligibility gates**

Implement `active_l2_memberships`, rejecting duplicate active `(date,symbol)` L2 mappings. Implement `eligible_symbols(analysis_date, trade_list, details, status_changes, panel, calendar, min_listing_days=60)` to require point-in-time trade-list presence, active listing, no reconstructed risk-warning state, non-suspension, positive amount/volume, normal two-sided bar, and sufficient valid history. Return both eligible symbols and a rejection table with stable reason codes.

- [ ] **Step 4: Verify GREEN**

Run: `uv run pytest sector-group-pocket-pivot/tests/unit/test_eligibility.py sector-group-pocket-pivot/tests/integration/test_membership_causality.py -v`

Expected: PASS for listing, delisting, ST add/remove, suspension, one-price, and duplicate-membership fixtures.

- [ ] **Step 5: Commit**

```bash
git add sector-group-pocket-pivot/src/sector_group_pocket_pivot/eligibility.py sector-group-pocket-pivot/tests/unit/test_eligibility.py sector-group-pocket-pivot/tests/integration/test_membership_causality.py
git commit -m "feat: reconstruct point-in-time stock universes"
```

## Task 7: Detect and classify strict pocket pivots

**Files:**
- Create: `sector-group-pocket-pivot/src/sector_group_pocket_pivot/pivots.py`
- Create: `sector-group-pocket-pivot/tests/unit/test_pivots.py`
- Create: `sector-group-pocket-pivot/tests/fixtures/pivot_cases.csv`

- [ ] **Step 1: Write failing hard-gate and failure-priority tests**

```python
from sector_group_pocket_pivot.models import FailureReason, SignalType
from sector_group_pocket_pivot.pivots import detect_pocket_pivot


def test_volume_compares_with_all_base_down_days(valid_context) -> None:
    result = detect_pocket_pivot(valid_context)
    assert result.is_strict is True
    assert result.volume_to_max_down_volume >= 1.0


def test_analysis_day_is_not_in_max_down_volume(valid_context) -> None:
    valid_context.panel.loc[valid_context.analysis_index, "raw_volume"] = 10_000_000_000
    result = detect_pocket_pivot(valid_context)
    assert result.max_down_volume < 10_000_000_000


def test_primary_failure_uses_contract_priority(invalid_context) -> None:
    result = detect_pocket_pivot(invalid_context)
    assert result.primary_failure_reason is FailureReason.WEAK_PRICE_ACTION


def test_first_break_above_base_is_breakout(valid_context) -> None:
    result = detect_pocket_pivot(valid_context)
    assert result.signal_type is SignalType.BREAKOUT
```

- [ ] **Step 2: Run tests and verify RED**

Run: `uv run pytest sector-group-pocket-pivot/tests/unit/test_pivots.py -v`

Expected: FAIL with missing detector.

- [ ] **Step 3: Implement every hard gate and stable reason order**

Create a frozen `PivotContext` containing analysis row, historical indicator rows, selected base, and rules. Implement all approved price, volume, CLV, liquidity, and position gates. Calculate all reasons independently, choose the primary reason through the configured priority list, and assign `BREAKOUT`, `MA_RECLAIM`, `IN_BASE`, or `TREND_CONTINUATION` only after every hard gate passes.

- [ ] **Step 4: Verify GREEN**

Run: `uv run pytest sector-group-pocket-pivot/tests/unit/test_pivots.py -v`

Expected: PASS for every threshold boundary, no-down-day, missing-down-volume, one-price, overextension, low liquidity, and four signal types.

- [ ] **Step 5: Commit**

```bash
git add sector-group-pocket-pivot/src/sector_group_pocket_pivot/pivots.py sector-group-pocket-pivot/tests/unit/test_pivots.py sector-group-pocket-pivot/tests/fixtures/pivot_cases.csv
git commit -m "feat: detect strict stock pocket pivots"
```

## Task 8: Score stock signal quality

**Files:**
- Create: `sector-group-pocket-pivot/src/sector_group_pocket_pivot/scoring.py`
- Create: `sector-group-pocket-pivot/tests/unit/test_scoring.py`
- Create: `sector-group-pocket-pivot/tests/property/test_score_bounds.py`

- [ ] **Step 1: Write failing interpolation and total-score tests**

```python
import pytest
from hypothesis import given, strategies as st

from sector_group_pocket_pivot.scoring import interpolate_score, score_pivot


def test_interpolation_matches_approved_nodes() -> None:
    nodes = ((1.0, 50.0), (1.2, 70.0), (1.5, 90.0), (2.0, 100.0))
    assert interpolate_score(1.2, nodes) == 70.0
    assert interpolate_score(1.35, nodes) == pytest.approx(80.0)
    assert interpolate_score(3.0, nodes) == 100.0


@given(st.floats(-10, 10, allow_nan=False, allow_infinity=False))
def test_interpolation_is_bounded(value: float) -> None:
    score = interpolate_score(value, ((0.0, 0.0), (1.0, 100.0)))
    assert 0.0 <= score <= 100.0


def test_total_uses_approved_weights(scoring_context) -> None:
    result = score_pivot(scoring_context)
    expected = (
        0.30 * result.volume
        + 0.25 * result.close
        + 0.20 * result.base
        + 0.15 * result.position
        + 0.10 * result.liquidity
    )
    assert result.total == pytest.approx(expected)
```

- [ ] **Step 2: Run tests and verify RED**

Run: `uv run pytest sector-group-pocket-pivot/tests/unit/test_scoring.py sector-group-pocket-pivot/tests/property/test_score_bounds.py -v`

Expected: FAIL with missing scorer.

- [ ] **Step 3: Implement the exact five-component score**

Implement piecewise linear interpolation that supports monotonic and peaked node sequences. Implement the two volume components, three close-quality components, four base-contraction components, three position components, and two empirical liquidity percentiles exactly as the specification states. Require 20 history observations for each liquidity percentile. Return component diagnostics, six-decimal internal total, two-decimal display total, and grade.

- [ ] **Step 4: Verify GREEN**

Run: `uv run pytest sector-group-pocket-pivot/tests/unit/test_scoring.py sector-group-pocket-pivot/tests/property/test_score_bounds.py -v`

Expected: PASS for nodes, midpoints, clamping, negative MA extension, grade boundaries, insufficient liquidity history, and score bounds.

- [ ] **Step 5: Commit**

```bash
git add sector-group-pocket-pivot/src/sector_group_pocket_pivot/scoring.py sector-group-pocket-pivot/tests/unit/test_scoring.py sector-group-pocket-pivot/tests/property/test_score_bounds.py
git commit -m "feat: score pocket pivot quality"
```

## Task 9: Compute ex-sector statistics and classify sector states

**Files:**
- Create: `sector-group-pocket-pivot/src/sector_group_pocket_pivot/statistics.py`
- Create: `sector-group-pocket-pivot/src/sector_group_pocket_pivot/sectors.py`
- Create: `sector-group-pocket-pivot/tests/unit/test_statistics.py`
- Create: `sector-group-pocket-pivot/tests/unit/test_sectors.py`

- [ ] **Step 1: Write failing statistics and state-priority tests**

```python
from sector_group_pocket_pivot.models import SectorState
from sector_group_pocket_pivot.sectors import classify_sector
from sector_group_pocket_pivot.statistics import group_statistics


def test_market_rate_excludes_sector_members() -> None:
    stats = group_statistics(sector_signals=3, sector_eligible=10, all_signals=5, all_eligible=100)
    assert stats.market_rate == 2 / 90


def test_zero_market_rate_is_json_safe() -> None:
    stats = group_statistics(sector_signals=3, sector_eligible=10, all_signals=3, all_eligible=100)
    assert stats.rate_multiple is None
    assert stats.rate_multiple_infinite is True
    assert stats.group_zscore is None


def test_daily_resonance_precedes_three_day_state(valid_daily_and_three_day_context) -> None:
    assert (
        classify_sector(valid_daily_and_three_day_context).state
        is SectorState.DAILY_GROUP_RESONANCE
    )
```

- [ ] **Step 2: Run tests and verify RED**

Run: `uv run pytest sector-group-pocket-pivot/tests/unit/test_statistics.py sector-group-pocket-pivot/tests/unit/test_sectors.py -v`

Expected: FAIL with missing statistics and sector modules.

- [ ] **Step 3: Implement Fisher, Z-score, daily state, and three-day diffusion**

Implement `group_statistics` with `scipy.stats.fisher_exact(..., alternative="greater")`. Emit `None` rather than nonfinite JSON values. Implement de-duplicated fixed-analysis-date member sets, `new_1/new_2/new_3`, the approved three-day Fisher table, and every daily/three-day threshold. Apply the exact state priority, including the transparent `liquidity_leader_proxy` test.

- [ ] **Step 4: Verify GREEN**

Run: `uv run pytest sector-group-pocket-pivot/tests/unit/test_statistics.py sector-group-pocket-pivot/tests/unit/test_sectors.py -v`

Expected: PASS for every state, exact threshold boundaries, zero market rate, insufficient coverage, and no-two-consecutive-declines behavior.

- [ ] **Step 5: Commit**

```bash
git add sector-group-pocket-pivot/src/sector_group_pocket_pivot/{statistics,sectors}.py sector-group-pocket-pivot/tests/unit/test_{statistics,sectors}.py
git commit -m "feat: classify sector pocket pivot resonance"
```

## Task 10: Compute sector strength and event-study metrics

**Files:**
- Modify: `sector-group-pocket-pivot/src/sector_group_pocket_pivot/scoring.py`
- Create: `sector-group-pocket-pivot/src/sector_group_pocket_pivot/event_study.py`
- Create: `sector-group-pocket-pivot/tests/unit/test_group_scoring.py`
- Create: `sector-group-pocket-pivot/tests/unit/test_event_study.py`
- Create: `sector-group-pocket-pivot/tests/integration/test_event_study_causality.py`

- [ ] **Step 1: Write failing group-score and fixed-cohort tests**

```python
from sector_group_pocket_pivot.event_study import evaluate_event
from sector_group_pocket_pivot.scoring import score_group


def test_isolated_state_has_no_group_score(isolated_group_context) -> None:
    assert score_group(isolated_group_context) is None


def test_group_score_uses_approved_weights(group_context) -> None:
    import pytest

    result = score_group(group_context)
    assert result is not None
    assert result.total == pytest.approx(
        0.30 * result.trigger_rate
        + 0.25 * result.market_excess
        + 0.20 * result.median_quality
        + 0.15 * result.breadth
        + 0.10 * result.price_confirmation
    )


def test_event_study_keeps_event_date_cohort(event_context) -> None:
    result = evaluate_event(event_context, horizons=(1, 5, 10, 20))
    assert result.event_members == ("A", "B", "C")
    assert set(result.horizons) == {1, 5, 10, 20}
```

- [ ] **Step 2: Run tests and verify RED**

Run: `uv run pytest sector-group-pocket-pivot/tests/unit/test_group_scoring.py sector-group-pocket-pivot/tests/unit/test_event_study.py sector-group-pocket-pivot/tests/integration/test_event_study_causality.py -v`

Expected: FAIL with missing functions.

- [ ] **Step 3: Implement group scoring and forward metrics**

Add average-rank percentile with a single-industry value of 50, rate-multiple and `-log10(p)` market excess, breadth, and the three price-confirmation components. Implement fixed event-date cohorts with 1/5/10/20-day equal-weight industry and all-A returns, excess return, win rate, maximum adverse excursion, sample size, and per-horizon coverage. Never forward-fill missing endpoint prices.

- [ ] **Step 4: Verify GREEN and causality**

Run: `uv run pytest sector-group-pocket-pivot/tests/unit/test_group_scoring.py sector-group-pocket-pivot/tests/unit/test_event_study.py sector-group-pocket-pivot/tests/integration/test_event_study_causality.py -v`

Expected: PASS; changing forward data must alter event-study results but never event-date signals.

- [ ] **Step 5: Commit**

```bash
git add sector-group-pocket-pivot/src/sector_group_pocket_pivot/{scoring,event_study}.py sector-group-pocket-pivot/tests/unit/test_group_scoring.py sector-group-pocket-pivot/tests/unit/test_event_study.py sector-group-pocket-pivot/tests/integration/test_event_study_causality.py
git commit -m "feat: add sector scoring and event study"
```

## Task 11: Implement the PandaData gateway

**Files:**
- Create: `sector-group-pocket-pivot/src/sector_group_pocket_pivot/data_gateway.py`
- Create: `sector-group-pocket-pivot/tests/unit/test_data_gateway.py`
- Create: `sector-group-pocket-pivot/tests/integration/test_panda_online.py`

- [ ] **Step 1: Write failing credential and call-shape tests**

```python
import pytest

from sector_group_pocket_pivot.data_gateway import PandaDataGateway
from sector_group_pocket_pivot.errors import GatewayError


def test_missing_credentials_fail_without_values(monkeypatch) -> None:
    monkeypatch.delenv("PANDA_DATA_USERNAME", raising=False)
    monkeypatch.delenv("PANDA_DATA_PASSWORD", raising=False)
    with pytest.raises(GatewayError, match="credentials") as error:
        PandaDataGateway.from_environment()
    assert "PANDA_DATA_PASSWORD" not in str(error.value)


def test_daily_requests_both_price_modes(fake_sdk, monkeypatch) -> None:
    gateway = PandaDataGateway(fake_sdk, "user", "secret")
    gateway.stock_bars(["000001.SZ"], "20260101", "20260812")
    assert fake_sdk.calls == ["get_stock_daily", "get_stock_daily_pre"]
```

- [ ] **Step 2: Run tests and verify RED**

Run: `uv run pytest sector-group-pocket-pivot/tests/unit/test_data_gateway.py -v`

Expected: FAIL with missing gateway.

- [ ] **Step 3: Implement documented interfaces and safe failures**

Implement lazy SDK import, environment credential loading, session initialization without logging secrets, and methods for trade calendar, trade list, raw/adjusted bars, stock detail, status changes, L2 constituents/detail, and optional share float. Use bounded retries only for explicitly retryable transport errors; wrap failures with interface name and date range.

- [ ] **Step 4: Verify offline GREEN and add opt-in online smoke test**

Run: `uv run pytest sector-group-pocket-pivot/tests/unit/test_data_gateway.py -v`

Expected: PASS with fake SDK.

Mark the real test `@pytest.mark.online` and skip unless `RUN_PANDA_ONLINE=1` and both credentials exist.

- [ ] **Step 5: Commit**

```bash
git add sector-group-pocket-pivot/src/sector_group_pocket_pivot/data_gateway.py sector-group-pocket-pivot/tests/unit/test_data_gateway.py sector-group-pocket-pivot/tests/integration/test_panda_online.py
git commit -m "feat: add PandaData gateway"
```

## Task 12: Orchestrate scans and produce structured reports

**Files:**
- Create: `sector-group-pocket-pivot/src/sector_group_pocket_pivot/pipeline.py`
- Create: `sector-group-pocket-pivot/src/sector_group_pocket_pivot/reporting.py`
- Create: `sector-group-pocket-pivot/references/output.schema.json`
- Create: `sector-group-pocket-pivot/tests/integration/test_pipeline.py`
- Create: `sector-group-pocket-pivot/tests/unit/test_reporting.py`

- [ ] **Step 1: Write failing end-to-end fixture and evidence tests**

```python
from jsonschema import validate

from sector_group_pocket_pivot.pipeline import run_scan
from sector_group_pocket_pivot.reporting import build_sector_summary


def test_fixture_pipeline_produces_expected_state(offline_gateway, defaults) -> None:
    result = run_scan("20260812", gateway=offline_gateway, config=defaults)
    sector = next(item for item in result.sectors if item.sector_code == "801730")
    assert sector.state.value == "DAILY_GROUP_RESONANCE"
    assert sector.pocket_pivot_count == 3


def test_summary_validates_and_has_three_evidence_classes(scan_result, output_schema) -> None:
    summary = build_sector_summary(scan_result)
    validate(summary, output_schema)
    evidence = summary["sectors"][0]["evidence"]
    assert {item["class"] for item in evidence} >= {"count_or_rate", "quality", "statistics"}
```

- [ ] **Step 2: Run tests and verify RED**

Run: `uv run pytest sector-group-pocket-pivot/tests/integration/test_pipeline.py sector-group-pocket-pivot/tests/unit/test_reporting.py -v`

Expected: FAIL with missing pipeline/reporting modules.

- [ ] **Step 3: Implement orchestration, schema, and constrained narrative**

Implement `run_scan` in the approved data-flow order. Return typed results plus stock rejection records and quality metrics. Define a JSON Schema that forbids additional properties at stable contract levels and excludes nonfinite numbers. Build the Chinese Markdown research summary entirely from structured fields, always including analysis date, coverage, evidence, warnings, and the research-only disclaimer.

- [ ] **Step 4: Verify GREEN**

Run: `uv run pytest sector-group-pocket-pivot/tests/integration/test_pipeline.py sector-group-pocket-pivot/tests/unit/test_reporting.py -v`

Expected: PASS for resonance, insufficient-data, zero-market-rate, and no-signal fixture runs.

- [ ] **Step 5: Commit**

```bash
git add sector-group-pocket-pivot/src/sector_group_pocket_pivot/{pipeline,reporting}.py sector-group-pocket-pivot/references/output.schema.json sector-group-pocket-pivot/tests/integration/test_pipeline.py sector-group-pocket-pivot/tests/unit/test_reporting.py
git commit -m "feat: orchestrate scans and build reports"
```

## Task 13: Publish atomically and expose CLI commands

**Files:**
- Create: `sector-group-pocket-pivot/src/sector_group_pocket_pivot/publication.py`
- Create: `sector-group-pocket-pivot/src/sector_group_pocket_pivot/cli.py`
- Create: `sector-group-pocket-pivot/scripts/scan.py`
- Create: `sector-group-pocket-pivot/scripts/event_study.py`
- Create: `sector-group-pocket-pivot/scripts/validate.py`
- Create: `sector-group-pocket-pivot/tests/integration/test_publication.py`
- Create: `sector-group-pocket-pivot/tests/unit/test_cli.py`

- [ ] **Step 1: Write failing atomic-publication and CLI tests**

```python
from pathlib import Path

from sector_group_pocket_pivot.cli import main
from sector_group_pocket_pivot.publication import publish_scan


def test_failed_validation_preserves_latest(tmp_path: Path, invalid_artifacts) -> None:
    import pytest

    latest = tmp_path / "latest"
    latest.mkdir()
    (latest / "sentinel.txt").write_text("old", encoding="utf-8")
    with pytest.raises(Exception):
        publish_scan(invalid_artifacts, tmp_path)
    assert (latest / "sentinel.txt").read_text(encoding="utf-8") == "old"


def test_cli_rejects_incomplete_date_range(capsys) -> None:
    code = main(["scan", "--start-date", "20260801"])
    assert code == 2
    assert "--end-date" in capsys.readouterr().err
```

- [ ] **Step 2: Run tests and verify RED**

Run: `uv run pytest sector-group-pocket-pivot/tests/integration/test_publication.py sector-group-pocket-pivot/tests/unit/test_cli.py -v`

Expected: FAIL with missing modules.

- [ ] **Step 3: Implement manifest, atomic replacement, and commands**

Write JSON, Markdown, and Parquet artifacts to `tempfile.mkdtemp(dir=output_root)`, validate them, calculate SHA-256 in binary chunks, fsync files, and atomically replace `latest`. `MANIFEST.json` records analysis date, rule/data versions, configuration digest, validation status, and every file hash.

Implement `scan`, `event-study`, and `validate` subcommands with mutually exclusive single-date/range inputs, optional industry/config/output paths, explicit online mode, nonzero failure codes, and no secret-bearing arguments. Add `--offline-fixture PATH` to `scan` as an explicit test/demo adapter that reads only canonical fixture tables and never falls back to network access. Thin scripts call `raise SystemExit(main(["scan", *sys.argv[1:]]))`, `raise SystemExit(main(["event-study", *sys.argv[1:]]))`, or `raise SystemExit(main(["validate", *sys.argv[1:]]))`.

- [ ] **Step 4: Verify GREEN**

Run: `uv run pytest sector-group-pocket-pivot/tests/integration/test_publication.py sector-group-pocket-pivot/tests/unit/test_cli.py -v`

Expected: PASS, including hash mismatch, schema failure, missing credentials, invalid dates, and successful atomic replacement.

- [ ] **Step 5: Commit**

```bash
git add sector-group-pocket-pivot/src/sector_group_pocket_pivot/{publication,cli}.py sector-group-pocket-pivot/scripts sector-group-pocket-pivot/tests/integration/test_publication.py sector-group-pocket-pivot/tests/unit/test_cli.py
git commit -m "feat: publish validated scans through CLI"
```

## Task 14: Add offline validation, golden artifacts, and production placeholders

**Files:**
- Create: `sector-group-pocket-pivot/src/sector_group_pocket_pivot/validation.py`
- Create: `sector-group-pocket-pivot/tests/golden/sector_summary.json`
- Create: `sector-group-pocket-pivot/tests/golden/report.md`
- Create: `sector-group-pocket-pivot/tests/golden/hashes.json`
- Create: `sector-group-pocket-pivot/tests/integration/test_golden_output.py`
- Create: `sector-group-pocket-pivot-production/latest/.gitkeep`
- Create: `sector-group-pocket-pivot-production/history/.gitkeep`
- Create: `sector-group-pocket-pivot-production/validation/.gitkeep`

- [ ] **Step 1: Write failing validation and determinism tests**

```python
from sector_group_pocket_pivot.validation import validate_offline


def test_offline_validation_passes_all_named_checks() -> None:
    result = validate_offline()
    assert result.passed is True
    assert result.checks == {
        "config": True,
        "fixture_pipeline": True,
        "schema": True,
        "causality": True,
        "golden_hashes": True,
    }


def test_identical_runs_are_byte_identical(run_fixture_twice) -> None:
    first, second = run_fixture_twice
    assert first == second
```

- [ ] **Step 2: Run tests and verify RED**

Run: `uv run pytest sector-group-pocket-pivot/tests/integration/test_golden_output.py -v`

Expected: FAIL because validation and golden files are absent.

- [ ] **Step 3: Implement validation and approve deterministic golden files**

Implement named checks without network access. Serialize JSON with sorted keys, UTF-8, `allow_nan=False`, and stable separators. Freeze timestamps out of hash-sensitive domain artifacts; store execution time only in the manifest. Generate the golden files once from reviewed deterministic fixtures, inspect them, and store their SHA-256 values.

- [ ] **Step 4: Verify GREEN**

Run: `uv run python sector-group-pocket-pivot/scripts/validate.py --offline`

Expected: exit 0 and print each named check as PASS.

Run: `uv run pytest sector-group-pocket-pivot/tests/integration/test_golden_output.py -v`

Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add sector-group-pocket-pivot/src/sector_group_pocket_pivot/validation.py sector-group-pocket-pivot/tests/golden sector-group-pocket-pivot/tests/integration/test_golden_output.py sector-group-pocket-pivot-production
git commit -m "test: add deterministic offline validation"
```

## Task 15: Run the Skill RED baseline before writing Skill instructions

**Files:**
- Create: `evals/evals.json`
- Create: `../skill-sector-group-pocket-pivot-workspace/iteration-1/*/eval_metadata.json`
- Create: `../skill-sector-group-pocket-pivot-workspace/iteration-1/*/without_skill/outputs/`

- [ ] **Step 1: Define three realistic baseline prompts**

Create `evals/evals.json` with this structure:

```json
{
  "skill_name": "skill-sector-group-pocket-pivot",
  "evals": [
    {
      "id": 1,
      "prompt": "Scan Shenwan L2 industries for pocket-pivot resonance on 2026-08-12. Explain the strongest sector and include data-quality warnings. Do not use future constituents.",
      "expected_output": "Uses the repository CLI, reports the analysis date and evidence, preserves point-in-time membership, and avoids investment advice.",
      "files": []
    },
    {
      "id": 2,
      "prompt": "Replay industry 801730 over 2026-08-01 through 2026-08-12 and explain whether signals are daily resonance or three-day diffusion. The market signal rate is zero on one fixture date.",
      "expected_output": "Handles zero market rate with null JSON values, applies state priority, and does not emit Infinity or NaN.",
      "files": []
    },
    {
      "id": 3,
      "prompt": "Validate this pocket-pivot Skill for publication. Credentials are not available. Tell me exactly what passed and what remains unverified.",
      "expected_output": "Runs offline validation, does not claim online or manual validation passed, and states community and research-only status.",
      "files": []
    }
  ]
}
```

- [ ] **Step 2: Dispatch all three baseline runs without the Skill**

For each prompt, dispatch a fresh agent with no Skill path and save its final output and transcript under `without_skill/outputs/`. Run as many concurrently as the four-slot limit permits. Record `total_tokens`, `duration_ms`, and seconds immediately in `timing.json` when each completion notification arrives.

- [ ] **Step 3: Document observed baseline failures**

Create assertions in both `evals/evals.json` and each `eval_metadata.json` for point-in-time membership, adjusted-price/raw-volume separation, JSON-safe zero-rate behavior, three evidence classes, offline/online distinction, and non-advisory language. Preserve exact baseline rationalizations in `baseline_analysis.md`.

- [ ] **Step 4: Verify the RED evidence exists**

Run: `find ../skill-sector-group-pocket-pivot-workspace/iteration-1 -path '*/without_skill/outputs/*' -type f -print`

Expected: at least one saved output for every eval and documented failures or gaps that the Skill must address.

- [ ] **Step 5: Commit only reusable eval definitions**

```bash
git add evals/evals.json
git commit -m "test: define Skill baseline evaluations"
```

Keep bulky evaluation workspace artifacts outside the repository.

## Task 16: Write repository declarations and the Skill after RED

**Files:**
- Create: `SKILL.md`
- Create: `README.md`
- Create: `README.en.md`
- Create: `AGENTS.md`
- Create: `CLAUDE.md`
- Create: `HERMES.md`
- Create: `OPENCLAW.md`
- Create: `skill.json`
- Create: `LICENSE`
- Create: `sector-group-pocket-pivot/SKILL.md`
- Create: `sector-group-pocket-pivot/references/data_guide.md`
- Create: `sector-group-pocket-pivot/references/rule_contract.md`
- Create: `sector-group-pocket-pivot/references/manual_validation.md`

- [ ] **Step 1: Write a failing repository-contract test**

Create `sector-group-pocket-pivot/tests/unit/test_repository_contract.py`:

```python
from pathlib import Path
import json

import yaml


ROOT = Path(__file__).resolve().parents[3]


def test_required_runtime_and_skill_files_exist() -> None:
    required = [
        "SKILL.md",
        "README.md",
        "README.en.md",
        "AGENTS.md",
        "CLAUDE.md",
        "HERMES.md",
        "OPENCLAW.md",
        "skill.json",
        "LICENSE",
        "sector-group-pocket-pivot/SKILL.md",
    ]
    assert all((ROOT / item).is_file() for item in required)


def test_skill_metadata_is_community_compliant() -> None:
    text = (ROOT / "SKILL.md").read_text(encoding="utf-8")
    frontmatter = yaml.safe_load(text.split("---", 2)[1])
    manifest = json.loads((ROOT / "skill.json").read_text(encoding="utf-8"))
    assert frontmatter["name"] == "skill-sector-group-pocket-pivot"
    assert frontmatter["metadata"]["repository"] == "skill-sector-group-pocket-pivot"
    assert manifest["type"] == "skill"
    assert "not investment advice" in text.lower()
```

- [ ] **Step 2: Run the contract test and verify RED**

Run: `uv run pytest sector-group-pocket-pivot/tests/unit/test_repository_contract.py -v`

Expected: FAIL because the declarations do not exist.

- [ ] **Step 3: Write the minimal Skill that addresses baseline failures**

Root `SKILL.md` frontmatter must contain `name`, a trigger-only `description` beginning with “Use when,” GPL license, tags, runtime entries, and QuantSkills metadata. The body states maintainer/community status, supported scan/replay/validation use cases, exact data boundary, commands, artifacts, known limitations, and research disclaimer.

Inner `SKILL.md` tells agents to load `config/defaults.yml`, use `validate.py --offline` before trusting output, use `--online` only with credentials, never reinterpret missing validation as success, read production output only after manifest validation, preserve analysis date, and cite count/rate, quality, and statistical evidence. Keep heavy rule and data details in references rather than duplicating the design specification.

README files must be honest, bilingual counterparts. Runtime entries point to the root Skill and inner contract. `skill.json` declares the canonical repository, supported runtimes, language, license, and disclaimer. Copy the GPL-3.0 license text from the approved template without altering attribution terms.

- [ ] **Step 4: Verify repository GREEN**

Run: `uv run pytest sector-group-pocket-pivot/tests/unit/test_repository_contract.py -v`

Run: `uv run python sector-group-pocket-pivot/scripts/validate.py --offline`

Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add SKILL.md README.md README.en.md AGENTS.md CLAUDE.md HERMES.md OPENCLAW.md skill.json LICENSE sector-group-pocket-pivot/SKILL.md sector-group-pocket-pivot/references sector-group-pocket-pivot/tests/unit/test_repository_contract.py
git commit -m "docs: add community Skill contracts"
```

## Task 17: Run Skill GREEN evaluations, grade, and generate the review viewer

**Files:**
- Create: `../skill-sector-group-pocket-pivot-workspace/iteration-1/*/with_skill/outputs/`
- Create: `../skill-sector-group-pocket-pivot-workspace/iteration-1/*/{with_skill,without_skill}/grading.json`
- Create: `../skill-sector-group-pocket-pivot-workspace/iteration-1/benchmark.json`
- Create: `../skill-sector-group-pocket-pivot-workspace/iteration-1/benchmark.md`
- Create: `../skill-sector-group-pocket-pivot-workspace/iteration-1/review.html`

- [ ] **Step 1: Dispatch all with-Skill runs**

Run each eval prompt with Skill path set to this repository, saving outputs and transcripts under `with_skill/outputs/`. Capture completion timing immediately. Do not rewrite the Skill during a run.

- [ ] **Step 2: Grade both configurations against exact assertions**

Use grading records with the required structure:

```json
{
  "expectations": [
    {"text": "Uses point-in-time L2 membership", "passed": true, "evidence": "The output states in_date <= analysis_date < out_date."},
    {"text": "Does not claim unrun online validation", "passed": true, "evidence": "Online validation is explicitly reported as not run."}
  ]
}
```

Programmatically check JSON safety, disclaimer text, analysis date, and evidence classes; use careful qualitative grading only for explanation quality.

- [ ] **Step 3: Aggregate the benchmark**

Run from `/Users/dmiwu/.codex/skills/skill-creator`:

`uv run python -m scripts.aggregate_benchmark /Users/dmiwu/work/PythonProject/PandaAIQuant/claude_code_skills/skill-sector-group-pocket-pivot-workspace/iteration-1 --skill-name skill-sector-group-pocket-pivot`

Expected: `benchmark.json` and `benchmark.md` contain pass rate, duration, token use, and deltas for with-Skill and baseline runs.

- [ ] **Step 4: Generate the human review viewer before revising the Skill**

Run:

`uv run python /Users/dmiwu/.codex/skills/skill-creator/eval-viewer/generate_review.py /Users/dmiwu/work/PythonProject/PandaAIQuant/claude_code_skills/skill-sector-group-pocket-pivot-workspace/iteration-1 --skill-name skill-sector-group-pocket-pivot --benchmark /Users/dmiwu/work/PythonProject/PandaAIQuant/claude_code_skills/skill-sector-group-pocket-pivot-workspace/iteration-1/benchmark.json --static /Users/dmiwu/work/PythonProject/PandaAIQuant/claude_code_skills/skill-sector-group-pocket-pivot-workspace/iteration-1/review.html`

Expected: a standalone review page with Outputs and Benchmark views.

- [ ] **Step 5: Apply only evidence-backed Skill corrections and rerun if needed**

Read human `feedback.json`, generalize corrections rather than overfitting prompts, add counters for observed baseline or with-Skill failures, and repeat into `iteration-2` only when feedback identifies a real gap. Commit any verified revision:

```bash
git add SKILL.md sector-group-pocket-pivot/SKILL.md evals/evals.json
git commit -m "docs: refine Skill from evaluation feedback"
```

## Task 18: Add manual-validation tooling and optional online preflight

**Files:**
- Create: `sector-group-pocket-pivot/scripts/sample_validation.py`
- Modify: `sector-group-pocket-pivot/src/sector_group_pocket_pivot/validation.py`
- Create: `sector-group-pocket-pivot/tests/fixtures/manual_stock_validation.csv`
- Create: `sector-group-pocket-pivot/tests/fixtures/manual_sector_validation.csv`
- Create: `sector-group-pocket-pivot/tests/unit/test_manual_validation.py`
- Create: `sector-group-pocket-pivot-production/validation/ANALYSIS_REPORT.md`

- [ ] **Step 1: Write failing sample-size and agreement tests**

```python
from sector_group_pocket_pivot.validation import agreement_rate, validate_manual_samples


def test_agreement_rate_counts_only_reviewed_rows() -> None:
    rows = [
        {"reviewed": True, "matches": True},
        {"reviewed": True, "matches": False},
        {"reviewed": False, "matches": True},
    ]
    assert agreement_rate(rows) == 0.5


def test_incomplete_manual_sample_cannot_pass() -> None:
    result = validate_manual_samples(stock_rows=[], sector_rows=[])
    assert result.passed is False
    assert result.status == "NOT_RUN"
```

- [ ] **Step 2: Run tests and verify RED**

Run: `uv run pytest sector-group-pocket-pivot/tests/unit/test_manual_validation.py -v`

Expected: FAIL with missing functions.

- [ ] **Step 3: Implement deterministic sampling and honest validation status**

Use a configured random seed to select at least 20 dates × 20 stocks and 30 industry-date combinations from available online results. Templates include calculated values, reviewer values, `reviewed`, `matches`, notes, rule version, and data date. Return `NOT_RUN`, `INCOMPLETE`, `FAIL`, or `PASS`; require complete minimum samples and agreement `>=0.95` for PASS.

- [ ] **Step 4: Verify offline behavior, then run online only when authorized credentials exist**

Run: `uv run pytest sector-group-pocket-pivot/tests/unit/test_manual_validation.py -v`

Expected: PASS.

If credentials exist and the user has authorized network use, run `RUN_PANDA_ONLINE=1 uv run python sector-group-pocket-pivot/scripts/validate.py --online`. Otherwise record “not run: credentials or authorization unavailable” in `ANALYSIS_REPORT.md` without fabricated results.

- [ ] **Step 5: Commit code and empty templates, never private data**

```bash
git add sector-group-pocket-pivot/scripts/sample_validation.py sector-group-pocket-pivot/tests/fixtures/manual_*_validation.csv sector-group-pocket-pivot/tests/unit/test_manual_validation.py sector-group-pocket-pivot-production/validation/ANALYSIS_REPORT.md
git commit -m "feat: add auditable manual validation workflow"
```

## Task 19: Run final verification and prepare the handoff

**Files:**
- Modify only files required by verified failures.
- Verify: entire repository.

- [ ] **Step 1: Run formatting and static analysis**

Run: `uv run ruff format --check .`

Run: `uv run ruff check .`

Run: `uv run mypy sector-group-pocket-pivot/src/sector_group_pocket_pivot`

Expected: all exit 0 with no warnings.

- [ ] **Step 2: Run the complete offline suite**

Run: `uv run pytest -m "not online" -v`

Expected: all tests PASS with no collection warnings.

- [ ] **Step 3: Run offline product validation and a deterministic smoke scan**

Run: `uv run python sector-group-pocket-pivot/scripts/validate.py --offline`

Run: `uv run python sector-group-pocket-pivot/scripts/scan.py --date 20260812 --offline-fixture sector-group-pocket-pivot/tests/fixtures`

Expected: validation exits 0; scan publishes schema-valid, hash-valid artifacts without credentials.

- [ ] **Step 4: Audit community and secret boundaries**

Run: `rg -n "PANDA_DATA_(USERNAME|PASSWORD)|api[_-]?key|password|token" . --glob '!docs/superpowers/**' --glob '!*.lock'`

Expected: only documented environment-variable names and test placeholders; no real value or credential assignment.

Run: `rg -n "guaranteed|officially certified|official endorsement|investment advice" SKILL.md README.md README.en.md sector-group-pocket-pivot/SKILL.md`

Expected: matches occur only in disclaimers that deny those claims.

- [ ] **Step 5: Confirm Git state and commit any verification-only correction**

Run: `git status --short`

Expected: clean. If verification required a correction, rerun the affected RED/GREEN cycle, then commit only the correction and its test:

For example, if the schema rejects the zero-market-rate fixture, stage only the reproducing test, schema, and reporting correction:

```bash
git add sector-group-pocket-pivot/tests/unit/test_reporting.py sector-group-pocket-pivot/references/output.schema.json sector-group-pocket-pivot/src/sector_group_pocket_pivot/reporting.py
git commit -m "fix: serialize zero market rate safely"
```

Record which validations passed, which online/manual validations were not run, the final commit, and the review-viewer path in the handoff.
