"""Extract structured observations from claim forms."""

from src.models import Claim, Evidence


class FormAgent:
    """Deterministic claim form extraction agent."""

    name = "form_agent"

    def extract(self, claim: Claim) -> list[Evidence]:
        """Transform declared fields into traceable evidence."""

        incident = claim.incident

        evidences = [
            Evidence(
                evidence_id="ev-form-incident-date",
                source_type="form",
                source_ref="claim.json#/incident/date",
                claim=(f"The declared incident date is {incident.date.isoformat()}."),
                confidence=1.0,
                attributes={"incident_date": incident.date.isoformat()},
            ),
            Evidence(
                evidence_id="ev-form-incident-type",
                source_type="form",
                source_ref="claim.json#/incident/type",
                claim=(f"The declared incident type is {incident.type}."),
                confidence=(0.0 if incident.type == "unknown" else 1.0),
                attributes={"incident_type": incident.type},
            ),
            Evidence(
                evidence_id="ev-form-description",
                source_type="form",
                source_ref="claim.json#/incident/description",
                claim=incident.description,
                confidence=1.0,
                attributes={"description": incident.description},
            ),
            Evidence(
                evidence_id="ev-form-estimated-amount",
                source_type="form",
                source_ref="claim.json#/estimated_amount_eur",
                claim=(
                    "The claimant declares an estimated amount of "
                    f"{claim.estimated_amount_eur:.2f} EUR."
                ),
                confidence=1.0,
                attributes={"estimated_amount_eur": (claim.estimated_amount_eur)},
            ),
            Evidence(
                evidence_id="ev-form-policy-id",
                source_type="form",
                source_ref="claim.json#/policy_id",
                claim=(f"The declared policy is {claim.policy_id}."),
                confidence=1.0,
                attributes={"policy_id": claim.policy_id},
            ),
        ]

        if incident.location:
            evidences.append(
                Evidence(
                    evidence_id="ev-form-location",
                    source_type="form",
                    source_ref="claim.json#/incident/location",
                    claim=(f"The declared incident location is {incident.location}."),
                    confidence=1.0,
                    attributes={"location": incident.location},
                )
            )

        if claim.reported_by:
            evidences.append(
                Evidence(
                    evidence_id="ev-form-reported-by",
                    source_type="form",
                    source_ref="claim.json#/reported_by",
                    claim=(f"The claim was reported by {claim.reported_by}."),
                    confidence=1.0,
                    attributes={"reported_by": claim.reported_by},
                )
            )

        return evidences
