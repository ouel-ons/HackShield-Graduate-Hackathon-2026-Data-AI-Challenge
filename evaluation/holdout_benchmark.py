
"""Evaluate additional synthetic claim scenarios."""

import json
from pathlib import Path
from time import perf_counter

from evaluation.metrics import evaluate
from src.ingestion import load_claims
from src.orchestrator import VeriClaimPipeline


def main() -> None:
    root = Path("data/holdout")
    output = Path("results/final")

    output.mkdir(parents=True, exist_ok=True)

    started = perf_counter()

    claims = load_claims(
        claims_path=root / "claims.json",
        policies_path=root / "policies.json",
    )

    pipeline = VeriClaimPipeline()

    # Generate predictions before loading reference labels.
    results = pipeline.process_batch(claims)

    predictions = [
        result.to_dict()
        for result in results
    ]

    (output / "holdout-predictions.json").write_text(
        json.dumps(
            predictions,
            indent=2,
            allow_nan=False,
        ),
        encoding="utf-8",
    )

    raw_expected = json.loads(
        (root / "expected-results.json").read_text(
            encoding="utf-8"
        )
    )

    expected = {
        item["claim_id"]: item
        for item in raw_expected
    }

    if len(expected) != len(raw_expected):
        raise ValueError("Duplicate reference claim IDs")

    report = evaluate(results, expected)

    report["benchmark"] = {
        "name": "additional-synthetic-claims",
        "claims": len(claims),
        "external_model_calls": 0,
        "external_api_cost": 0,
        "elapsed_seconds": perf_counter() - started,
        "limitations": [
            "Synthetic claims authored for this prototype",
            "Reuses synthetic image fixtures",
            "Not a real-world insurance dataset",
            "Not independently annotated",
            "Not a blinded external evaluation",
        ],
    }

    (output / "holdout-evaluation.json").write_text(
        json.dumps(
            report,
            indent=2,
            allow_nan=False,
        ),
        encoding="utf-8",
    )

    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
