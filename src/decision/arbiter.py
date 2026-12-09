"""Blind insurance decision engine.

The arbiter receives only a validated EvidenceStore.
It never opens original claim documents or images.
"""

from decimal import ROUND_HALF_UP, Decimal

from src.config import FRAUD_REVIEW_THRESHOLD
from src.evidence import validate_citations, validate_store
from src.fraud.scorer import FraudScorer
from src.fraud.signals import get_attribute
from src.models import (
    Citation,
    CoverageDecision,
    Decision,
    DecisionRoute,
    EvidenceStore,
)


class BlindArbiter:
    """Produce grounded insurance recommendations."""

    name = "blind_arbiter"

    def decide(self, store: EvidenceStore) -> Decision:
        """Generate a decision using validated evidence only."""

        validate_store(store)

        evidences = store.evidences

        records = {evidence.evidence_id: evidence for evidence in evidences}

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

        policy_active = get_attribute(
            evidences,
            "policy_active",
            source_type="contract",
        )

        coverage_available = get_attribute(
            evidences,
            "coverage_available",
            source_type="contract",
        )

        citations: list[Citation] = []

        def cite(evidence_id: str) -> None:
            """Cite an existing evidence record."""

            evidence = records.get(evidence_id)

            if evidence is None:
                return

            if any(citation.evidence_id == evidence_id for citation in citations):
                return

            citations.append(
                Citation(
                    evidence_id=evidence_id,
                    clause_id=evidence.attributes.get("clause_id"),
                    explanation=evidence.claim,
                )
            )

        def cite_clause(clause_id: str) -> None:
            cite(f"ev-contract-{clause_id.lower()}")

        def cite_sources(
            source_types: set[str],
        ) -> None:
            for evidence in evidences:
                if evidence.source_type in source_types:
                    cite(evidence.evidence_id)

        def has_clause(clause_id: str) -> bool:
            evidence = records.get(f"ev-contract-{clause_id.lower()}")

            return (
                evidence is not None
                and evidence.source_type == "contract"
                and evidence.attributes.get("clause_id") == clause_id
            )

        def finish(
            coverage: CoverageDecision,
            route: DecisionRoute,
            explanation: str,
            confidence: float,
            amount: float | None = None,
        ) -> Decision:
            """Validate the final recommendation."""

            if not citations:
                if not evidences:
                    raise ValueError("Cannot decide without evidence")

                cite(evidences[0].evidence_id)

            risk = FraudScorer.classify(
                store.fraud.score,
                insufficient_evidence=(store.consistency.status == "ambiguous"),
            )

            decision = Decision(
                claim_id=store.claim_id,
                coverage_decision=coverage,
                route=route,
                fraud_score=store.fraud.score,
                fraud_risk=risk,
                fraud_signals=store.fraud.signals,
                eligible_amount_eur=amount,
                citations=citations,
                confidence=confidence,
                needs_human_review=(route != "automatic"),
                explanation=explanation,
            )

            validate_citations(decision, store)

            return decision

        cite("ev-form-incident-type")
        cite("ev-form-incident-date")
        cite("ev-policy-identity")
        cite("ev-policy-validity")
        cite("ev-policy-coverage")

        # ----------------------------------------------------
        # 1. Material contradictions and fraud-risk review
        # ----------------------------------------------------

        if (
            store.fraud.score >= FRAUD_REVIEW_THRESHOLD
            or store.consistency.status == "inconsistent"
        ):
            cite_clause("C-04")

            if incident_type == "collision":
                cite_clause("C-01")

            cite_sources({"form", "pdf", "image"})

            return finish(
                "undetermined",
                "fraud_review",
                (
                    "Material inconsistencies require specialist "
                    "review. Risk indicators do not establish fraud. "
                    + "; ".join(store.consistency.issues)
                ),
                0.85,
            )

        # ----------------------------------------------------
        # 2. Missing or unverifiable policy
        # ----------------------------------------------------

        if not policy_found:
            cite("ev-policy-missing")
            cite_clause("C-03")

            return finish(
                "undetermined",
                "human_review",
                "The insurance policy could not be verified.",
                0.50,
            )

        # ----------------------------------------------------
        # 3. Explicit mechanical failure exclusion
        # ----------------------------------------------------

        if (
            incident_type == "mechanical_failure"
            and has_clause("C-02")
            and policy_active is True
            and store.consistency.status == "consistent"
        ):
            cite_clause("C-02")
            cite("ev-form-description")

            return finish(
                "not_covered",
                "automatic",
                (
                    "The declared mechanical failure without "
                    "an insured collision is excluded under C-02."
                ),
                0.95,
            )

        # ----------------------------------------------------
        # 4. Incomplete or ambiguous evidence
        # ----------------------------------------------------

        if store.consistency.status == "ambiguous":
            cite_clause("C-03")
            cite_sources({"form", "pdf", "image"})

            return finish(
                "undetermined",
                "human_review",
                (
                    "Additional evidence is required: "
                    + "; ".join(store.consistency.issues)
                ),
                0.50,
            )

        # ----------------------------------------------------
        # 5. Collision coverage conditions
        # ----------------------------------------------------

        if incident_type == "collision":
            cite_clause("C-01")

            if not has_clause("C-01"):
                return finish(
                    "undetermined",
                    "human_review",
                    "Applicable collision clause is unavailable.",
                    0.50,
                )

            if policy_active is False or coverage_available is False:
                return finish(
                    "not_covered",
                    "automatic",
                    ("Collision coverage conditions are not satisfied."),
                    0.90,
                )

            if policy_active is not True or coverage_available is not True:
                return finish(
                    "undetermined",
                    "human_review",
                    "Collision coverage could not be verified.",
                    0.50,
                )

            repair_amounts = {
                Decimal(str(evidence.attributes["amount_eur"]))
                for evidence in evidences
                if evidence.source_type == "pdf" and "amount_eur" in evidence.attributes
            }

            deductible = get_attribute(
                evidences,
                "deductible_eur",
                source_type="contract",
            )

            if len(repair_amounts) != 1 or deductible is None or not has_clause("C-05"):
                cite_clause("C-03")
                cite_sources({"pdf"})

                return finish(
                    "undetermined",
                    "human_review",
                    "Eligible compensation cannot be determined.",
                    0.50,
                )

            repair_amount = next(iter(repair_amounts))

            eligible = max(
                Decimal(0),
                repair_amount - Decimal(str(deductible)),
            ).quantize(
                Decimal("0.01"),
                rounding=ROUND_HALF_UP,
            )

            cite_clause("C-05")
            cite("ev-policy-deductible")
            cite_sources({"form", "pdf", "image"})

            return finish(
                "covered",
                "automatic",
                (
                    "Collision coverage conditions are satisfied. "
                    f"Documented repair amount: {repair_amount:.2f} EUR. "
                    f"Deductible: {deductible:.2f} EUR. "
                    f"Eligible compensation: {eligible:.2f} EUR."
                ),
                0.90,
                float(eligible),
            )

        # ----------------------------------------------------
        # 6. Unsupported incident or coverage conditions
        # ----------------------------------------------------

        cite_clause("C-03")

        return finish(
            "undetermined",
            "human_review",
            "No supported automatic decision rule applies.",
            0.50,
        )
