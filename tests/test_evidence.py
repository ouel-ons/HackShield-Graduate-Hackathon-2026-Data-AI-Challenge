"""Tests for EvidenceStore management and citations."""

import pytest

from src.evidence import (
    EvidenceError,
    EvidenceManager,
    load_store,
    save_store,
    validate_citations,
)
from src.models import Citation, Decision, Evidence


def make_evidence(evidence_id="ev-test"):
    return Evidence(
        evidence_id=evidence_id,
        source_type="form",
        claim="Test observation",
        confidence=1.0,
        attributes={"value": 100},
    )


def make_decision(evidence_id):
    return Decision(
        claim_id="CLM-001",
        coverage_decision="covered",
        route="automatic",
        fraud_score=0.0,
        fraud_risk="low",
        eligible_amount_eur=100,
        citations=[
            Citation(
                evidence_id=evidence_id,
                explanation="Test citation",
            )
        ],
        confidence=1.0,
        needs_human_review=False,
        explanation="Test decision",
    )


def test_add_evidence():
    manager = EvidenceManager("CLM-001")
    manager.add(make_evidence())

    assert len(manager.all()) == 1


def test_duplicate_evidence():
    manager = EvidenceManager("CLM-001")
    manager.add(make_evidence())

    with pytest.raises(EvidenceError):
        manager.add(make_evidence())


def test_unknown_evidence():
    manager = EvidenceManager("CLM-001")

    with pytest.raises(EvidenceError):
        manager.get("ev-unknown")


def test_evidence_copy():
    manager = EvidenceManager("CLM-001")
    manager.add(make_evidence())

    evidence = manager.get("ev-test")
    evidence.attributes["value"] = 999

    assert manager.get("ev-test").attributes["value"] == 100


def test_atomic_extension():
    manager = EvidenceManager("CLM-001")

    with pytest.raises(EvidenceError):
        manager.extend(
            [
                make_evidence(),
                make_evidence(),
            ]
        )

    assert manager.all() == []


def test_save_and_load(tmp_path):
    manager = EvidenceManager("CLM-001")
    manager.add(make_evidence())

    store = manager.build()
    path = tmp_path / "evidence.json"

    save_store(store, path)

    assert load_store(path) == store


def test_valid_citation():
    manager = EvidenceManager("CLM-001")
    manager.add(make_evidence())

    validate_citations(
        make_decision("ev-test"),
        manager.build(),
    )


def test_invalid_citation():
    manager = EvidenceManager("CLM-001")
    manager.add(make_evidence())

    with pytest.raises(EvidenceError):
        validate_citations(
            make_decision("ev-invented"),
            manager.build(),
        )


def test_invalid_clause_citation():
    manager = EvidenceManager("CLM-001")
    manager.add(make_evidence())

    decision = make_decision("ev-test")
    decision.citations[0].clause_id = "C-01"

    with pytest.raises(EvidenceError):
        validate_citations(
            decision,
            manager.build(),
        )


def test_source_filter():
    manager = EvidenceManager("CLM-001")
    manager.add(make_evidence())

    assert len(manager.by_source("form")) == 1
    assert manager.by_source("image") == []
