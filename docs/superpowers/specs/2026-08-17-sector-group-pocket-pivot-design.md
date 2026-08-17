# Sector Group Pocket Pivot Resonance Scanner Skill — Design Specification

Date: 2026-08-17

Status: Section-by-section design approved; awaiting final specification review

Canonical name: `skill-sector-group-pocket-pivot`

Working directory: `claude_code_skills/skill-sector_group_pocket_pivot`

## 1. Objective and scope

This project delivers a runnable, testable, and replayable QuantSkills Community Project. It detects stock-level pocket pivots in A-share Shenwan Level-2 industries and evaluates sector-level resonance using signal counts, participation rates, an ex-sector all-A-share benchmark, statistical significance, signal quality, and three-day diffusion.

V1 is an end-of-day research tool only. It excludes intraday scanning, auction-period scanning, concept sectors, participant or “smart money” identification, target prices, stop prices, return forecasts, order execution, and position management. Every artifact must state that it is for research and education only, is not investment advice, and does not promise returns. The project must not imply official certification or endorsement by QuantSkills, PandaData, any exchange, or any index provider.

## 2. Delivery structure

The implementation will use a modular Python package, a standalone PandaData gateway, deterministic domain logic, offline fixtures, and optional online integration tests. The repository root follows the multi-runtime Skill format of `skill-munger-mental-model`, augmented with the configuration, schema, validation, and production-artifact contracts used by the related market scanner project.

```text
skill-sector_group_pocket_pivot/
├── SKILL.md
├── README.md
├── README.en.md
├── AGENTS.md
├── CLAUDE.md
├── HERMES.md
├── OPENCLAW.md
├── LICENSE
├── skill.json
├── pyproject.toml
├── sector-group-pocket-pivot/
│   ├── SKILL.md
│   ├── config/defaults.yml
│   ├── references/
│   │   ├── data_guide.md
│   │   ├── rule_contract.md
│   │   ├── output.schema.json
│   │   └── manual_validation.md
│   ├── scripts/
│   │   ├── scan.py
│   │   ├── event_study.py
│   │   └── validate.py
│   ├── src/sector_group_pocket_pivot/
│   │   ├── config.py
│   │   ├── models.py
│   │   ├── errors.py
│   │   ├── data_gateway.py
│   │   ├── normalization.py
│   │   ├── eligibility.py
│   │   ├── indicators.py
│   │   ├── bases.py
│   │   ├── pivots.py
│   │   ├── scoring.py
│   │   ├── statistics.py
│   │   ├── sectors.py
│   │   ├── event_study.py
│   │   ├── reporting.py
│   │   ├── publication.py
│   │   └── cli.py
│   └── tests/
│       ├── unit/
│       ├── integration/
│       ├── golden/
│       └── fixtures/
└── sector-group-pocket-pivot-production/
    ├── latest/
    ├── history/
    └── validation/
```

Skill metadata and the recommended upstream repository name use the lowercase, hyphenated name `skill-sector-group-pocket-pivot`. The local working directory retains the underscore-based name already created by the user; it must not be presented as the recommended repository name.

## 3. Module responsibilities

- `data_gateway` calls PandaData and returns raw responses; it contains no domain decisions.
- `normalization` converts responses into strict canonical tables and rejects duplicate keys, invalid ordering, illegal dates, and incompatible fields.
- `eligibility` reconstructs point-in-time stock universes and industry membership.
- `indicators` computes adjusted-price indicators and unadjusted volume/amount indicators.
- `bases` searches for and explains the longest valid base.
- `pivots` applies strict signal gates, classifies signals, and records failure reasons.
- `scoring` implements versioned stock-quality and sector-strength mappings.
- `statistics` implements the ex-sector benchmark, one-sided Fisher exact test, and diagnostic Z-score.
- `sectors` aggregates daily states and three-day diffusion states.
- `event_study` evaluates forward historical behavior but never participates in signal generation.
- `reporting` produces structured output and evidence-constrained natural-language explanations.
- `publication` performs atomic publication after validation and records artifact hashes.
- `cli` orchestrates modules without duplicating domain logic.

