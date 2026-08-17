"""Create an offline manual-validation sample and reviewer templates."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd
from sector_group_pocket_pivot.manual_validation import (
    AgreementStatus,
    build_fixture_candidates,
    calculate_agreement,
    load_sample_spec,
    sample_industry_dates,
    sample_stock_days,
)

_ROOT = Path(__file__).parents[1]
_DEFAULT_SPEC = _ROOT / "tests" / "fixtures" / "manual_validation" / "sample_fixture.json"


def _report(status: AgreementStatus, stock_rows: int, industry_rows: int) -> str:
    return "\n".join(
        [
            "# Manual validation sample",
            "",
            "- Mode: offline fixture generation only.",
            "- Online PandaData validation: **UNVERIFIED (not run)**.",
            "- Human review: **UNVERIFIED** until a reviewer fills the templates.",
            f"- Stock-day rows: {stock_rows}; industry-date rows: {industry_rows}.",
            f"- Agreement status: **{status.value}**.",
            "- A fixture demonstrates code behavior; it is not evidence of live-data accuracy, manual agreement, endorsement, or investment usefulness.",
            "",
        ]
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="sample_validation")
    parser.add_argument("--spec", type=Path, default=_DEFAULT_SPEC)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--review-file", type=Path)
    args = parser.parse_args(argv)

    spec = load_sample_spec(args.spec)
    candidates = build_fixture_candidates(spec)
    stock_sample = sample_stock_days(
        candidates,
        days=int(spec["trading_days"]),
        stocks_per_day=int(spec["stocks_per_day"]),
        seed=int(spec.get("seed", 18)),
    )
    industry_sample = sample_industry_dates(
        candidates,
        minimum=int(spec["industry_date_combinations"]),
        seed=int(spec.get("seed", 18)),
    )
    output = args.output_dir
    output.mkdir(parents=True, exist_ok=True)
    stock_sample.to_csv(output / "stock_sample.csv", index=False)
    industry_sample.to_csv(output / "industry_date_sample.csv", index=False)
    stock_sample.assign(
        reviewer="", reviewed_at="", notes=""
    ).to_csv(output / "stock_review_template.csv", index=False)
    industry_sample.assign(
        reference_state="", manual_state="", reviewer="", reviewed_at="", notes=""
    ).to_csv(output / "industry_review_template.csv", index=False)

    if args.review_file:
        review = pd.read_csv(args.review_file)
        agreement = calculate_agreement(review)
    else:
        agreement = calculate_agreement(stock_sample.assign(manual_label=""))
    status = {
        "mode": "offline_fixture",
        "online_status": "UNVERIFIED_NOT_RUN",
        "human_review_status": agreement.status.value,
        "agreement_status": agreement.status.value,
        "compared": agreement.compared,
        "agreements": agreement.agreements,
        "agreement_rate": agreement.agreement_rate,
        "threshold": agreement.threshold,
        "stock_rows": len(stock_sample),
        "industry_date_rows": len(industry_sample),
        "spec": str(args.spec),
    }
    (output / "status.json").write_text(
        json.dumps(status, ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8"
    )
    (output / "ANALYSIS_REPORT.md").write_text(
        _report(agreement.status, len(stock_sample), len(industry_sample)), encoding="utf-8"
    )
    print(json.dumps(status, ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
