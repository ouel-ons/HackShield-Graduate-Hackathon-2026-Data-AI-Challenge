"""Robustness evaluation using controlled claim perturbations."""

from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory

from src.config import CLAIMS_PATH, DATA_DIR, SAMPLE_DIR
from src.ingestion import (
    IngestionError,
    ingest_claim,
    load_json,
    load_policies,
)
from src.orchestrator import VeriClaimPipeline


def run_perturbations(
    pipeline: VeriClaimPipeline,
) -> list[dict]:
    """Evaluate behavior under degraded claim conditions."""

    original = load_json(CLAIMS_PATH)[0]
    policies = load_policies()

    results = []

    def run_case(
        name: str,
        raw: dict,
        expected_routes: set[str],
        base_dir: Path = CLAIMS_PATH.parent,
        allowed_root: Path = DATA_DIR,
    ) -> None:
        """Process one controlled perturbation."""

        ingestion = ingest_claim(
            raw,
            policies,
            base_dir,
            allowed_root,
        )

        result = pipeline.process(ingestion)

        decision = result.decision

        route = decision.route if decision is not None else "failed"

        results.append(
            {
                "scenario": name,
                "expected_routes": sorted(expected_routes),
                "actual_route": route,
                "passed": route in expected_routes,
                "coverage": (decision.coverage_decision if decision else None),
                "fraud_score": (decision.fraud_score if decision else None),
                "issues": [issue.message for issue in result.issues],
                "consistency_issues": (
                    result.evidence_store.consistency.issues
                    if result.evidence_store
                    else []
                ),
                "latency_ms": result.total_time_ms,
            }
        )

    # 1. Unmodified control.
    run_case(
        "baseline_control",
        deepcopy(original),
        {"automatic"},
    )

    # 2. Missing repair document.
    raw = deepcopy(original)

    raw["attachments"] = [
        attachment
        for attachment in raw["attachments"]
        if not attachment.endswith(".txt")
    ]

    run_case(
        "missing_repair_document",
        raw,
        {"human_review"},
    )

    # 3. Missing image.
    raw = deepcopy(original)

    raw["attachments"] = [
        attachment
        for attachment in raw["attachments"]
        if not attachment.endswith(".svg")
    ]

    run_case(
        "missing_damage_image",
        raw,
        {"human_review"},
    )

    # 4. Missing all attachments.
    raw = deepcopy(original)
    raw["attachments"] = []

    run_case(
        "missing_all_attachments",
        raw,
        {"human_review"},
    )

    # 5. Unknown policy.
    raw = deepcopy(original)
    raw["policy_id"] = "UNKNOWN-POLICY"

    run_case(
        "unknown_policy",
        raw,
        {"human_review"},
    )

    # 6. Contradictory amount.
    raw = deepcopy(original)
    raw["estimated_amount_eur"] = 12000

    run_case(
        "contradictory_amount",
        raw,
        {"fraud_review"},
    )

    # 7. Contradictory incident date.
    raw = deepcopy(original)
    raw["incident"]["date"] = "2026-11-29"

    run_case(
        "contradictory_date",
        raw,
        {"fraud_review"},
    )

    # 8. Multiple contradictions.
    raw = deepcopy(original)
    raw["estimated_amount_eur"] = 12000
    raw["incident"]["date"] = "2026-11-29"

    run_case(
        "multiple_contradictions",
        raw,
        {"fraud_review"},
    )

    # 9. Nonexistent attachment.
    raw = deepcopy(original)

    raw["attachments"].append("../sample-claim/nonexistent.pdf")

    run_case(
        "nonexistent_attachment",
        raw,
        {"human_review"},
    )

    # 10. Attachment outside permitted data directory.
    raw = deepcopy(original)

    raw["attachments"].append("../../README.md")

    run_case(
        "attachment_outside_data_root",
        raw,
        {"human_review"},
    )

    with TemporaryDirectory() as directory:
        root = Path(directory)

        # 11. Corrupted document.
        corrupted = root / "corrupted.pdf"
        corrupted.write_text("Invalid PDF content")

        raw = deepcopy(original)
        raw["attachments"] = [str(corrupted)]

        run_case(
            "corrupted_document",
            raw,
            {"human_review"},
            root,
            root,
        )

        # 12. Corrupted image.
        corrupted_image = root / "corrupted.png"
        corrupted_image.write_text("Invalid image")

        raw = deepcopy(original)
        raw["attachments"] = [str(corrupted_image)]

        run_case(
            "corrupted_image",
            raw,
            {"human_review"},
            root,
            root,
        )

        # 13. Readable but unsupported document content.
        document = root / "unknown.txt"
        document.write_text("No repair information available")

        raw = deepcopy(original)
        raw["attachments"] = [str(document)]

        run_case(
            "unrecognized_document",
            raw,
            {"human_review"},
            root,
            root,
        )

        # 14. Invalid SVG.
        svg = root / "invalid.svg"
        svg.write_text("<invalid/>")

        raw = deepcopy(original)
        raw["attachments"] = [str(svg)]

        run_case(
            "invalid_svg",
            raw,
            {"human_review"},
            root,
            root,
        )

        # 15. Consistent change to the repair amount.
        estimate = root / "estimate.txt"

        original_text = (SAMPLE_DIR / "repair-estimate.txt").read_text(encoding="utf-8")

        estimate.write_text(
            original_text.replace("1850", "2500"),
            encoding="utf-8",
        )

        image = root / "damage.svg"

        image.write_bytes((SAMPLE_DIR / "damage-left-side.svg").read_bytes())

        raw = deepcopy(original)
        raw["estimated_amount_eur"] = 2500

        raw["attachments"] = [
            str(estimate),
            str(image),
        ]

        run_case(
            "consistent_amount_change",
            raw,
            {"automatic"},
            root,
            root,
        )

    # 16. Invalid negative claim amount.
    raw = deepcopy(original)
    raw["estimated_amount_eur"] = -100

    rejected = False

    try:
        ingest_claim(
            raw,
            policies,
            CLAIMS_PATH.parent,
            DATA_DIR,
        )

    except (IngestionError, ValueError):
        rejected = True

    results.append(
        {
            "scenario": "negative_claim_amount",
            "expected_routes": ["invalid_input"],
            "actual_route": ("invalid_input" if rejected else "accepted"),
            "passed": rejected,
        }
    )

    return results
