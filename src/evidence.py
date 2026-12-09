"""EvidenceStore construction and validation."""

import json
from pathlib import Path

from jsonschema import Draft202012Validator

from src.config import EVIDENCE_SCHEMA_PATH
from src.models import (
    ConsistencyAssessment,
    Decision,
    Evidence,
    EvidenceStore,
    FraudAssessment,
)


class EvidenceError(ValueError):
    """Invalid evidence or citation."""


class EvidenceManager:
    """Manage evidence associated with a single claim."""

    def __init__(self, claim_id: str) -> None:
        self.claim_id = claim_id
        self._evidences: dict[str, Evidence] = {}

    def add(self, evidence: Evidence) -> None:
        """Insert a validated evidence record."""

        evidence = Evidence.model_validate(evidence.model_dump())

        if evidence.evidence_id in self._evidences:
            raise EvidenceError(f"Duplicate evidence: {evidence.evidence_id}")

        self._evidences[evidence.evidence_id] = evidence.model_copy(deep=True)

    def extend(self, evidences: list[Evidence]) -> None:
        """Insert multiple evidence records atomically."""

        pending = EvidenceManager(self.claim_id)
        pending._evidences = self._evidences.copy()

        for evidence in evidences:
            pending.add(evidence)

        self._evidences = pending._evidences

    def get(self, evidence_id: str) -> Evidence:
        """Retrieve evidence by identifier."""

        if evidence_id not in self._evidences:
            raise EvidenceError(f"Unknown evidence: {evidence_id}")

        return self._evidences[evidence_id].model_copy(deep=True)

    def all(self) -> list[Evidence]:
        """Return independent copies of all evidence."""

        return [evidence.model_copy(deep=True) for evidence in self._evidences.values()]

    def by_source(self, source_type: str) -> list[Evidence]:
        """Retrieve evidence from a particular modality."""

        return [
            evidence for evidence in self.all() if evidence.source_type == source_type
        ]

    def build(
        self,
        fraud: FraudAssessment | None = None,
        consistency: ConsistencyAssessment | None = None,
    ) -> EvidenceStore:
        """Construct a schema-compliant EvidenceStore."""

        store = EvidenceStore(
            claim_id=self.claim_id,
            evidences=self.all(),
            fraud=fraud
            or FraudAssessment(
                score=0.0,
                signals=["Fraud assessment not performed"],
            ),
            consistency=consistency
            or ConsistencyAssessment(
                status="ambiguous",
                issues=["Consistency assessment not performed"],
            ),
        )

        validate_store(store)

        return store


def validate_store(
    store: EvidenceStore,
    schema_path: Path = EVIDENCE_SCHEMA_PATH,
) -> None:
    """Validate against Pydantic and the official JSON schema."""

    validated = EvidenceStore.model_validate(store.model_dump())

    schema = json.loads(schema_path.read_text(encoding="utf-8"))

    validator = Draft202012Validator(schema)

    errors = list(
        validator.iter_errors(
            validated.model_dump(
                mode="json",
                exclude_none=True,
            )
        )
    )

    if errors:
        messages = "; ".join(error.message for error in errors)

        raise EvidenceError(messages)


def validate_citations(
    decision: Decision,
    store: EvidenceStore,
) -> None:
    """Reject nonexistent or mismatched evidence references."""

    if decision.claim_id != store.claim_id:
        raise EvidenceError("Decision claim ID mismatch")

    records = {evidence.evidence_id: evidence for evidence in store.evidences}

    for citation in decision.citations:
        evidence = records.get(citation.evidence_id)

        if evidence is None:
            raise EvidenceError(f"Invalid citation: {citation.evidence_id}")

        if citation.clause_id is not None:
            if evidence.source_type != "contract":
                raise EvidenceError("Clause citation must reference contract evidence")

            if evidence.attributes.get("clause_id") != citation.clause_id:
                raise EvidenceError(f"Clause mismatch: {citation.clause_id}")


def save_store(
    store: EvidenceStore,
    output_path: Path,
) -> None:
    """Persist a validated EvidenceStore as JSON."""

    validate_store(store)

    output_path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    output_path.write_text(
        store.model_dump_json(
            indent=2,
            exclude_none=True,
        ),
        encoding="utf-8",
    )


def load_store(path: Path) -> EvidenceStore:
    """Load and validate a persisted EvidenceStore."""

    store = EvidenceStore.model_validate_json(path.read_text(encoding="utf-8"))

    validate_store(store)

    return store
