"""REST API integration tests."""

import pytest
from fastapi.testclient import TestClient

from src.api import app


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as test_client:
        yield test_client


def test_root(client):
    response = client.get("/")

    assert response.status_code == 200
    assert response.json()["name"] == "DeepCore VeriClaim"


def test_health(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["pipeline_ready"] is True


def test_list_claims(client):
    response = client.get("/claims")

    assert response.status_code == 200
    assert len(response.json()) == 4


def test_get_claim(client):
    response = client.get("/claims/CLM-SYN-001")

    assert response.status_code == 200
    assert response.json()["claim_id"] == "CLM-SYN-001"


def test_unknown_claim(client):
    response = client.get("/claims/UNKNOWN")

    assert response.status_code == 404


def test_analyze_covered_claim(client):
    response = client.post("/claims/CLM-SYN-001/analyze")

    assert response.status_code == 200

    decision = response.json()["decision"]

    assert decision["coverage_decision"] == "covered"
    assert decision["eligible_amount_eur"] == 1550


def test_analyze_fraud_review(client):
    response = client.post("/claims/CLM-SYN-003/analyze")

    decision = response.json()["decision"]

    assert response.status_code == 200
    assert decision["route"] == "fraud_review"
    assert decision["fraud_score"] == 0.75


def test_analyze_unknown_claim(client):
    response = client.post("/claims/UNKNOWN/analyze")

    assert response.status_code == 404


def test_batch_all(client):
    response = client.post(
        "/analyze/batch",
        json={},
    )

    assert response.status_code == 200

    payload = response.json()

    assert payload["total"] == 4
    assert payload["completed"] == 2
    assert payload["needs_human_review"] == 2
    assert payload["failed"] == 0


def test_batch_selected(client):
    response = client.post(
        "/analyze/batch",
        json={
            "claim_ids": [
                "CLM-SYN-001",
                "CLM-SYN-003",
            ],
        },
    )

    assert response.status_code == 200
    assert response.json()["total"] == 2


def test_batch_unknown(client):
    response = client.post(
        "/analyze/batch",
        json={"claim_ids": ["UNKNOWN"]},
    )

    assert response.status_code == 404


def test_batch_duplicate_ids(client):
    response = client.post(
        "/analyze/batch",
        json={
            "claim_ids": [
                "CLM-SYN-001",
                "CLM-SYN-001",
            ],
        },
    )

    assert response.status_code == 200
    assert response.json()["total"] == 1


def test_invalid_request(client):
    response = client.post(
        "/analyze/batch",
        json={"claim_ids": 123},
    )

    assert response.status_code == 422


def test_openapi_documentation(client):
    response = client.get("/openapi.json")

    assert response.status_code == 200
    assert "/analyze/batch" in response.json()["paths"]
