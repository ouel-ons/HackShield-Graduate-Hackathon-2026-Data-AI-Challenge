"""End-to-end pipeline integration tests."""

import json

import pytest

from src.config import CLAIMS_PATH, DATA_DIR
from src.evidence import validate_citations
from src.ingestion import (
    ingest_claim,
    load_claims,
    load_json,
    load_policies,
)
from src.orchestrator import VeriClaimPipeline


@pytest.fixture(scope="module")
def pipeline():
    return VeriClaimPipeline()


@pytest.fixture(scope="module")
def claims():
    return load_claims()


@pytest.mark.parametrize(
    ("index", "coverage", "route"),
    [
        (0, "covered", "automatic"),
        (1, "undetermined", "human_review"),
        (2, "undetermined", "fraud_review"),
        (3, "not_covered", "automatic"),
    ],
)
def test_complete_pipeline(
    pipeline,
    claims,
    index,
    coverage,
    route,
):
    result = pipeline.process(claims[index])

    assert result.status != "failed"
    assert result.decision is not None
    assert result.evidence_store is not None

    assert result.decision.coverage_decision == coverage

    assert result.decision.route == route

    validate_citations(
        result.decision,
        result.evidence_store,
    )


def test_batch_processing(pipeline, claims):
    results = pipeline.process_batch(claims)

    assert len(results) == 4

    assert sum(result.status == "completed" for result in results) == 2

    assert sum(result.status == "needs_human_review" for result in results) == 2


def test_processing_timings(pipeline, claims):
    result = pipeline.process(claims[0])

    assert result.total_time_ms >= 0

    required = {
        "form",
        "attachments",
        "contract",
        "fraud",
        "consistency",
        "evidence_store",
        "arbiter",
        "citations",
    }

    assert required.issubset(result.timings_ms.keys())

    assert all(duration >= 0 for duration in result.timings_ms.values())


def test_json_serialization(pipeline, claims):
    result = pipeline.process(claims[0])

    serialized = json.dumps(
        result.to_dict(),
        allow_nan=False,
    )

    payload = json.loads(serialized)

    assert payload["claim_id"] == "CLM-SYN-001"

    assert payload["decision"]["eligible_amount_eur"] == 1550


def test_missing_attachment(pipeline):
    raw = load_json(CLAIMS_PATH)[0]

    raw["attachments"].append("../sample-claim/missing.pdf")

    ingestion = ingest_claim(
        raw,
        load_policies(),
        CLAIMS_PATH.parent,
        DATA_DIR,
    )

    result = pipeline.process(ingestion)

    assert result.decision is not None
    assert result.decision.needs_human_review

    assert any(issue.code == "missing_attachment" for issue in result.issues)


def test_corrupted_attachment(
    pipeline,
    tmp_path,
):
    raw = load_json(CLAIMS_PATH)[0]

    corrupted = tmp_path / "corrupted.pdf"
    corrupted.write_text("Not a valid PDF")

    raw["attachments"] = [
        str(corrupted),
    ]

    ingestion = ingest_claim(
        raw,
        load_policies(),
        tmp_path,
        tmp_path,
    )

    result = pipeline.process(ingestion)

    assert result.decision is not None
    assert result.decision.route == "human_review"

    assert any(issue.code == "extraction_failed" for issue in result.issues)


def test_missing_policy(pipeline):
    raw = load_json(CLAIMS_PATH)[0]

    raw["policy_id"] = "UNKNOWN-POLICY"

    ingestion = ingest_claim(
        raw,
        load_policies(),
        CLAIMS_PATH.parent,
    )

    result = pipeline.process(ingestion)

    assert result.decision is not None

    assert result.decision.coverage_decision == "undetermined"

    assert result.decision.needs_human_review


def test_deterministic_decisions(
    pipeline,
    claims,
):
    first = pipeline.process(claims[0])
    second = pipeline.process(claims[0])

    assert first.decision == second.decision

    assert first.evidence_store == second.evidence_store


def test_arbiter_failure(
    pipeline,
    claims,
    monkeypatch,
):
    def fail(store):
        raise RuntimeError("Simulated arbiter failure")

    monkeypatch.setattr(
        pipeline.arbiter,
        "decide",
        fail,
    )

    result = pipeline.process(claims[0])

    assert result.status == "failed"
    assert result.decision is None
    assert result.evidence_store is not None

    assert any(issue.stage == "arbiter" for issue in result.issues)
