# skill-sector-group-pocket-pivot

行业组 Pocket Pivot 共振扫描 Skill，用于研究与验证股票级 Pocket Pivot、申万二级行业聚合状态，以及固定队列事件研究。

本仓库提供可复现的离线扫描、离线回放、离线验证和显式在线验证入口。正式输入边界是 PandaData 网关或声明完整的离线 fixture；本地 fixture 不能证明实时数据、社区审核或实盘可交易性。

## 社区状态

这是社区研究工具，不代表 QuantSkills、PandaData、Codex、Claude Code、Hermes、OpenClaw 或任何数据提供方的官方背书。当前仓库未声明已通过外部社区收录或人工审查。

## 快速开始

```bash
uv run python sector-group-pocket-pivot/scripts/validate.py --offline
uv run python sector-group-pocket-pivot/scripts/scan.py --date YYYYMMDD --offline-fixture PATH
uv run python sector-group-pocket-pivot/scripts/event_study.py --offline --offline-fixture PATH
```

在线模式必须显式使用 `--online` 并自行配置 PandaData 凭据；凭据不得写入日志或提交到仓库。离线验证未覆盖的在线能力必须保持“未验证”，不能表述为通过。

## 输出与证据

扫描输出包含规则版本、数据版本、分析日期、覆盖率、行业状态、质量指标、统计指标、警告和免责声明。引用结果时分别报告数量/比例、质量和统计证据，并先验证发布 manifest 与哈希。

## 免责声明

本项目仅供研究与教育，不构成投资建议，不承诺收益，也不保证数据完整、信号有效、执行质量或未来表现。

详见英文说明 `README.en.md`、根入口 `SKILL.md`、内层运行契约和 `references/`。
