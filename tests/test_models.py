"""Tests for VeriClaim data validation."""

import json
from pathlib import Path

import pytest
from jsonschema import validate
from pydantic import ValidationError

from src.models import (
    ConsistencyAssessment,
    Evidence,
    EvidenceStore,
    FraudAssessment,
    Policy,
)


def make_evidence() -> Evidence:
    return Evidence(
        evidence_id="ev-repair-amount",
        source_type="pdf",
        claim="Repair amount is 1850 EUR.",
        confidence=1.0,
        attributes={"amount_eur": 1850},
    )


def test_valid_evidence():
    evidence = make_evidence()

    assert evidence.attributes["amount_eur"] == 1850


@pytest.mark.parametrize("confidence", [-0.1, 1.1])
def test_invalid_confidence(confidence):
    with pytest.raises(ValidationError):
        Evidence(
            evidence_id="ev-test",
            source_type="form",
            claim="Test observation",
            confidence=confidence,
        )


def test_invalid_evidence_id():
    with pytest.raises(ValidationError):
        Evidence(
            evidence_id="invalid-id",
            source_type="form",
            claim="Test observation",
            confidence=0.9,
        )


def test_invalid_policy_dates():
    with pytest.raises(ValidationError):
        Policy(
            policy_id="POL-001",
            product="auto",
            effective_from="2026-12-31",
            effective_to="2026-01-01",
            coverage=["collision_damage"],
            deductible_eur=300,
        )


def test_duplicate_evidence_ids():
    evidence = make_evidence()

    with pytest.raises(ValidationError):
        EvidenceStore(
            claim_id="CLM-001",
            evidences=[evidence, evidence],
            fraud=FraudAssessment(score=0.0),
            consistency=ConsistencyAssessment(status="consistent"),
        )


def test_official_evidence_store():
    root = Path(__file__).resolve().parents[1]

    schema_path = root / "contracts/evidence-store.schema.json"

    example_path = root / "data/sample-claim/expected-evidence-store.json"

    schema = json.loads(schema_path.read_text(encoding="utf-8"))

    example = json.loads(example_path.read_text(encoding="utf-8"))

    store = EvidenceStore.model_validate(example)

    validate(
        instance=store.model_dump(
            mode="json",
            exclude_none=True,
        ),
        schema=schema,
    )

    assert store.claim_id == "CLM-DEMO-001"
