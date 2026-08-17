# 板块群体性口袋支点共振扫描 Skill 设计规格

日期：2026-08-17  
状态：已完成逐节设计确认，等待最终规格审阅  
规范名称：`skill-sector-group-pocket-pivot`  
工作目录：`claude_code_skills/skill-sector_group_pocket_pivot`

## 1. 目标与边界

本项目交付一个可运行、可测试、可回放的 QuantSkills Community Project。它在 A 股申万二级行业中识别个股口袋支点，并通过数量、比例、行业外全 A 基准、统计显著性、信号质量及三日扩散判断行业级共振。

V1 仅支持收盘后日频研究，不包括盘中扫描、集合竞价、概念板块、主力身份识别、目标价、止损价、收益预测、下单或仓位管理。所有产物必须声明研究与教育用途、不构成投资建议、不承诺收益，也不得暗示 QuantSkills、PandaData、交易所或指数机构的官方认证或背书。

## 2. 交付形态

采用模块化 Python 包、独立 PandaData 网关、确定性领域算法、离线样例与可选在线集成测试。根目录参考 `skill-munger-mental-model` 的多运行时 Skill 仓库格式，同时采用相近市场扫描项目的配置、Schema、验证和生产产物契约。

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

规范与上游仓库元数据使用全小写连字符名称 `skill-sector-group-pocket-pivot`。本地工作目录保留用户已经建立的下划线目录，不把本地目录名误写为推荐仓库名。

## 3. 模块职责

- `data_gateway` 只负责 PandaData 调用和原始响应，不包含领域判断。
- `normalization` 把接口响应转换为带严格 Schema 的规范表，并拒绝重复键、乱序、非法日期与不兼容字段。
- `eligibility` 重建每个交易日的历史有效股票池和行业成员。
- `indicators` 只计算前复权价格指标与原始成交量/成交额指标。
- `bases` 搜索并解释最长有效基底。
- `pivots` 执行严格信号硬门槛、分类和失败原因判定。
- `scoring` 实现个股五项质量分和行业强度分的版本化映射。
- `statistics` 实现行业外基准、单侧 Fisher 检验及诊断 Z-score。
- `sectors` 聚合单日状态和三日扩散状态。
- `event_study` 只使用信号后的数据评估历史特征，不参与信号生成。
- `reporting` 构造结构化输出和有证据约束的自然语言说明。
- `publication` 在验证后执行原子发布并生成文件哈希。
- `cli` 编排上述模块，不复制领域逻辑。

核心算法只接收标准化表格和不可变配置，不直接访问网络，因此离线测试不需要凭证。

## 4. PandaData 接口契约

使用最新接口文档中的：

| 接口 | 用途 | 关键字段 |
|---|---|---|
| `get_trade_cal` | 交易日与回看窗口 | `nature_date`, `is_trade` |
| `get_trade_list` | 指定日期历史可交易股票池 | `date`, `symbol` |
| `get_stock_daily` | 原始量价、成交额、停牌与涨跌停 | `date`, `symbol`, OHLC, `volume`, `amount`, `pre_close`, `trade_status`, `limit_up`, `limit_down` |
| `get_stock_daily_pre` | 前复权 OHLC | `date`, `symbol`, OHLC |
| `get_stock_detail` | 上市、退市、当前基础状态 | `listed_date`, `de_listed_date`, `special_type`, `status` |
| `get_stock_status_change` | 历史风险警示状态变化 | `change_date`, `type`, `description`, `name` |
| `get_industry_constituents` | 历史申万 L2 成分 | `stock_symbol`, `l2_code`, `l2_name`, `in_date`, `out_date` |
| `get_industry_detail` | 行业名称与层级 | `industry_code`, `industry_name`, `level` |
| `get_share_float` | 可选流通性辅助信息 | `date`, `free_circulation` |

鉴权仅从 `PANDA_DATA_USERNAME` 与 `PANDA_DATA_PASSWORD` 环境变量读取。凭证不得进入参数文件、日志、测试夹具、缓存、报告或提交历史。

## 5. 时间点一致的数据流

`analysis_date` 是唯一时间锚点：

1. 确认它是交易日，并取得至少 140 个交易日的指标预热窗口。
2. 使用当日 `get_trade_list` 建立历史股票池。
3. 使用基础资料和状态变更重建当日上市、退市和 ST 状态。
4. 行业成员必须满足 `in_date <= analysis_date` 且 `out_date` 为空或 `out_date > analysis_date`。
5. 分别读取原始日线和前复权日线，按 `(symbol, date)` 一对一合并。
6. 执行数据质量、可交易性、上市 60 个交易日及 60 日历史覆盖过滤。
7. 依次生成基底、个股信号、质量分、行业聚合、行业外基准、状态、强度分和报告。