Core algorithms accept only canonical tables and immutable configuration. They never access the network directly, so offline tests do not require credentials.

## 4. PandaData interface contract

The implementation uses the following interfaces from the latest PandaData documentation:

| Interface | Purpose | Required fields |
|---|---|---|
| `get_trade_cal` | Trading dates and lookback windows | `nature_date`, `is_trade` |
| `get_trade_list` | Point-in-time tradable stock universe | `date`, `symbol` |
| `get_stock_daily` | Raw prices, volume, amount, suspension, and price limits | `date`, `symbol`, OHLC, `volume`, `amount`, `pre_close`, `trade_status`, `limit_up`, `limit_down` |
| `get_stock_daily_pre` | Forward-adjusted OHLC | `date`, `symbol`, OHLC |
| `get_stock_detail` | Listing, delisting, and current reference status | `listed_date`, `de_listed_date`, `special_type`, `status` |
| `get_stock_status_change` | Historical risk-warning changes | `change_date`, `type`, `description`, `name` |
| `get_industry_constituents` | Historical Shenwan L2 membership | `stock_symbol`, `l2_code`, `l2_name`, `in_date`, `out_date` |
| `get_industry_detail` | Industry names and levels | `industry_code`, `industry_name`, `level` |
| `get_share_float` | Optional liquidity context | `date`, `free_circulation` |

Authentication is read only from the `PANDA_DATA_USERNAME` and `PANDA_DATA_PASSWORD` environment variables. Credentials must never appear in arguments, configuration files, logs, fixtures, caches, reports, or Git history.

## 5. Point-in-time data flow

`analysis_date` is the sole time anchor:

1. Confirm that it is a trading day and retrieve at least 140 trading days for indicator warm-up.
2. Build the historical stock universe from `get_trade_list(analysis_date)`.
3. Reconstruct listing, delisting, and historical ST/risk-warning status from reference and status-change data.
4. Include an industry membership only when `in_date <= analysis_date` and `out_date` is empty or `out_date > analysis_date`.
5. Fetch raw and forward-adjusted daily bars separately and merge them one-to-one on `(symbol, date)`.
6. Apply data-quality, tradability, 60-trading-day listing-age, and 60-day history gates.
7. Generate bases, stock signals, quality scores, sector aggregates, ex-sector benchmarks, states, strength scores, and reports in that order.

Current constituents must never be backfilled into history. Future status changes and future trade lists must never be used. Raw volume and amount must never be adjusted.

The API example suggests that `get_stock_daily_pre.pre_close` may remain unadjusted. Therefore returns and down days are computed from adjacent forward-adjusted closes. Raw `pre_close` is used only for raw-price and price-limit consistency checks.

## 6. Eligibility and data quality

The default eligible universe excludes risk-warning stocks, suspended stocks, delisted stocks, stocks absent from the point-in-time trade list, stocks listed for fewer than 60 trading days, stocks with fewer than 60 historical trading days, zero-volume or zero-amount rows, one-price limit days, and unresolved corporate-action inconsistencies.

An industry requires at least eight eligible members and data coverage of at least `0.90`. Otherwise, it returns `InsufficientData` and no group-direction conclusion.

Corporate-action consistency is checked through same-day implied adjustment factors:

```text
raw_open / adjusted_open
raw_high / adjusted_high
raw_low / adjusted_low
raw_close / adjusted_close
```

All source prices must be positive, and the largest relative deviation of the four factors from the close factor must not exceed `1e-6`. The factor may change between trading days, so a valid ex-rights event is not rejected merely because the factor changes. Inconsistent same-day factors, missing price modes, or raw limit fields that materially contradict raw prices produce `CORPORATE_ACTION_MISMATCH`.

General price comparison uses absolute tolerance `1e-10` and relative tolerance `1e-9`; adjustment-factor comparison uses `1e-6`. These defaults are versioned configuration.

## 7. Indicator definitions

```text
AdjustedReturn[i] = AdjustedClose[i] / AdjustedClose[i-1] - 1

TR[i] = max(
  AdjustedHigh[i] - AdjustedLow[i],
  abs(AdjustedHigh[i] - AdjustedClose[i-1]),
  abs(AdjustedLow[i] - AdjustedClose[i-1])
)

ATR20[i] = simple mean of the latest 20 valid TR values
```

