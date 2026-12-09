"""Explainable fraud-risk signals derived from evidence."""

from dataclasses import dataclass
from datetime import date
from typing import Any

from src.models import Evidence


@dataclass(frozen=True)
class FraudSignal:
    """An individual risk indicator."""

    code: str
    description: str
    weight: float
    evidence_ids: tuple[str, ...]


def find_evidence(
    evidences: list[Evidence],
    attribute: str,
    source_type: str | None = None,
) -> list[Evidence]:
    """Find evidence containing a particular attribute."""

    return [
        evidence
        for evidence in evidences
        if attribute in evidence.attributes
        and (source_type is None or evidence.source_type == source_type)
    ]


def get_attribute(
    evidences: list[Evidence],
    attribute: str,
    default: Any = None,
    source_type: str | None = None,
) -> Any:
    """Retrieve the first matching evidence attribute."""

    matches = find_evidence(
        evidences,
        attribute,
        source_type,
    )

    if not matches:
        return default

    return matches[0].attributes[attribute]


class FraudSignalDetector:
    """Detect material contradictions without alleging fraud."""

    def detect(
        self,
        evidences: list[Evidence],
    ) -> list[FraudSignal]:
        """Run all applicable risk checks."""

        incident_type = get_attribute(
            evidences,
            "incident_type",
            source_type="form",
        )

        if incident_type != "collision":
            return []

        return [
            *self.check_amounts(evidences),
            *self.check_dates(evidences),
            *self.check_document_conflicts(evidences),
        ]

    def check_amounts(
        self,
        evidences: list[Evidence],
    ) -> list[FraudSignal]:
        """Compare declared and documented repair amounts."""

        declared = find_evidence(
            evidences,
            "estimated_amount_eur",
            "form",
        )

        documented = find_evidence(
            evidences,
            "amount_eur",
            "pdf",
        )

        if not declared or not documented:
            return []

        form = declared[0]
        claimed_amount = float(form.attributes["estimated_amount_eur"])

        signals = []

        for document in documented:
            repair_amount = float(document.attributes["amount_eur"])

            difference = abs(claimed_amount - repair_amount)

            relative_difference = difference / max(
                claimed_amount,
                repair_amount,
                1.0,
            )

            if relative_difference >= 0.30 and difference >= 500:
                signals.append(
                    FraudSignal(
                        code="amount_mismatch",
                        description=(
                            f"Declared amount {claimed_amount:.2f} EUR "
                            f"differs from documented amount "
                            f"{repair_amount:.2f} EUR."
                        ),
                        weight=0.40,
                        evidence_ids=(
                            form.evidence_id,
                            document.evidence_id,
                        ),
                    )
                )

        return signals

    def check_dates(
        self,
        evidences: list[Evidence],
    ) -> list[FraudSignal]:
        """Detect repair estimates predating the incident."""

        incidents = find_evidence(
            evidences,
            "incident_date",
            "form",
        )

        estimates = find_evidence(
            evidences,
            "estimate_date",
            "pdf",
        )

        if not incidents or not estimates:
            return []

        incident = incidents[0]

        incident_date = date.fromisoformat(incident.attributes["incident_date"])

        signals = []

        for estimate in estimates:
            estimate_date = date.fromisoformat(estimate.attributes["estimate_date"])

            if estimate_date < incident_date:
                signals.append(
                    FraudSignal(
                        code="estimate_predates_incident",
                        description=(
                            f"Repair estimate dated {estimate_date} "
                            f"predates incident dated {incident_date}."
                        ),
                        weight=0.35,
                        evidence_ids=(
                            incident.evidence_id,
                            estimate.evidence_id,
                        ),
                    )
                )

        return signals

    def check_document_conflicts(
        self,
        evidences: list[Evidence],
    ) -> list[FraudSignal]:
        """Detect conflicting totals within the same document."""

        groups: dict[str, list[Evidence]] = {}

        for evidence in find_evidence(
            evidences,
            "amount_eur",
            "pdf",
        ):
            digest = evidence.attributes.get("document_hash")

            if digest:
                groups.setdefault(digest, []).append(evidence)

        signals = []

        for records in groups.values():
            amounts = {float(record.attributes["amount_eur"]) for record in records}

            if len(amounts) > 1:
                signals.append(
                    FraudSignal(
                        code="conflicting_document_totals",
                        description=(
                            "A repair document contains conflicting total amounts."
                        ),
                        weight=0.30,
                        evidence_ids=tuple(record.evidence_id for record in records),
                    )
                )

        return signals
