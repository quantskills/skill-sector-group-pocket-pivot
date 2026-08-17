# Rule contract

The approved rule set is `rule_version: v1.0.0` in `config/defaults.yml`.
It defines candidate-base windows, strict stock pivot gates, quality scores,
sector aggregation thresholds, state-priority ordering, and interpolation
nodes. Consumers must load the YAML rather than duplicate thresholds in prompts
or scripts.

Outputs distinguish stock rejection reasons, daily group resonance,
three-day diffusion, isolated leaders, and insufficient evidence. Zero market
rates are represented safely with an explicit infinite-multiple flag; they are
not silently converted into an ordinary finite ratio. The output schema and
disclaimer are in `references/output.schema.json`.
