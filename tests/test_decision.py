"""Tests for fraud scoring, consistency and blind decisions."""

from pathlib import Path

import pytest

from src.agents.document import DocumentAgent
from src.agents.form import FormAgent
from src.agents.vision import VisionAgent
from src.decision.arbiter import BlindArbiter
from src.decision.auditor import ConsistencyAuditor
from src.evidence import EvidenceManager, validate_citations
from src.fraud.scorer import FraudScorer
from src.fraud.signals import FraudSignalDetector
from src.ingestion import load_claims
from src.retrieval.reasoner import ContractReasoner


@pytest.fixture(scope="module")
def reasoner():
    return ContractReasoner()


def build_evidences(index, reasoner):
    result = load_claims()[index]

    evidences = FormAgent().extract(result.claim)

    for attachment in result.claim.attachments:
        path = Path(attachment.path)

        if attachment.type == "pdf":
            evidences.extend(DocumentAgent().extract(path))

        elif attachment.type == "image":
            evidences.extend(VisionAgent().extract(path))

    evidences.extend(
        reasoner.analyze(
            result.claim,
            result.policy,
        )
    )

    return result.claim.claim_id, evidences


def build_store(index, reasoner):
    claim_id, evidences = build_evidences(
        index,
        reasoner,
    )

    fraud, additional = FraudScorer().assess(evidences)

    evidences.extend(additional)

    consistency = ConsistencyAuditor().audit(evidences)

    manager = EvidenceManager(claim_id)
    manager.extend(evidences)

    return manager.build(
        fraud=fraud,
        consistency=consistency,
    )


def test_normal_claim_risk(reasoner):
    _, evidences = build_evidences(0, reasoner)

    assessment, _ = FraudScorer().assess(evidences)

    assert assessment.score == 0.0
    assert assessment.signals == []


def test_amount_mismatch(reasoner):
    _, evidences = build_evidences(2, reasoner)

    signals = FraudSignalDetector().check_amounts(evidences)

    assert len(signals) == 1
    assert signals[0].code == "amount_mismatch"
    assert len(signals[0].evidence_ids) == 2


def test_date_mismatch(reasoner):
    _, evidences = build_evidences(2, reasoner)

    signals = FraudSignalDetector().check_dates(evidences)

    assert len(signals) == 1

    assert signals[0].code == "estimate_predates_incident"


def test_high_risk_claim(reasoner):
    _, evidences = build_evidences(2, reasoner)

    assessment, _ = FraudScorer().assess(evidences)

    assert assessment.score == 0.75
    assert len(assessment.signals) == 2


def test_missing_evidence_not_fraud(reasoner):
    _, evidences = build_evidences(1, reasoner)

    assessment, _ = FraudScorer().assess(evidences)

    assert assessment.score == 0.0


@pytest.mark.parametrize(
    ("index", "expected"),
    [
        (0, "consistent"),
        (1, "ambiguous"),
        (2, "inconsistent"),
        (3, "consistent"),
    ],
)
def test_consistency(index, expected, reasoner):
    store = build_store(index, reasoner)

    assert store.consistency.status == expected


@pytest.mark.parametrize(
    ("index", "coverage", "route", "risk"),
    [
        (0, "covered", "automatic", "low"),
        (1, "undetermined", "human_review", "unknown"),
        (2, "undetermined", "fraud_review", "high"),
        (3, "not_covered", "automatic", "low"),
    ],
)
def test_official_decisions(
    index,
    coverage,
    route,
    risk,
    reasoner,
):
    store = build_store(index, reasoner)

    decision = BlindArbiter().decide(store)

    assert decision.coverage_decision == coverage
    assert decision.route == route
    assert decision.fraud_risk == risk

    validate_citations(decision, store)


def test_eligible_compensation(reasoner):
    store = build_store(0, reasoner)

    decision = BlindArbiter().decide(store)

    assert decision.eligible_amount_eur == 1550


@pytest.mark.parametrize(
    ("index", "required"),
    [
        (0, {"C-01", "C-05"}),
        (1, {"C-03"}),
        (2, {"C-01", "C-04"}),
        (3, {"C-02"}),
    ],
)
def test_required_clauses(index, required, reasoner):
    store = build_store(index, reasoner)

    decision = BlindArbiter().decide(store)

    clauses = {
        citation.clause_id
        for citation in decision.citations
        if citation.clause_id is not None
    }

    assert required.issubset(clauses)


def test_no_compensation_during_review(reasoner):
    for index in (1, 2):
        store = build_store(index, reasoner)

        decision = BlindArbiter().decide(store)

        assert decision.needs_human_review
        assert decision.eligible_amount_eur is None


def test_extraction_failure_requires_review(reasoner):
    claim_id, evidences = build_evidences(
        0,
        reasoner,
    )

    fraud, _ = FraudScorer().assess(evidences)

    consistency = ConsistencyAuditor().audit(
        evidences,
        extraction_issues=["Unreadable attachment"],
    )

    manager = EvidenceManager(claim_id)
    manager.extend(evidences)

    store = manager.build(
        fraud=fraud,
        consistency=consistency,
    )

    decision = BlindArbiter().decide(store)

    assert decision.route == "human_review"


def test_blind_arbiter_without_raw_files(
    tmp_path,
    monkeypatch,
    reasoner,
):
    store = build_store(0, reasoner)

    monkeypatch.chdir(tmp_path)

    decision = BlindArbiter().decide(store)

    assert decision.coverage_decision == "covered"
