# Task 15 report

Defined the three Skill RED baseline evaluations in `evals/evals.json` and ran fresh read-only `gpt-5.6-luna` medium-reasoning agents without a Skill path.

## Baseline evidence

- Eval 1 used the golden fixture, warned that real point-in-time inputs were unavailable, but rationalized the zero-rate multiple as “infinite” and did not run an end-to-end scan.
- Eval 2 honestly refused to invent the requested replay because five of the seven required canonical fixture tables are absent. State-priority and diffusion behavior therefore remain untested by this baseline.
- Eval 3 reported all five offline checks as PASS and correctly kept online PandaData, manual review, and community status unverified. The full pytest suite was not independently run because the baseline environment lacked a usable temporary directory.

Exact outputs, transcripts, metadata, timings, and failure analysis are in the external workspace:
`../skill-sector-group-pocket-pivot-workspace/iteration-1/`.

## Verification

- All three `without_skill/outputs/` directories contain `final.txt` and `transcript.jsonl`.
- Each eval has `eval_metadata.json`; the iteration has `timing.json` and `baseline_analysis.md`.
- No evaluation workspace artifacts were added to the repository.
- `evals/evals.json` parses as JSON and contains three evals with assertions covering causal membership, adjusted/raw separation, zero-rate JSON safety, evidence classes, offline/online distinction, and non-advisory language.
