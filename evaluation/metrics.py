"""Reproducible claim-processing evaluation metrics."""

from collections import Counter
from statistics import mean, median

import numpy as np

from src.evidence import validate_citations
from src.orchestrator import ProcessingResult


def safe_divide(numerator: float, denominator: float) -> float:
    """Avoid division by zero."""

    return numerator / denominator if denominator else 0.0


def confusion_matrix(
    expected: list[str],
    predicted: list[str],
) -> dict:
    """Build a multiclass confusion matrix."""

    if len(expected) != len(predicted):
        raise ValueError("Prediction and label counts differ")

    labels = sorted(set(expected) | set(predicted))

    matrix = {actual: {prediction: 0 for prediction in labels} for actual in labels}

    for actual, prediction in zip(
        expected,
        predicted,
        strict=True,
    ):
        matrix[actual][prediction] += 1

    return matrix


def binary_metrics(
    expected: list[bool],
    predicted: list[bool],
) -> dict:
    """Calculate binary classification metrics."""

    if len(expected) != len(predicted):
        raise ValueError("Prediction and label counts differ")

    pairs = list(zip(expected, predicted, strict=True))

    tp = sum(a and p for a, p in pairs)
    tn = sum(not a and not p for a, p in pairs)
    fp = sum(not a and p for a, p in pairs)
    fn = sum(a and not p for a, p in pairs)

    precision = safe_divide(tp, tp + fp)
    recall = safe_divide(tp, tp + fn)

    f1 = safe_divide(
        2 * precision * recall,
        precision + recall,
    )

    return {
        "true_positives": tp,
        "true_negatives": tn,
        "false_positives": fp,
        "false_negatives": fn,
        "precision": precision,
        "recall": recall,
        "f1_score": f1,
        "accuracy": safe_divide(tp + tn, len(pairs)),
    }


def latency_metrics(values: list[float]) -> dict:
    """Summarize measured processing durations."""

    if not values:
        return {}

    return {
        "mean_ms": round(mean(values), 4),
        "median_ms": round(median(values), 4),
        "min_ms": round(min(values), 4),
        "max_ms": round(max(values), 4),
        "p95_ms": round(
            float(np.percentile(values, 95)),
            4,
        ),
        "total_ms": round(sum(values), 4),
    }


def evaluate(
    results: list[ProcessingResult],
    expected: dict[str, dict],
) -> dict:
    """Evaluate predictions against external reference labels."""

    result_ids = [result.claim_id for result in results]

    if len(result_ids) != len(set(result_ids)):
        raise ValueError("Duplicate prediction identifiers")

    if set(result_ids) != set(expected):
        raise ValueError("Prediction identifiers do not match reference labels")

    rows = []

    expected_coverage = []
    predicted_coverage = []

    expected_routes = []
    predicted_routes = []

    expected_fraud = []
    predicted_fraud = []

    total_citations = 0
    invalid_citations = 0
    citation_validation_failures = 0

    required_clause_count = 0
    retrieved_required_clauses = 0

    failure_stages: Counter[str] = Counter()

    for result in results:
        label = expected[result.claim_id]
        decision = result.decision
        store = result.evidence_store

        actual_coverage = label["coverage_decision"]
        actual_route = label["route"]
        actual_risk = label["fraud_risk"]

        coverage = decision.coverage_decision if decision else "failed"

        route = decision.route if decision else "failed"

        risk = decision.fraud_risk if decision else "failed"

        expected_coverage.append(actual_coverage)
        predicted_coverage.append(coverage)

        expected_routes.append(actual_route)
        predicted_routes.append(route)

        # Unknown risk is not a verified negative label.
        if actual_risk != "unknown":
            expected_fraud.append(actual_risk == "high")
            predicted_fraud.append(route == "fraud_review")

        required = set(label.get("required_citations", []))

        cited_clauses = set()
        valid = False

        if decision is not None and store is not None:
            total_citations += len(decision.citations)

            records = {evidence.evidence_id: evidence for evidence in store.evidences}

            for citation in decision.citations:
                evidence = records.get(citation.evidence_id)

                citation_valid = evidence is not None

                if citation_valid and citation.clause_id:
                    citation_valid = (
                        evidence.source_type == "contract"
                        and evidence.attributes.get("clause_id") == citation.clause_id
                    )

                if not citation_valid:
                    invalid_citations += 1

                elif citation.clause_id:
                    cited_clauses.add(citation.clause_id)

            try:
                validate_citations(decision, store)
                valid = True

            except ValueError:
                citation_validation_failures += 1

        required_clause_count += len(required)

        retrieved_required_clauses += len(required & cited_clauses)

        for issue in result.issues:
            failure_stages[issue.stage] += 1

        rows.append(
            {
                "claim_id": result.claim_id,
                "expected_coverage": actual_coverage,
                "predicted_coverage": coverage,
                "coverage_correct": coverage == actual_coverage,
                "expected_route": actual_route,
                "predicted_route": route,
                "route_correct": route == actual_route,
                "expected_risk": actual_risk,
                "predicted_risk": risk,
                "risk_correct": risk == actual_risk,
                "fraud_score": (decision.fraud_score if decision else None),
                "citations_valid": valid,
                "required_clauses_present": (required.issubset(cited_clauses)),
                "missing_clauses": sorted(required - cited_clauses),
                "latency_ms": result.total_time_ms,
            }
        )

    total = len(results)

    route_counts = Counter(predicted_routes)

    return {
        "sample_count": total,
        "coverage_accuracy": safe_divide(
            sum(row["coverage_correct"] for row in rows),
            total,
        ),
        "routing_accuracy": safe_divide(
            sum(row["route_correct"] for row in rows),
            total,
        ),
        "risk_classification_accuracy": safe_divide(
            sum(row["risk_correct"] for row in rows),
            total,
        ),
        "automatic_rate": safe_divide(
            route_counts["automatic"],
            total,
        ),
        "human_review_rate": safe_divide(
            route_counts["human_review"],
            total,
        ),
        "fraud_review_rate": safe_divide(
            route_counts["fraud_review"],
            total,
        ),
        "total_review_rate": safe_divide(
            route_counts["human_review"] + route_counts["fraud_review"],
            total,
        ),
        "failure_rate": safe_divide(
            route_counts["failed"],
            total,
        ),
        "fraud_review_classification": {
            "evaluated_samples": len(expected_fraud),
            **binary_metrics(
                expected_fraud,
                predicted_fraud,
            ),
        },
        "citations": {
            "total": total_citations,
            "invalid": invalid_citations,
            "invalid_rate": safe_divide(
                invalid_citations,
                total_citations,
            ),
            "validation_failures": (citation_validation_failures),
            "required_clause_recall": safe_divide(
                retrieved_required_clauses,
                required_clause_count,
            ),
        },
        "latency": latency_metrics([result.total_time_ms for result in results]),
        "coverage_confusion_matrix": confusion_matrix(
            expected_coverage,
            predicted_coverage,
        ),
        "routing_confusion_matrix": confusion_matrix(
            expected_routes,
            predicted_routes,
        ),
        "issues_by_stage": dict(failure_stages),
        "predictions": rows,
    }