The signal-day price-strength gate uses `ATR20[t-1] / AdjustedClose[t-1]`, preventing the current bar from changing its own threshold. MA10 and MA20 are simple moving averages that include the signal-day close. The volume moving average is the mean raw volume over the 20 trading days before the signal date and excludes the current day.

## 8. Candidate-base contract

Candidate windows are checked in the order `40, 30, 20, 15`, all ending at `t-1`. The first passing window is the longest valid base.

Each window requires:

- valid OHLC coverage of at least `0.90`;
- valid adjacent-return and TR coverage of at least `0.90`;
- no forward-filling of prices, volume, or suspended rows;
- complete raw volume on every valid down day.

For odd-length windows, the first and last `floor(n/2)` valid observations form equal halves. The middle observation is excluded from half-to-half comparisons but remains part of the base high, base low, and trend checks.

```text
BaseRange = BaseHigh / BaseLow - 1
BaseRange <= max(0.20, 4 * ATR20Percent[t-1])
```

At least two of four contraction conditions must pass:

1. second-half mean ATR / first-half mean ATR `<= 1.10`;
2. second-half return standard deviation / first-half return standard deviation `<= 1.10`;
3. second-half mean intraday range / first-half mean intraday range `<= 1.10`;
4. latest-five-valid-day range `< BaseRange`.

Intraday range is `(AdjustedHigh-AdjustedLow)/PreviousAdjustedClose`. When a ratio denominator is zero, the ratio equals 1 if the numerator is also zero; otherwise it equals positive infinity and that condition fails.

Trend constraints are:

- regress MA20 on the base bar index with ordinary least squares; `normalized_slope = slope_per_bar / mean(MA20)` must be `>= -0.002`;
- `AdjustedClose[t-1]/AdjustedClose[t-6]-1 <= 0.15`;
- every computable three-return run in the base must satisfy `AdjustedClose[i]/AdjustedClose[i-3]-1 <= 0.20`.

## 9. Strict stock-level pocket pivot

Price gates:

```text
AdjustedClose[t] > AdjustedClose[t-1]
AdjustedClose[t] > AdjustedOpen[t]
AdjustedReturn[t] >= max(0.02, 0.8 * ATR20Percent[t-1])
```

A base down day is `AdjustedClose[i] < AdjustedClose[i-1]`. At least one valid down day must exist, and volume must satisfy:

```text
RawVolume[t] >= max(RawVolume[all valid base down days])
RawVolume[t] / mean(RawVolume[t-20:t-1]) >= 1.20
```

Bar quality and liquidity gates:

```text
CloseLocationValue = (AdjustedClose[t] - AdjustedLow[t]) /
                     (AdjustedHigh[t] - AdjustedLow[t])

CloseLocationValue >= 0.60
RawAmount[t] >= 30_000_000
mean(RawAmount[t-20:t-1]) >= 30_000_000
```

A raw bar with `high == low` is excluded as a one-price day.

Position gates:

```text
AdjustedClose[t] / MA10[t] - 1 <= 0.10
AdjustedClose[t] / MA20[t] - 1 <= 0.15
AdjustedClose[t-1] <= BaseHigh * 1.05
```

Signal types are assigned in this priority order:

- `BREAKOUT`: the prior close was not above the base high and the current close breaks it for the first time;
- `MA_RECLAIM`: not a breakout, and the current close crosses upward through MA10 or MA20;
- `IN_BASE`: neither of the above and the current close is not above the base high;
- `TREND_CONTINUATION`: any remaining strict signal; reported separately and excluded from V1 strict sector statistics.

## 10. Stock failure reasons

`primary_failure_reason` is the first applicable item in the following order, while `all_failure_reasons` retains every applicable reason:

