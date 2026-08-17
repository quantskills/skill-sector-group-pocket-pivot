# skill-sector-group-pocket-pivot

Sector-group Pocket Pivot resonance scanning skill for research and validation of stock-level Pocket Pivots, Shenwan Level-2 sector states, and fixed-cohort event studies.

The repository provides reproducible offline scans, offline replays, offline validation, and an explicitly opt-in online validation path. Formal inputs are limited to the PandaData gateway or complete, declared offline fixtures; local fixtures do not establish live-data freshness, community review, or tradability.

## Community status

This is community research tooling. It is not an official endorsement by QuantSkills, PandaData, Codex, Claude Code, Hermes, OpenClaw, or any data provider. The repository does not claim external registry acceptance or manual review.

## Quick start

```bash
uv run python sector-group-pocket-pivot/scripts/validate.py --offline
uv run python sector-group-pocket-pivot/scripts/scan.py --date YYYYMMDD --offline-fixture PATH
uv run python sector-group-pocket-pivot/scripts/event_study.py --offline --offline-fixture PATH
```

Online mode requires an explicit `--online` flag and user-supplied PandaData credentials. Never log or commit credentials. Any online capability not exercised by validation must remain unverified and must not be described as passing.

## Outputs and evidence

Scan outputs carry the rule version, data version, analysis date, coverage, sector states, quality metrics, statistical metrics, warnings, and disclaimer. When citing a result, report count/rate, quality, and statistical evidence separately, and validate the publication manifest and hashes first.

## Disclaimer

This project is for research and education only. It is not investment advice, does not promise returns, and does not guarantee data completeness, signal validity, execution quality, or future performance.

See `SKILL.md`, the inner runtime contract, and `references/` for the detailed boundaries.