不得使用当前行业成员回填历史，不得使用未来状态变化或未来交易列表。原始成交量和成交额不得被复权。

接口示例中的 `get_stock_daily_pre.pre_close` 可能仍采用未复权口径，因此收益和下跌日均由相邻前复权收盘价计算。原始 `pre_close` 只用于原始行情与涨跌停一致性检查。

## 6. 有效股票与数据质量

默认排除 ST/风险警示、停牌、退市、非当日历史股票池、上市不足 60 个交易日、历史不足 60 个交易日、零量或零成交额、一字涨跌停以及未经处理的公司行为异常。

行业有效成员不少于 8，数据覆盖率不低于 0.90。否则输出 `InsufficientData`，不生成群体方向性结论。

公司行为检查以同一交易日的隐含复权因子为准。分别计算
`raw_open/adjusted_open`、`raw_high/adjusted_high`、
`raw_low/adjusted_low`、`raw_close/adjusted_close`；四个因子相对收盘因子的
最大相对偏差必须不超过 `1e-6`，且所有输入价格必须为正。复权因子允许在相邻
交易日改变，因此合法除权不会仅因因子跳变被排除。因子同日不一致、任一口径
缺失或原始涨跌停字段与原始价格明显矛盾时输出
`CORPORATE_ACTION_MISMATCH`。价格比较统一使用绝对容差 `1e-10` 和相对容差
`1e-9`；复权因子容差单独使用 `1e-6`。这些默认值进入版本化配置。

## 7. 基础指标定义

```text
AdjustedReturn[i] = AdjustedClose[i] / AdjustedClose[i-1] - 1
TR[i] = max(
  AdjustedHigh[i] - AdjustedLow[i],
  abs(AdjustedHigh[i] - AdjustedClose[i-1]),
  abs(AdjustedLow[i] - AdjustedClose[i-1])
)
ATR20[i] = 最近 20 个有效 TR 的简单均值
```

检测日价格强度使用 `ATR20[t-1] / AdjustedClose[t-1]`，防止当日自身振幅改变门槛。MA10、MA20 为包含检测日收盘的简单移动平均。成交量均线使用检测日前 20 日原始成交量均值，不包含检测日。

## 8. 候选基底代码契约

候选窗口按 `40, 30, 20, 15` 的顺序检查，首个通过者就是最长有效基底。每个窗口截至 `t-1`。

窗口要求：

- OHLC 有效覆盖率不低于 0.90；
- 相邻收益与 TR 有效比例不低于 0.90；
- 不前向填充价格、成交量或停牌数据；
- 所有有效下跌日的原始成交量完整。

奇数长度窗口前后各取 `floor(n/2)` 个有效观测，中间一条不参与前后半段比较，但参与高低点和趋势检查。

```text
BaseRange = BaseHigh / BaseLow - 1
BaseRange <= max(0.20, 4 * ATR20Percent[t-1])
```

四项收缩条件至少满足两项：

1. 后半段平均 ATR / 前半段平均 ATR `<= 1.10`；
2. 后半段收益标准差 / 前半段收益标准差 `<= 1.10`；
3. 后半段平均日内振幅 / 前半段平均日内振幅 `<= 1.10`；
4. 最近 5 个有效日振幅 `< BaseRange`。

日内振幅定义为 `(AdjustedHigh-AdjustedLow)/PreviousAdjustedClose`。比值分母为零时，分子也为零则记为 1，否则记为正无穷并判失败。

趋势条件：

- 对基底内 MA20 做普通最小二乘回归，`normalized_slope = slope_per_bar / mean(MA20)`，要求 `>= -0.002`；
- `AdjustedClose[t-1]/AdjustedClose[t-6]-1 <= 0.15`；
- 基底内每个可计算位置都满足 `AdjustedClose[i]/AdjustedClose[i-3]-1 <= 0.20`。

## 9. 严格个股口袋支点

价格硬门槛：

```text
AdjustedClose[t] > AdjustedClose[t-1]
AdjustedClose[t] > AdjustedOpen[t]
AdjustedReturn[t] >= max(0.02, 0.8 * ATR20Percent[t-1])
```

基底下跌日定义为 `AdjustedClose[i] < AdjustedClose[i-1]`，必须至少存在一个，且：

