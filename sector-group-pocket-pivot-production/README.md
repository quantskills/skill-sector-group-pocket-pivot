# Published Scan Artifacts

这个目录用于存放经过验证的行业组 Pocket Pivot 扫描产物。目录结构本身纳入仓库，具体扫描结果默认保留在本地生成，不随源码提交。

## 完整产物结构

一次可发布的分析日期目录应至少包含：

```text
YYYY-MM-DD/
├── MANIFEST.json
├── quality.json
├── report.md
├── sector_daily.parquet
├── sector_summary.json
└── stock_signals.parquet
```

`MANIFEST.json` 必须记录分析日期、规则版本、数据版本、配置摘要、验证状态，以及每个产物的字节数和 SHA-256。只有 manifest 中记录的文件全部存在且哈希一致时，才可以读取该目录作为发布结果。

## 生成与验证

从仓库根目录运行：

```bash
uv run python sector-group-pocket-pivot/scripts/validate.py --offline
uv run python sector-group-pocket-pivot/scripts/scan.py --date YYYYMMDD --offline-fixture PATH
```

生成结果必须使用当前 `sector-group-pocket-pivot/config/defaults.yml`，并在发布前通过 manifest 校验。历史快照可能使用旧规则或旧数据版本，不能与当前配置混用。

## 数据边界

离线 fixture 只能证明代码和固定样例的行为；在线 PandaData 数据的完整性、时效性、人工审核、成交可行性和预测能力需要单独验证。该目录的内容是研究产物，不表示生产可用、收益保证或投资建议。

Generated files are intentionally ignored by Git. Commit a complete dated artifact only when its manifest, hashes, active rule version, data provenance, and publication status have been reviewed together.
