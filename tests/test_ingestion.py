"""Tests for claim ingestion and normalization."""

import pytest

from src.config import (
    CLAIMS_PATH,
    POLICIES_PATH,
    SAMPLE_DIR,
)
from src.ingestion import (
    IngestionError,
    classify_attachment,
    ingest_claim,
    load_claims,
    load_json,
    load_policies,
    normalize_claim,
    resolve_attachment,
)


def test_load_official_claims():
    results = load_claims()

    assert len(results) == 4
    assert results[0].claim.claim_id == "CLM-SYN-001"
    assert all(result.policy is not None for result in results)


def test_load_official_policies():
    policies = load_policies()

    assert len(policies) == 4
    assert policies["POL-SYN-AUTO-001"].deductible_eur == 300


@pytest.mark.parametrize(
    ("filename", "expected"),
    [
        ("damage.svg", "image"),
        ("damage.jpg", "image"),
        ("estimate.pdf", "pdf"),
        ("estimate.txt", "pdf"),
        ("statement.wav", "audio"),
    ],
)
def test_attachment_classification(filename, expected):
    assert classify_attachment(filename) == expected


def test_unsupported_attachment():
    with pytest.raises(IngestionError):
        classify_attachment("unknown.exe")


def test_missing_attachment(tmp_path):
    raw = load_json(CLAIMS_PATH)[0]
    raw["attachments"] = ["missing.pdf"]

    claim, issues = normalize_claim(
        raw,
        tmp_path,
        tmp_path,
    )

    assert claim.attachments == []
    assert any(issue.code == "missing_attachment" for issue in issues)


def test_path_traversal(tmp_path):
    with pytest.raises(IngestionError):
        resolve_attachment(
            "../outside.pdf",
            tmp_path,
            tmp_path,
        )


def test_invalid_claim(tmp_path):
    with pytest.raises(IngestionError):
        normalize_claim({}, tmp_path, tmp_path)


def test_missing_policy():
    raw = load_json(CLAIMS_PATH)[0]
    raw["policy_id"] = "UNKNOWN"

    result = ingest_claim(
        raw,
        load_policies(POLICIES_PATH),
        CLAIMS_PATH.parent,
    )

    assert result.policy is None
    assert any(issue.code == "missing_policy" for issue in result.issues)


def test_official_sample_normalization():
    raw = load_json(SAMPLE_DIR / "claim.json")

    claim, issues = normalize_claim(raw, SAMPLE_DIR)

    assert claim.claim_id == "CLM-DEMO-001"
    assert claim.estimated_amount_eur == 1850
    assert claim.policy_id == "POL-SYN-001"
    assert len(claim.attachments) == 4

    assert any(issue.code == "missing_incident_type" for issue in issues)


def test_empty_attachment(tmp_path):
    attachment = tmp_path / "empty.pdf"
    attachment.touch()

    raw = load_json(CLAIMS_PATH)[0]
    raw["attachments"] = ["empty.pdf"]

    claim, issues = normalize_claim(
        raw,
        tmp_path,
        tmp_path,
    )

    assert not claim.attachments
    assert any(issue.code == "empty_attachment" for issue in issues)


def test_attachment_type_mismatch(tmp_path):
    raw = load_json(CLAIMS_PATH)[0]

    raw["attachments"] = [{"type": "image", "path": "estimate.pdf"}]

    claim, issues = normalize_claim(
        raw,
        tmp_path,
        tmp_path,
    )

    assert not claim.attachments
    assert any(issue.code == "invalid_attachment" for issue in issues)


def test_duplicate_attachment():
    raw = load_json(CLAIMS_PATH)[0]
    raw["attachments"] *= 2

    claim, issues = normalize_claim(
        raw,
        CLAIMS_PATH.parent,
    )

    assert len(claim.attachments) == 2
    assert not issues
