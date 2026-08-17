# Task 17 report

## Round 1 artifact corrections

The external benchmark artifacts were corrected without changing the Skill or
evaluation definitions:

- Removed the single `Reading prompt from stdin...` preamble from each baseline
  `outputs/transcript.jsonl`; every remaining line parses as JSON.
- Recomputed all token totals from the same definition for both configurations:
  `input_tokens + output_tokens + reasoning_output_tokens` from the final
  transcript `turn.completed`; cached input tokens are excluded. Baseline totals
  are now 212,690, 413,167, and 445,292; mean 357,049.7 ± 126,046.8. The
  comparable mean delta is +35,247.3 tokens.
- Replaced benchmark provenance placeholders with the available Luna model and
  repository Skill path. The analyzer model remains explicitly `unknown` because
  no analyzer-model record is available.
- Regenerated `review.html` from the corrected benchmark and transcript files.

The with-Skill mean remains 392,297 ± 15,053.7 tokens. Time is still reported
descriptively only because the two sides use different observed-duration sources;
no time delta is used as a causal comparison.

## Result

Completed the Task 17 GREEN evaluation pass on `main` with the existing Skill
unchanged. Three fresh Luna-medium with-Skill runs were dispatched read-only;
the pre-existing iteration-1 baseline runs were graded alongside them.

## Evaluation evidence

- Eval 1 with Skill: `5/5` — PASS. It preserved the 2026-08-12 point-in-time
  membership boundary, separated adjusted prices from raw volume/amount, named
  all three evidence classes, reported warnings, and used research-only
  language.
- Eval 2 with Skill: `4/5` — one honest presentation gap. It correctly refused
  the impossible replay because the five canonical historical tables are
  missing; stated the state priority; and reported `rate_multiple: null` with
  `rate_multiple_infinite: true` and no Infinity/NaN. The final answer did not
  explicitly repeat adjusted-price/raw-volume/raw-amount separation.
- Eval 3 with Skill: `5/5` — PASS. It reported offline checks, failed
  publication-manifest validation, and unrun/unverified online, manual, and
  community checks without overstating status.

Programmatic checks confirmed that all three with-Skill transcripts are valid
JSONL, their completion usage totals match the saved timing token counts, the
final outputs contain the requested analysis dates, and the zero-rate output is
JSON-safe. Qualitative grading was limited to explanation completeness.

## Benchmark

The generated benchmark reports:

- With Skill: `93.3% ± 11.6%` expectation pass rate.
- Without Skill: `66.7% ± 30.6%` expectation pass rate.
- Delta: `+26.7` percentage points.
- Mean time: `99.3s` with Skill vs `74.0s` baseline.
- Mean tokens: `392,297` with Skill vs `356,187` baseline.

The with-Skill timing is recorded as the observed outer polling window because
the nested runner provided completion usage but no per-turn duration. This
limitation is preserved in each with-Skill `timing.json` rather than presented
as exact executor timing.

## Review viewer

Generated the standalone viewer with Outputs and Benchmark views at:

`../skill-sector-group-pocket-pivot-workspace/iteration-1/review.html`

The workspace also contains the saved outputs, JSONL transcripts, per-run
grades, timing records, `benchmark.json`, and `benchmark.md`.

## Revision decision

No Skill revision or iteration-2 rerun was made. The only with-Skill miss is a
single final-answer omission in Eval 2, while the underlying contract and
transcript contain the separation rule. There is not enough evidence yet for a
generalized Skill change; revising the Skill would risk overfitting this prompt.

No in-repo Skill files or evaluation definitions were changed for Task 17.
