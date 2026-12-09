"""Cross-source consistency and completeness auditing."""

from src.config import MIN_EVIDENCE_CONFIDENCE
from src.fraud.signals import (
    FraudSignalDetector,
    find_evidence,
    get_attribute,
)
from src.models import (
    ConsistencyAssessment,
    Evidence,
)


class ConsistencyAuditor:
    """Detect contradictions and insufficient evidence."""

    def __init__(self) -> None:
        self.detector = FraudSignalDetector()

    def audit(
        self,
        evidences: list[Evidence],
        ingestion_issues: list[str] | None = None,
        extraction_issues: list[str] | None = None,
    ) -> ConsistencyAssessment:
        """Evaluate consistency and evidence completeness."""

        issues = [
            *(ingestion_issues or []),
            *(extraction_issues or []),
        ]

        incident_type = get_attribute(
            evidences,
            "incident_type",
            source_type="form",
        )

        policy_found = get_attribute(
            evidences,
            "policy_found",
            False,
            "contract",
        )

        if not policy_found:
            issues.append("Policy could not be verified.")

        if incident_type in (None, "unknown"):
            issues.append("Incident type is unknown.")

        contradictions = self.detector.detect(evidences)

        if contradictions:
            issues.extend(signal.description for signal in contradictions)

            return ConsistencyAssessment(
                status="inconsistent",
                issues=list(dict.fromkeys(issues)),
            )

        if incident_type == "collision":
            amounts = find_evidence(
                evidences,
                "amount_eur",
                "pdf",
            )

            if not amounts:
                issues.append("Missing documented repair amount.")

            damage = [
                evidence
                for evidence in evidences
                if evidence.source_type == "image"
                and evidence.attributes.get("damage_status") == "indicated"
                and evidence.confidence >= MIN_EVIDENCE_CONFIDENCE
            ]

            if not damage:
                issues.append("Insufficient image evidence of collision damage.")

            document_zones = find_evidence(
                evidences,
                "damage_zone",
                "pdf",
            )

            if not document_zones:
                issues.append("Missing documented damage location.")

            if damage and document_zones:
                from src.agents.vision import (
                    VisionAgent,
                    normalize_text,
                )

                documented_zones = set()

                for evidence in document_zones:
                    text = normalize_text(evidence.attributes["damage_zone"])

                    for label, canonical in VisionAgent.ZONES.items():
                        if label in text:
                            documented_zones.add(canonical)

                image_zones = {
                    evidence.attributes["damage_zone"] for evidence in damage
                }

                if not (documented_zones & image_zones):
                    issues.append(
                        "Image and repair damage locations could not be reconciled."
                    )

        return ConsistencyAssessment(
            status=("ambiguous" if issues else "consistent"),
            issues=list(dict.fromkeys(issues)),
        )
