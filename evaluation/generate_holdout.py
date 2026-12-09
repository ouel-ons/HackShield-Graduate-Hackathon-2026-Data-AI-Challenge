"""Generate a reproducible synthetic claim benchmark."""

import json
from pathlib import Path

from src.config import SAMPLE_DIR

ROOT = Path("data/holdout")
ATTACHMENTS = ROOT / "attachments"


def write_json(path: Path, data: object) -> None:
    path.write_text(
        json.dumps(data, indent=2),
        encoding="utf-8",
    )


def main() -> None:
    ATTACHMENTS.mkdir(parents=True, exist_ok=True)

    claims = []
    policies = []
    expected = []

    image = (SAMPLE_DIR / "damage-left-side.svg").read_bytes()

    (ATTACHMENTS / "damage.svg").write_bytes(image)

    def add_case(
        number: int,
        *,
        decision: str,
        route: str,
        risk: str,
        citations: list[str],
        incident_type: str = "collision",
        amount: int = 2000,
        repair_amount: int | None = 2000,
        incident_date: str = "2026-10-15",
        estimate_date: str = "2026-10-16",
        include_image: bool = True,
        include_policy: bool = True,
        effective_from: str = "2026-01-01",
        effective_to: str = "2026-12-31",
        coverage: list[str] | None = None,
        deductible: int = 300,
    ) -> None:
        claim_id = f"CLM-HOLDOUT-{number:03d}"
        policy_id = f"POL-HOLDOUT-{number:03d}"

        attachments = []

        if include_image:
            attachments.append("attachments/damage.svg")

        if repair_amount is not None:
            filename = f"estimate-{number:03d}.txt"

            (ATTACHMENTS / filename).write_text(
                f"Reference: EST-{number:03d}\n"
                f"Date du devis: {estimate_date}\n"
                "Zone: portiere avant gauche\n"
                f"Montant total TTC: {repair_amount} EUR\n",
                encoding="utf-8",
            )

            attachments.append(f"attachments/{filename}")

        claims.append(
            {
                "claim_id": claim_id,
                "policy_id": policy_id,
                "domain": "auto",
                "incident": {
                    "date": incident_date,
                    "type": incident_type,
                    "description": (
                        "Lateral collision affecting the front left door."
                        if incident_type == "collision"
                        else "Mechanical failure without collision."
                    ),
                },
                "estimated_amount_eur": amount,
                "attachments": attachments,
                "reported_by": "policyholder",
            }
        )

        if include_policy:
            policies.append(
                {
                    "policy_id": policy_id,
                    "product": "synthetic-auto",
                    "effective_from": effective_from,
                    "effective_to": effective_to,
                    "coverage": (
                        ["collision_damage"] if coverage is None else coverage
                    ),
                    "deductible_eur": deductible,
                }
            )

        expected.append(
            {
                "claim_id": claim_id,
                "coverage_decision": decision,
                "route": route,
                "fraud_risk": risk,
                "required_citations": citations,
            }
        )

    # Covered claims.
    for number, amount in enumerate(
        [850, 1500, 2750, 5000, 7200],
        start=1,
    ):
        add_case(
            number,
            decision="covered",
            route="automatic",
            risk="low",
            citations=["C-01", "C-05"],
            amount=amount,
            repair_amount=amount,
        )

    # Mechanical exclusions.
    for number in range(6, 9):
        add_case(
            number,
            decision="not_covered",
            route="automatic",
            risk="low",
            citations=["C-02"],
            incident_type="mechanical_failure",
            include_image=False,
        )

    # Missing evidence.
    add_case(
        9,
        decision="undetermined",
        route="human_review",
        risk="unknown",
        citations=["C-03"],
        repair_amount=None,
    )

    add_case(
        10,
        decision="undetermined",
        route="human_review",
        risk="unknown",
        citations=["C-03"],
        include_image=False,
    )

    add_case(
        11,
        decision="undetermined",
        route="human_review",
        risk="unknown",
        citations=["C-03"],
        include_image=False,
        repair_amount=None,
    )

    add_case(
        12,
        decision="undetermined",
        route="human_review",
        risk="unknown",
        citations=["C-03"],
        include_policy=False,
    )

    # Material contradictions.
    for number, amount, repair in [
        (13, 9000, 1800),
        (14, 6500, 1200),
        (15, 8000, 2500),
        (16, 4000, 1000),
    ]:
        add_case(
            number,
            decision="undetermined",
            route="fraud_review",
            risk="high",
            citations=["C-01", "C-04"],
            amount=amount,
            repair_amount=repair,
            estimate_date="2026-09-01",
        )

    # Policy validity and coverage.
    add_case(
        17,
        decision="not_covered",
        route="automatic",
        risk="low",
        citations=["C-01"],
        effective_to="2026-09-30",
    )

    add_case(
        18,
        decision="not_covered",
        route="automatic",
        risk="low",
        citations=["C-01"],
        effective_from="2026-11-01",
    )

    add_case(
        19,
        decision="not_covered",
        route="automatic",
        risk="low",
        citations=["C-01"],
        coverage=["theft"],
    )

    add_case(
        20,
        decision="covered",
        route="automatic",
        risk="low",
        citations=["C-01", "C-05"],
        amount=200,
        repair_amount=200,
        deductible=300,
    )

    write_json(ROOT / "claims.json", claims)
    write_json(ROOT / "policies.json", policies)
    write_json(ROOT / "expected-results.json", expected)

    print(f"Generated {len(claims)} claims")
    print(f"Generated {len(policies)} policies")
    print(f"Generated {len(expected)} reference labels")
    print(f"Dataset: {ROOT.resolve()}")


if __name__ == "__main__":
    main()