```text
INSUFFICIENT_DATA
INELIGIBLE_SECURITY
CORPORATE_ACTION_MISMATCH
ONE_PRICE_LIMIT
NO_VALID_BASE
INSUFFICIENT_DOWN_DAYS
WEAK_PRICE_ACTION
VOLUME_NOT_EXCEED_DOWN_DAY
LOW_VOLUME_RATIO
LOW_CLOSE_LOCATION
OVER_EXTENDED
LOW_LIQUIDITY
```

Identical input, configuration, and rule version must produce the same primary reason and full reason set.

## 11. Stock quality score

All piecewise mappings use linear interpolation between nodes and clamp outside the endpoints. Internal calculations retain six decimal places; display values use two.

### 11.1 VolumeStrength

- `volume/max_down_volume`: `1.0→50, 1.2→70, 1.5→90, 2.0→100`;
- `volume/prior_ma20_volume`: `1.2→50, 1.5→75, 2.0→100`;
- component weights: `60%/40%`.

### 11.2 CloseQuality

- CLV: `0.60→50, 0.75→75, 0.90→100`;
- candle body gain `(close-open)/open`: `0→20, 0.02→60, 0.05→100`;
- upper-shadow ratio: `0→100, 0.15→80, 0.30→50, 0.50→0`;
- component weights: `50%/30%/20%`.

### 11.3 BaseContraction

ATR, return-volatility, and intraday-range second-half/first-half ratios use:

`0.60→100, 0.80→85, 1.00→65, 1.10→50, 1.30→0`

The latest-five-day-range/BaseRange ratio uses:

`0.25→100, 0.50→80, 0.75→60, 1.00→50, 1.20→0`

The four components are equally weighted.

### 11.4 PositionQuality

- positive MA10 extension: `0→100, 0.05→80, 0.10→50`;
- positive MA20 extension: `0→100, 0.075→80, 0.15→50`;
- negative extension is scored as zero extension and receives no additional reward;
- base position `(close-base_low)/(base_high-base_low)`: `0→0, 0.5→50, 0.8→85, 1.0→100, 1.05→80, 1.20→0`;
- component weights: `35%/35%/30%`.

### 11.5 LiquidityQuality

- percentile of current amount against up to 250 preceding daily amount observations;
- percentile of the prior-20-day mean amount against up to 250 preceding historical MA20 amount values;
- percentile definition: `count(historical values <= current value) / sample size`;
- equal component weights, with at least 20 historical observations required for each component.

```text
PocketPivotQuality =
  0.30 * VolumeStrength +
  0.25 * CloseQuality +
  0.20 * BaseContraction +
  0.15 * PositionQuality +
  0.10 * LiquidityQuality
```

Grades are `A >= 80`, `B >= 65`, `C >= 50`, and `WEAK < 50`. Only strict signals other than `TREND_CONTINUATION` with quality of at least 50 enter sector statistics.

## 12. Ex-sector market benchmark and significance

```text
SectorRate = SectorSignals / SectorEligible
MarketRate = OutsideSectorSignals / OutsideSectorEligible
```

Multiple valid Shenwan L2 memberships for the same stock on the same date are a data-quality error and must not be double-counted.

The one-sided Fisher exact test uses `alternative="greater"` and the table:

```text
[[SectorSignals, SectorEligible - SectorSignals],
 [OutsideSignals, OutsideEligible - OutsideSignals]]
```

```text
GroupZScore = (SectorRate - MarketRate) /
              sqrt(MarketRate * (1 - MarketRate) / SectorEligible)
```

When `MarketRate=0`, output `rate_multiple=null`, `rate_multiple_infinite=true`, and `group_zscore=null`; the Fisher test still runs. JSON must never contain non-standard `Infinity` or `NaN` values.

## 13. Sector states

Strict daily group resonance requires all of:

```text
SectorEligible >= 8
Coverage >= 0.90
SectorSignals >= 3
SectorRate >= 0.15
SectorRate >= 2 * MarketRate
FisherPValue < 0.05
MedianQuality >= 65
```

If the market rate is zero, the relative-multiple gate passes automatically, but no other gate is relaxed.

Three-day diffusion fixes the member set to stocks that remain eligible members of the industry on the analysis date. The outside benchmark is likewise fixed to analysis-date eligible all-A-share stocks outside the industry. A signal is counted only if its stock was also eligible on the signal date.