```text
RawVolume[t] >= max(RawVolume[全部有效基底下跌日])
RawVolume[t] / mean(RawVolume[t-20:t-1]) >= 1.20
```

K 线和流动性：

```text
CloseLocationValue = (AdjustedClose[t] - AdjustedLow[t]) /
                     (AdjustedHigh[t] - AdjustedLow[t])
CloseLocationValue >= 0.60
RawAmount[t] >= 30_000_000
mean(RawAmount[t-20:t-1]) >= 30_000_000
```

原始 `high == low` 时按一字行情排除。

位置约束：

```text
AdjustedClose[t] / MA10[t] - 1 <= 0.10
AdjustedClose[t] / MA20[t] - 1 <= 0.15
AdjustedClose[t-1] <= BaseHigh * 1.05
```

信号类型按优先级判定：

- `BREAKOUT`：前一日未突破基底高点，当日首次突破；
- `MA_RECLAIM`：未满足 BREAKOUT，且当日从下方向上穿越 MA10 或 MA20；
- `IN_BASE`：未满足以上两项且当日收盘不高于基底高点；
- `TREND_CONTINUATION`：其他严格信号，单列且不计入 V1 行业严格统计。

## 10. 个股失败原因

`primary_failure_reason` 按以下顺序选择首项，同时保留 `all_failure_reasons`：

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

同一输入、配置和规则版本必须产生相同主原因和完整原因集合。

## 11. 个股质量分

所有分段映射采用节点间线性插值，超出端点截断。内部保留 6 位小数，展示保留 2 位。

### 11.1 VolumeStrength

- `volume/max_down_volume`：`1.0→50, 1.2→70, 1.5→90, 2.0→100`；
- `volume/prior_ma20_volume`：`1.2→50, 1.5→75, 2.0→100`；
- 权重 `60%/40%`。

### 11.2 CloseQuality

- CLV：`0.60→50, 0.75→75, 0.90→100`；
- 实体涨幅 `(close-open)/open`：`0→20, 0.02→60, 0.05→100`；
- 上影线占比：`0→100, 0.15→80, 0.30→50, 0.50→0`；
- 权重 `50%/30%/20%`。

### 11.3 BaseContraction

ATR、收益波动率、日内振幅后半/前半比均使用：

`0.60→100, 0.80→85, 1.00→65, 1.10→50, 1.30→0`

最近 5 日振幅/BaseRange 使用：

`0.25→100, 0.50→80, 0.75→60, 1.00→50, 1.20→0`

四项等权。

### 11.4 PositionQuality

- MA10 正偏离：`0→100, 0.05→80, 0.10→50`；
- MA20 正偏离：`0→100, 0.075→80, 0.15→50`；
- 负偏离按零偏离评分，不获得额外奖励；
- 基底位置 `(close-base_low)/(base_high-base_low)`：`0→0, 0.5→50, 0.8→85, 1.0→100, 1.05→80, 1.20→0`；
- 权重 `35%/35%/30%`。

### 11.5 LiquidityQuality

- 当日成交额在该股票此前最多 250 日成交额中的百分位；
- 检测日前 20 日平均成交额在此前最多 250 个历史 MA20 成交额中的百分位；
- 百分位为 `历史值中 <= 当前值的数量 / 样本数`；
- 两项等权，每项至少 20 个历史观测，否则数据不足。

```text
PocketPivotQuality =
  0.30 * VolumeStrength +
  0.25 * CloseQuality +
  0.20 * BaseContraction +
  0.15 * PositionQuality +
  0.10 * LiquidityQuality
```

等级：`A >= 80`，`B >= 65`，`C >= 50`，`WEAK < 50`。只有非 `TREND_CONTINUATION` 且质量不低于 50 的严格信号进入行业统计。

## 12. 行业外市场基准与统计检验

```text
SectorRate = SectorSignals / SectorEligible
MarketRate = OutsideSectorSignals / OutsideSectorEligible
```

同日同一股票出现多个有效申万 L2 归属时视为数据质量错误，不重复计数。

单侧 Fisher 精确检验使用 `alternative="greater"`：

```text
[[SectorSignals, SectorEligible - SectorSignals],
 [OutsideSignals, OutsideEligible - OutsideSignals]]
```

```text
GroupZScore = (SectorRate - MarketRate) /
              sqrt(MarketRate * (1 - MarketRate) / SectorEligible)
```

