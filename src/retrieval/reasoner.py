"""Grounded contract retrieval and policy reasoning."""

from src.models import Claim, Evidence, Policy
from src.retrieval.index import Clause, ContractIndex


class ContractReasoner:
    """Retrieve relevant clauses and extract policy facts."""

    name = "contract_reasoner"

    def __init__(
        self,
        index: ContractIndex | None = None,
    ) -> None:
        self.index = index or ContractIndex()

    @staticmethod
    def clause_evidence(
        clause: Clause,
        retrieval_score: float | None = None,
    ) -> Evidence:
        """Convert a real contract clause into evidence."""

        attributes = {
            "clause_id": clause.clause_id,
            "title": clause.title,
            "clause_text": clause.text,
        }

        if retrieval_score is not None:
            attributes["retrieval_score"] = retrieval_score

        return Evidence(
            evidence_id=(f"ev-contract-{clause.clause_id.lower()}"),
            source_type="contract",
            source_ref=clause.source_ref,
            claim=clause.text,
            confidence=1.0,
            attributes=attributes,
        )

    def retrieve_clauses(
        self,
        claim: Claim,
    ) -> list[Evidence]:
        """Retrieve relevant clauses with mandatory rule coverage."""

        query = (
            f"{claim.incident.type} "
            f"{claim.incident.description} "
            "insurance coverage evidence deductible fraud"
        )

        retrieved = self.index.search(query, k=3)

        selected = {
            result.clause.clause_id: self.clause_evidence(
                result.clause,
                result.score,
            )
            for result in retrieved
        }

        required = {"C-03", "C-04"}

        if claim.incident.type == "collision":
            required.update({"C-01", "C-05"})

        elif claim.incident.type == "mechanical_failure":
            required.add("C-02")

        for clause_id in sorted(required):
            if clause_id not in selected:
                selected[clause_id] = self.clause_evidence(self.index.get(clause_id))

        return [selected[clause_id] for clause_id in sorted(selected)]

    def extract_policy(
        self,
        claim: Claim,
        policy: Policy | None,
    ) -> list[Evidence]:
        """Extract verified policy facts and coverage conditions."""

        if policy is None:
            return [
                Evidence(
                    evidence_id="ev-policy-missing",
                    source_type="contract",
                    source_ref="policies.json",
                    claim=(f"Policy {claim.policy_id} was not found in the registry."),
                    confidence=1.0,
                    attributes={
                        "policy_found": False,
                        "policy_id": claim.policy_id,
                    },
                )
            ]

        if policy.policy_id != claim.policy_id:
            raise ValueError("Claim and policy ID mismatch")

        source = f"policies.json#{policy.policy_id}"

        active = policy.effective_from <= claim.incident.date <= policy.effective_to

        coverage_map = {
            "collision": "collision_damage",
            "theft": "theft",
            "glass": "glass",
        }

        required_coverage = coverage_map.get(claim.incident.type)

        coverage_available = (
            required_coverage in policy.coverage
            if required_coverage is not None
            else None
        )

        return [
            Evidence(
                evidence_id="ev-policy-identity",
                source_type="contract",
                source_ref=source,
                claim=f"Policy {policy.policy_id} was found.",
                confidence=1.0,
                attributes={
                    "policy_found": True,
                    "policy_id": policy.policy_id,
                    "product": policy.product,
                },
            ),
            Evidence(
                evidence_id="ev-policy-validity",
                source_type="contract",
                source_ref=f"{source}/effective_dates",
                claim=(
                    "Policy is active on the declared incident date."
                    if active
                    else "Policy is not active on the incident date."
                ),
                confidence=1.0,
                attributes={
                    "policy_active": active,
                    "effective_from": (policy.effective_from.isoformat()),
                    "effective_to": (policy.effective_to.isoformat()),
                },
            ),
            Evidence(
                evidence_id="ev-policy-coverage",
                source_type="contract",
                source_ref=f"{source}/coverage",
                claim=("Policy coverage: " + ", ".join(policy.coverage)),
                confidence=1.0,
                attributes={
                    "coverage": policy.coverage,
                    "required_coverage": required_coverage,
                    "coverage_available": coverage_available,
                },
            ),
            Evidence(
                evidence_id="ev-policy-deductible",
                source_type="contract",
                source_ref=f"{source}/deductible_eur",
                claim=(f"The policy deductible is {policy.deductible_eur:.2f} EUR."),
                confidence=1.0,
                attributes={
                    "deductible_eur": policy.deductible_eur,
                },
            ),
        ]

    def analyze(
        self,
        claim: Claim,
        policy: Policy | None,
    ) -> list[Evidence]:
        """Produce grounded contract and policy evidence."""

        return [
            *self.extract_policy(claim, policy),
            *self.retrieve_clauses(claim),
        ]