`new_1` is the first-day signal set, `new_2` is the second-day set excluding day one, and `new_3` is the third-day set excluding the first two days. “No two consecutive declines” means the state fails when both `len(new_2) < len(new_1)` and `len(new_3) < len(new_2)` are true.

The three-day de-duplicated Fisher table is:

```text
[[ThreeDaySectorUnique, CurrentSectorEligible - ThreeDaySectorUnique],
 [ThreeDayOutsideUnique, CurrentOutsideEligible - ThreeDayOutsideUnique]]
```

Three-day diffusion requires:

- at least four distinct triggered members;
- distinct-member coverage of at least `0.20`;
- no two consecutive declines in newly triggered member counts;
- a three-day distinct industry rate at least twice the corresponding outside-market rate;
- one-sided Fisher `p < 0.05` on the de-duplicated table;
- at least two stocks with quality of at least 65.

When the three-day outside-market rate is zero, the multiple gate passes as in the daily rule, while count, coverage, quality, and Fisher gates remain unchanged.

State priority is:

```text
INSUFFICIENT_DATA
DAILY_GROUP_RESONANCE
THREE_DAY_DIFFUSION
NO_SIGNAL
LEADER_ISOLATED
ISOLATED_PIVOT
GROUP_EMERGENCE
```

`LEADER_ISOLATED` requires only one or two signals, median quality of at least 80, and every signal stock’s prior-20-day mean amount to rank in the industry’s top 20%. The proxy field is explicitly named `liquidity_leader_proxy`; it must never be described as confirmed leadership or participant identity.

## 14. Sector strength score

```text
GroupPocketPivotScore =
  0.30 * SectorTriggerRateScore +
  0.25 * MarketExcessScore +
  0.20 * MedianQualityScore +
  0.15 * BreadthCoverageScore +
  0.10 * SectorPriceConfirmationScore
```

- `SectorTriggerRateScore` is the average-rank percentile across all eligible industries.
- `MarketExcessScore` combines the rate-multiple score at 60% and `clip(-log10(max(p, 1e-12))/3*100, 0, 100)` at 40%.
- Rate-multiple nodes are `1→0, 2→60, 4→85, 8→100`; if the market rate is zero and the sector has a signal, the component equals 100.
- `MedianQualityScore` is the median stock-signal quality.
- `BreadthCoverageScore` is 60% of current participation relative to a 30% target plus 40% of three-day new-member coverage relative to a 30% target.
- `SectorPriceConfirmationScore` is 40% current adjusted equal-weight sector-return percentile, 30% advancing-eligible-member percentage, and 30% sector raw-amount change versus its prior-20-day mean.
- Amount-change nodes are `-0.20→0, 0→50, 0.50→100`.

Average-rank percentile uses `method="average"`; a sole comparable industry receives 50. Price confirmation never changes a hard state and contributes only 10% of the total score. Strength is `null` for `NO_SIGNAL`, `LEADER_ISOLATED`, `ISOLATED_PIVOT`, and `INSUFFICIENT_DATA`; it is calculated only for `GROUP_EMERGENCE`, `DAILY_GROUP_RESONANCE`, and `THREE_DAY_DIFFUSION`.

## 15. Event study

The event-date eligible industry cohort is fixed and used to calculate forward 1-, 5-, 10-, and 20-trading-day equal-weight industry return, equal-weight all-A-share return, excess return, win rate, maximum adverse excursion, effective sample size, and coverage. Missing endpoint prices are never forward-filled, and coverage is reported separately for every horizon.

Forward returns may appear only in research artifacts. They must never feed back into a signal, score, threshold, state, or same-day explanation. Every parameter change increments the rule version and records its rationale; historical returns must not be used for repeated outcome-targeted tuning.

## 16. CLI

```bash
python scripts/scan.py --date 20260812
python scripts/scan.py --start-date 20260801 --end-date 20260812
python scripts/scan.py --date 20260812 --industry 801730
python scripts/event_study.py --start-date 20240101 --end-date 20251231
python scripts/validate.py --offline
python scripts/validate.py --online
```

