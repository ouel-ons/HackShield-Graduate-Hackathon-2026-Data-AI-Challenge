"""Tests for contract indexing and grounded reasoning."""

import pytest

from src.ingestion import load_claims
from src.retrieval.index import ContractIndex, tokenize
from src.retrieval.reasoner import ContractReasoner


@pytest.fixture(scope="module")
def index():
    return ContractIndex()


def test_tokenization():
    assert tokenize("Collision DAMAGE!") == [
        "collision",
        "damage",
    ]


def test_load_clauses(index):
    assert len(index.clauses) == 5


def test_exact_clause_lookup(index):
    clause = index.get("C-01")

    assert "Collision damage" in clause.title


def test_unknown_clause(index):
    with pytest.raises(KeyError):
        index.get("C-99")


def test_collision_retrieval(index):
    results = index.search("collision damage", k=3)

    assert "C-01" in {result.clause.clause_id for result in results}


def test_mechanical_failure_retrieval(index):
    results = index.search(
        "mechanical failure exclusion",
        k=2,
    )

    assert results[0].clause.clause_id == "C-02"


def test_empty_query(index):
    assert index.search("") == []


def test_unknown_query(index):
    assert index.search("xyzabc123unknown") == []


def test_k_larger_than_corpus(index):
    results = index.search("damage", k=100)

    assert len(results) <= 5


def test_collision_reasoning(index):
    result = load_claims()[0]

    evidences = ContractReasoner(index).analyze(
        result.claim,
        result.policy,
    )

    clauses = {
        evidence.attributes["clause_id"]
        for evidence in evidences
        if "clause_id" in evidence.attributes
    }

    assert {"C-01", "C-05"}.issubset(clauses)


def test_mechanical_failure_reasoning(index):
    result = load_claims()[3]

    evidences = ContractReasoner(index).analyze(
        result.claim,
        result.policy,
    )

    assert any(evidence.attributes.get("clause_id") == "C-02" for evidence in evidences)


def test_policy_validity(index):
    result = load_claims()[0]

    evidences = ContractReasoner(index).extract_policy(
        result.claim,
        result.policy,
    )

    records = {evidence.evidence_id: evidence for evidence in evidences}

    assert records["ev-policy-validity"].attributes["policy_active"] is True

    assert records["ev-policy-deductible"].attributes["deductible_eur"] == 300


def test_missing_policy(index):
    claim = load_claims()[0].claim

    evidences = ContractReasoner(index).extract_policy(
        claim,
        None,
    )

    assert evidences[0].attributes["policy_found"] is False


def test_duplicate_clauses(tmp_path):
    path = tmp_path / "contract.md"

    path.write_text(
        "## Clause C-01 - First\n"
        "First clause.\n\n"
        "## Clause C-01 - Second\n"
        "Second clause."
    )

    with pytest.raises(ValueError):
        ContractIndex(path)


def test_empty_contract(tmp_path):
    path = tmp_path / "contract.md"
    path.write_text("# Empty contract")

    with pytest.raises(ValueError):
        ContractIndex(path)


def test_expired_policy(index):
    result = load_claims()[0]

    policy = result.policy.model_copy(
        update={
            "effective_to": result.policy.effective_from,
        }
    )

    evidences = ContractReasoner(index).extract_policy(
        result.claim,
        policy,
    )

    validity = next(
        evidence
        for evidence in evidences
        if evidence.evidence_id == "ev-policy-validity"
    )

    assert validity.attributes["policy_active"] is False