当 `MarketRate=0` 时，`rate_multiple=null`、`rate_multiple_infinite=true`、`group_zscore=null`，但 Fisher 检验仍执行。JSON 不允许出现非标准 `Infinity` 或 `NaN`。

## 13. 行业状态

严格单日群体共振同时要求：

```text
SectorEligible >= 8
Coverage >= 0.90
SectorSignals >= 3
SectorRate >= 0.15
SectorRate >= 2 * MarketRate
FisherPValue < 0.05
MedianQuality >= 65
```

市场发生率为零时，相对倍数条件自动满足，其他门槛不放宽。

三日扩散以检测日仍属于行业的有效成员为固定成员集，向前取三个交易日。
行业外基准也固定为检测日有效全 A 中不属于该行业的股票。只统计股票在各信号日
本身也有效的信号。`new_1` 是第一日触发集合，`new_2` 是第二日剔除第一日后的
新增集合，`new_3` 是第三日剔除前两日后的新增集合；“不得连续两个步骤下降”
明确为不允许同时出现 `len(new_2) < len(new_1)` 和
`len(new_3) < len(new_2)`。

三日去重 Fisher 表使用当前固定行业集合及当前固定行业外集合中的去重触发数：

```text
[[ThreeDaySectorUnique, CurrentSectorEligible - ThreeDaySectorUnique],
 [ThreeDayOutsideUnique, CurrentOutsideEligible - ThreeDayOutsideUnique]]
```

具体门槛为：

- 去重触发成员不少于 4；
- 去重覆盖率不低于 0.20；
- 每日新增成员数不得连续两个步骤下降；
- 三日去重行业发生率至少是行业外全 A 的 2 倍；
- 三日去重列联表单侧 Fisher `p < 0.05`；
- 至少两只股票质量不低于 65。

三日行业外发生率为零时，倍数条件按单日规则自动满足，但数量、覆盖率、质量与
Fisher 显著性门槛均不放宽。

状态优先级：

```text
INSUFFICIENT_DATA
DAILY_GROUP_RESONANCE
THREE_DAY_DIFFUSION
NO_SIGNAL
LEADER_ISOLATED
ISOLATED_PIVOT
GROUP_EMERGENCE
```

`LEADER_ISOLATED` 要求仅 1–2 个信号、质量中位数不低于 80，且全部信号股前 20 日平均成交额位于行业前 20%。该代理字段明确命名为 `liquidity_leader_proxy`，不得写成已确认龙头或主力身份。

## 14. 行业强度分

```text
GroupPocketPivotScore =
  0.30 * SectorTriggerRateScore +
  0.25 * MarketExcessScore +
  0.20 * MedianQualityScore +
  0.15 * BreadthCoverageScore +
  0.10 * SectorPriceConfirmationScore
```

- `SectorTriggerRateScore` 为全部有效行业中的平均秩百分位；
- `MarketExcessScore` 为发生率倍数分 60% 加
  `clip(-log10(max(p, 1e-12))/3*100, 0, 100)` 的显著性分 40%；
- 倍数节点为 `1→0, 2→60, 4→85, 8→100`；市场发生率为零且行业有信号时倍数分为 100；
- `MedianQualityScore` 直接使用行业信号质量中位数；
- `BreadthCoverageScore` 为当日触发率相对 30% 的完成度 60%，三日新增覆盖率相对 30% 的完成度 40%；
- `SectorPriceConfirmationScore` 为行业当日前复权等权收益横截面百分位 40%、
  当日上涨有效成员比例乘以 100 后占 30%、行业当日原始总成交额相对此前 20 日
  行业原始总成交额均值的变化分占 30%；
- 成交额变化节点为 `-0.20→0, 0→50, 0.50→100`。

平均秩百分位采用 `method="average"`。只有一个可比较行业时返回 50。行业价格确认不改变硬状态，只贡献总分的 10%。`NO_SIGNAL`、`LEADER_ISOLATED`、`ISOLATED_PIVOT` 和 `INSUFFICIENT_DATA` 的行业强度分为 `null`；只有 `GROUP_EMERGENCE`、`DAILY_GROUP_RESONANCE` 和 `THREE_DAY_DIFFUSION` 计算强度分。

## 15. 事件研究

事件日固定当日有效行业成员，计算信号后 1、5、10、20 个交易日的固定样本行业等权收益、同期全 A 等权收益、超额收益、胜率、最大不利变动、有效样本数与覆盖率。缺少完整终点价格的成员不前向填充，并在每个期限独立报告覆盖率。

