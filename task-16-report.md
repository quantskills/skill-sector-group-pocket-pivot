# Task 16 report

## Implementation summary

Added the repository-level Skill declarations and the executable inner Skill
contract for `skill-sector-group-pocket-pivot`. Added bilingual READMEs,
Codex/Claude Code/Hermes/OpenClaw runtime entries, the QuantSkills manifest,
the approved GPL-3.0 license text, and focused references for data boundaries,
rules, and manual/community validation. The documentation explicitly describes
the repository as community research tooling and does not claim registry
acceptance, manual review, vendor endorsement, investment advice, or returns.

## Files changed

- `SKILL.md`
- `README.md`
- `README.en.md`
- `AGENTS.md`
- `CLAUDE.md`
- `HERMES.md`
- `OPENCLAW.md`
- `skill.json`
- `LICENSE`
- `sector-group-pocket-pivot/SKILL.md`
- `sector-group-pocket-pivot/references/data_guide.md`
- `sector-group-pocket-pivot/references/rule_contract.md`
- `sector-group-pocket-pivot/references/manual_validation.md`
- `sector-group-pocket-pivot/tests/unit/test_repository_contract.py`

## TDD evidence

### RED

Ran:

```text
UV_CACHE_DIR=/tmp/pandaaiquant-uv-cache uv run pytest sector-group-pocket-pivot/tests/unit/test_repository_contract.py -v
```

Result: 2 tests failed because the required declarations were absent; the
metadata test also raised `FileNotFoundError` for the missing root `SKILL.md`.

### GREEN

After adding the declarations and references, the same focused test passed:

```text
2 passed in 0.63s
```

## Verification

```text
UV_CACHE_DIR=/tmp/pandaaiquant-uv-cache uv run python sector-group-pocket-pivot/scripts/validate.py --offline
config: PASS
fixture_pipeline: PASS
schema: PASS
causality: PASS
golden_hashes: PASS
```

The full repository test run collected 171 tests and finished with `170
passed, 1 skipped`. The skipped test is the explicit PandaData online test,
which requires `RUN_PANDA_ONLINE=1` and credentials. Ruff passed for the source
and test trees, the root metadata assertion passed, the license exactly matches
the approved neighboring GPL template, and `git diff --check` reported no
whitespace errors.

Offline validation emitted sandbox Arrow CPU-info warnings before its six PASS
lines; these did not affect the validation exit status or checks.

## Self-review

- Confirmed all ten required declaration/runtime files exist.
- Confirmed the root frontmatter uses a trigger-only `Use when` description,
  GPL metadata, runtime entries, and repository metadata.
- Confirmed `skill.json` declares type, canonical repository, runtimes,
  language, license, and disclaimer.
- Confirmed the inner contract requires configuration loading, offline
  validation, explicit online mode, manifest validation, date preservation,
  and three evidence classes.
- Confirmed bilingual README content is substantively aligned and states the
  same community/research boundaries.
- Confirmed detailed rules and data guidance remain in `references/` rather
  than being presented as external validation.

## Commit

The implementation commit is recorded in git history with subject
`docs: add community Skill contracts`.

## Round 1 correction

The initial Task 16 report overstated the metadata coverage: the root Skill and
manifest did not yet identify the maintainer, upstream organization, or rule
source/adaptation. This round adds those declarations while keeping the
repository identity honest:

- upstream/recommended organization: QuantSkills;
- recommended repository: `skill-sector-group-pocket-pivot`;
- current local repository: `skill-sector_group_pocket_pivot`;
- maintainer: community-maintained by this repository;
- methodology attribution: Pocket Pivot methodology background associated
  with Gil Morales and Chris Kacher, independently adapted for this A-share
  workflow.

The attribution is explicitly limited to methodology background and adaptation;
it does not claim review, sponsorship, endorsement, certification, or an
official relationship with the cited authors or QuantSkills.