`scan` supports explicit configuration and output-root paths. Without date arguments, it must not silently select an incomplete intraday session. Online commands exit with a clear error code when credentials are missing; offline validation always remains runnable.

## 17. Published artifacts

The scanner writes to a temporary directory on the target filesystem. Only after schema, coverage, hash, and integrity checks pass does it atomically replace `latest/`:

- `sector_summary.json`: sector states, ranking, evidence, and warnings;
- `stock_signals.parquet`: bases, signals, component scores, and reason codes;
- `sector_daily.parquet`: sector statistics, benchmarks, significance, and three-day fields;
- `report.md`: Chinese research summary, preserving the V1 output language required by the application guide;
- `quality.json`: coverage, anomaly counts, interfaces, and validation results;
- `MANIFEST.json`: rule version, data version, analysis date, configuration summary, file hashes, and publication status.

Event studies are written to separately versioned history directories. A failed run must not modify the existing `latest/` directory.

Every group conclusion includes at least count/rate evidence, quality evidence, and statistical evidence. A three-day state also includes diffusion evidence. Natural-language output may only restate structured fields and must not introduce unsupported conclusions.

## 18. Error handling

- Stock-level failures retain reason codes while processing continues for other stocks.
- An industry with too few members or inadequate coverage returns `InsufficientData`.
- Authentication failure, interface outage, schema drift, duplicate primary keys, illegal dates, or publication-validation failure exits nonzero.
- Network retries apply only to explicitly retryable errors, use a finite attempt count, and use backoff.
- Exceptions must not be swallowed, and partial results must not be published.
- Every error includes the analysis date and interface or processing stage without exposing credentials.

## 19. Testing and acceptance

Implementation follows test-driven development: write each domain-behavior test first, verify the expected failure, and then write the minimum implementation.

### 19.1 Unit tests

- TR, ATR20, moving averages, returns, and window boundaries;
- odd-window splitting and longest-base selection;
- all four contraction conditions and zero denominators;
- three-return and five-return trend constraints;
- maximum down-day volume excluding the analysis date;
- every stock hard gate, failure priority, and signal type;
- every score node, interpolation, clamp, and weighted total;
- Fisher table, zero market rate, and Z-score;
- daily/three-day states and state priority;
- sector strength and tied ranks.

### 19.2 Property and causality tests

- every score remains in `[0,100]`;
- input row order does not change the result;
- duplicate primary keys are rejected;
- identical input, configuration, and version produce byte-identical structured output;
- modifying data after the analysis date does not change historical signals;
- changing current constituents does not backfill historical membership;
- forward returns do not alter pre-event signals.

### 19.3 Integration and golden tests

- normalization of every required PandaData response;
- one-to-one alignment of raw volume/amount with adjusted OHLC;
- reconstruction of historical ST, listing, delisting, and L2 membership;
- fixed fixtures produce fixed JSON, Markdown, and SHA-256 hashes;
- publication failure does not contaminate `latest/`;
- online tests run only when explicitly enabled and credentials are present.

### 19.4 Manual validation

Provide sampling tools, CSV templates, and agreement calculations for at least 20 trading days with 20 stocks per day, and at least 30 industry-date combinations. Without real data and recorded human review, the project must not claim that it achieved 95% agreement.

## 20. Community compliance

The root `SKILL.md` identifies maintainers, upstream organization, and recommended repository metadata. The README states that this is an unreviewed Community Project. The repository uses GPL-3.0-only and attributes the rule source and adaptation. It must contain no private third-party data, API key, credential, return promise, official-endorsement implication, or investment advice.

## 21. Definition of done

The project is complete only when:

1. the root Skill, runtime entries, inner Skill, configuration, schema, code, CLI, tests, and production-directory contracts are present;
2. all offline unit, property, causality, integration, and golden tests pass;
3. static checks, type checks, schema validation, and offline validation pass;
4. online validation is runnable with credentials and is explicitly reported as not run when credentials are absent;
5. output is explainable, deterministic, point-in-time safe, and community compliant;
6. implementation matches every formula, comparison operator, reason code, and state priority in this specification.