未来收益只进入研究产物，不允许进入信号、质量分、阈值、状态或当天解释。参数变化必须提高规则版本并记录原因，不得为了历史收益反复调参。

## 16. CLI

```bash
python scripts/scan.py --date 20260812
python scripts/scan.py --start-date 20260801 --end-date 20260812
python scripts/scan.py --date 20260812 --industry 801730
python scripts/event_study.py --start-date 20240101 --end-date 20251231
python scripts/validate.py --offline
python scripts/validate.py --online
```

`scan` 支持显式配置路径和输出根目录。无参数时不得隐式选择盘中未完成交易日。在线命令缺少凭证时以明确错误码退出；离线验证始终可运行。

## 17. 发布产物

扫描先写入同一文件系统中的临时目录，通过 Schema、覆盖率、哈希和完整性验证后原子替换 `latest/`：

- `sector_summary.json`：行业状态、排名、证据和警告；
- `stock_signals.parquet`：基底、信号、子分、原因码；
- `sector_daily.parquet`：行业统计、基准、显著性与三日字段；
- `report.md`：中文研究摘要；
- `quality.json`：覆盖率、异常计数、接口和验证结果；
- `MANIFEST.json`：规则版本、数据版本、分析日期、配置摘要、文件哈希和发布状态。

事件研究单独写入版本化历史目录。失败运行不得修改已有 `latest/`。

每个群体结论至少包含：数量或比例证据、质量证据和统计证据。三日状态额外包含扩散证据。自然语言只能复述结构化字段，不得生成结构化数据未支持的结论。

## 18. 错误处理

- 股票级失败保留原因码并继续处理其他股票；
- 行业成员不足或覆盖不足输出 `InsufficientData`；
- 认证失败、接口不可用、Schema 漂移、重复主键、日期非法或发布验证失败使进程非零退出；
- 网络重试只用于明确可重试错误，使用有限次数和退避；
- 不捕获并吞掉异常，不发布部分成功结果；
- 所有错误包含分析日期、接口名或处理阶段，但不得包含凭证。

## 19. 测试与验收

采用测试驱动实现：每项领域行为先写失败测试并验证失败原因，再写最小实现。

### 19.1 单元测试

- TR、ATR20、MA、收益和窗口边界；
- 奇数窗口切分与最长基底选择；
- 四项收缩及分母为零；
- 3 日和 5 日趋势约束；
- 最大下跌日成交量不包含检测日；
- 全部个股硬门槛、失败原因优先级和信号类型；
- 每个分段评分节点、插值、截断和总分；
- Fisher 表、市场零发生率和 Z-score；
- 单日/三日状态及状态优先级；
- 行业强度分与排名并列。

### 19.2 属性与因果性测试

- 所有分数始终位于 `[0,100]`；
- 输入行顺序不改变结果；
- 重复主键被拒绝；
- 相同输入、配置与版本产生逐字节一致的结构化输出；
- 修改分析日之后的数据不改变历史信号；
- 修改当前行业成员不回填历史行业成员；
- 未来收益不影响事件日前信号。

### 19.3 集成与 Golden 测试

- PandaData 各接口响应标准化；
- 原始量/额与前复权 OHLC 一对一对齐；
- 历史 ST、上市、退市和 L2 成分重建；
- 固定夹具生成固定 JSON、Markdown 和 SHA-256；
- 发布失败不污染 `latest/`；
- 在线测试仅在显式启用且凭证存在时运行。

### 19.4 人工核验

提供抽样工具、CSV 模板和一致率计算：不少于 20 个交易日、每日 20 只股票；不少于 30 个行业-交易日组合。没有真实数据与人工审阅记录时不得宣称达到 95% 一致率。

## 20. 社区合规

根 `SKILL.md` 声明维护者、上游组织和推荐仓库元数据。README 明确该项目是未经官方审核的 Community Project。采用 GPL-3.0-only，注明规则来源与改编内容。不得包含第三方私有数据、API key、私人凭证、收益承诺、官方认证暗示或投资建议。

## 21. 完成标准

项目完成必须满足：

1. 根 Skill、多运行时入口、内层 Skill、配置、Schema、代码、CLI、测试和生产目录契约齐全；
2. 全部离线单元、属性、因果性、集成和 Golden 测试通过；
3. 静态检查、类型检查、Schema 验证和离线验证通过；
4. 有凭证时在线验证可执行；无凭证时明确报告未运行，不伪造成功；
5. 输出可解释、确定、无未来泄露并符合社区边界；
6. 实现与本设计中的公式、比较符号、原因码和状态优先级一致。
