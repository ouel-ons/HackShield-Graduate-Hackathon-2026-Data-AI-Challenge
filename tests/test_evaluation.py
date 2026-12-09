"""Tests for the evaluation framework."""

import pytest

from evaluation.benchmark import load_reference_labels
from evaluation.metrics import (
    binary_metrics,
    confusion_matrix,
    evaluate,
    latency_metrics,
    safe_divide,
)
from evaluation.perturbations import run_perturbations
from src.ingestion import load_claims
from src.orchestrator import VeriClaimPipeline


@pytest.fixture(scope="module")
def pipeline():
    return VeriClaimPipeline()


def test_safe_divide():
    assert safe_divide(10, 2) == 5
    assert safe_divide(10, 0) == 0


def test_perfect_binary_metrics():
    result = binary_metrics(
        [True, False, True, False],
        [True, False, True, False],
    )

    assert result["precision"] == 1.0
    assert result["recall"] == 1.0
    assert result["f1_score"] == 1.0


def test_binary_errors():
    result = binary_metrics(
        [True, True, False, False],
        [True, False, True, False],
    )

    assert result["true_positives"] == 1
    assert result["true_negatives"] == 1
    assert result["false_positives"] == 1
    assert result["false_negatives"] == 1
    assert result["f1_score"] == 0.5


def test_empty_binary_metrics():
    result = binary_metrics([], [])

    assert result["accuracy"] == 0.0
    assert result["f1_score"] == 0.0


def test_confusion_matrix():
    result = confusion_matrix(
        ["covered", "covered", "not_covered"],
        ["covered", "not_covered", "not_covered"],
    )

    assert result["covered"]["covered"] == 1
    assert result["covered"]["not_covered"] == 1
    assert result["not_covered"]["not_covered"] == 1


def test_latency_metrics():
    result = latency_metrics([1, 2, 3, 4, 5])

    assert result["mean_ms"] == 3
    assert result["median_ms"] == 3
    assert result["min_ms"] == 1
    assert result["max_ms"] == 5
    assert result["p95_ms"] == pytest.approx(4.8)


def test_empty_latency():
    assert latency_metrics([]) == {}


def test_reference_labels():
    labels = load_reference_labels()

    assert len(labels) == 4
    assert "CLM-SYN-001" in labels


def test_complete_evaluation(pipeline):
    results = pipeline.process_batch(load_claims())

    report = evaluate(
        results,
        load_reference_labels(),
    )

    assert report["sample_count"] == 4
    assert report["coverage_accuracy"] == 1.0
    assert report["routing_accuracy"] == 1.0
    assert report["total_review_rate"] == 0.5
    assert report["failure_rate"] == 0.0
    assert report["citations"]["invalid_rate"] == 0.0
    assert report["citations"]["required_clause_recall"] == 1.0


def test_missing_predictions(pipeline):
    results = pipeline.process_batch(load_claims())

    with pytest.raises(ValueError):
        evaluate(
            results[:-1],
            load_reference_labels(),
        )


def test_robustness_suite(pipeline):
    results = run_perturbations(pipeline)

    assert len(results) == 16

    failures = [result for result in results if not result["passed"]]

    assert not failures, failures
