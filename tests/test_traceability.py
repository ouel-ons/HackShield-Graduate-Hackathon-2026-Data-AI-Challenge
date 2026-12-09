"""Verify evidence traceability and blind arbitration."""

import pytest

from src.decision.arbiter import BlindArbiter
from src.ingestion import load_claims
from src.orchestrator import VeriClaimPipeline


@pytest.fixture(scope="module")
def results():
    pipeline = VeriClaimPipeline()

    return {result.claim_id: result for result in pipeline.process_batch(load_claims())}


def test_fraud_trace_exists(results):
    result = results["CLM-SYN-003"]

    assert result.fraud_trace

    codes = {signal["code"] for signal in result.fraud_trace}

    assert "amount_mismatch" in codes
    assert "estimate_predates_incident" in codes


def test_fraud_references_exist(results):
    for result in results.values():
        assert result.evidence_store is not None

        valid_ids = {
            evidence.evidence_id for evidence in result.evidence_store.evidences
        }

        for signal in result.fraud_trace:
            assert signal["evidence_ids"]
            assert set(signal["evidence_ids"]).issubset(valid_ids)


def test_low_risk_claim_trace(results):
    result = results["CLM-SYN-001"]

    assert result.fraud_trace == []


def test_trace_serialization(results):
    result = results["CLM-SYN-003"]
    serialized = result.to_dict()

    assert serialized["fraud_trace"]
    assert serialized["fraud_trace"] == result.fraud_trace


def test_blind_arbiter_replay(results):
    arbiter = BlindArbiter()

    for result in results.values():
        assert result.evidence_store is not None
        assert result.decision is not None

        replay = arbiter.decide(result.evidence_store)

        assert replay.model_dump() == (result.decision.model_dump())


def test_all_decision_citations_exist(results):
    for result in results.values():
        assert result.evidence_store is not None
        assert result.decision is not None

        valid_ids = {
            evidence.evidence_id for evidence in result.evidence_store.evidences
        }

        for citation in result.decision.citations:
            assert citation.evidence_id in valid_ids


def test_arbiter_without_raw_documents(
    results,
    monkeypatch,
):
    from pathlib import Path

    from src.config import DATA_DIR

    original_open = Path.open

    def guarded_open(path, *args, **kwargs):
        if path.resolve().is_relative_to(DATA_DIR.resolve()):
            raise PermissionError("Arbiter cannot access raw claim data")

        return original_open(path, *args, **kwargs)

    monkeypatch.setattr(Path, "open", guarded_open)

    arbiter = BlindArbiter()

    for result in results.values():
        assert result.evidence_store is not None

        decision = arbiter.decide(result.evidence_store)

        assert decision == result.decision
