# Manual and community validation

The repository's offline tests cover deterministic contracts, causality,
schema safety, publication integrity, and selected golden outputs. They do not
constitute manual review, independent research replication, PandaData service
availability, or community acceptance.

Before treating a scan as a research artifact, record the analysis date, rule
and data versions, fixture or gateway provenance, validation mode, publication
manifest result, coverage, warnings, and the three evidence classes: count/rate,
quality, and statistics. If an online, manual, or community check was not run,
report it as unverified. Do not infer endorsement or investment usefulness from
the existence of a repository, a passing offline test, or a high score.

## Task 18 sampling and agreement

Run `uv run python sector-group-pocket-pivot/scripts/sample_validation.py
--output-dir PATH` to create a deterministic review bundle from the declared
`tests/fixtures/manual_validation/sample_fixture.json`. The default sample
contains 20 trading days with 20 stocks per day (400 stock-day rows) and 60
industry-date combinations, exceeding the minimum 30-combination requirement.
The seed is recorded in the fixture and is part of the sample provenance.

Fill `stock_review_template.csv` and, when reviewing group states, the industry
template. Agreement is the number of exact nonblank reference/manual label
matches divided by the number of rows with both labels present. A rate of at
least 0.95 is `PASS`; a lower rate is `FAIL`; zero comparable rows is always
`UNVERIFIED`. Blank templates therefore cannot produce a claimed 95% result.

The generated `status.json` and `ANALYSIS_REPORT.md` keep offline fixture
generation, human review, and online PandaData validation separate. In
particular, no credentials are needed for sampling and online status remains
`UNVERIFIED_NOT_RUN` unless an explicitly authorized online check is actually
performed.
