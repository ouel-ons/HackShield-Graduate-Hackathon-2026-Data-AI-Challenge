"""Run reproducible development-set and robustness evaluations."""

import csv
import json
import platform
from datetime import UTC, datetime
from pathlib import Path
from time import perf_counter

from rich.console import Console
from rich.table import Table

from evaluation.metrics import evaluate
from evaluation.perturbations import run_perturbations
from src.config import EXPECTED_RESULTS_PATH, RESULTS_DIR
from src.ingestion import load_claims, load_json
from src.orchestrator import VeriClaimPipeline

console = Console()


def load_reference_labels() -> dict[str, dict]:
    """Load evaluation-only reference labels."""

    raw = load_json(EXPECTED_RESULTS_PATH)

    if isinstance(raw, list):
        return {item["claim_id"]: item for item in raw}

    if isinstance(raw, dict):
        if "expected_results" in raw:
            raw = raw["expected_results"]

            if isinstance(raw, list):
                return {item["claim_id"]: item for item in raw}

        return raw

    raise ValueError("Unsupported reference label format")


def save_json(path: Path, payload: object) -> None:
    """Persist a JSON evaluation artifact."""

    path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    path.write_text(
        json.dumps(
            payload,
            indent=2,
            ensure_ascii=False,
            allow_nan=False,
        ),
        encoding="utf-8",
    )


def save_predictions(
    path: Path,
    rows: list[dict],
) -> None:
    """Export individual predictions to CSV."""

    if not rows:
        return

    path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    with path.open(
        "w",
        encoding="utf-8",
        newline="",
    ) as file:
        writer = csv.DictWriter(
            file,
            fieldnames=list(rows[0]),
        )

        writer.writeheader()
        writer.writerows(rows)


def display_metrics(report: dict) -> None:
    """Print the evaluation summary."""

    table = Table(title="DeepCore VeriClaim — Evaluation")

    table.add_column("Metric")
    table.add_column("Result", justify="right")

    metrics = {
        "Development samples": report["sample_count"],
        "Coverage accuracy": report["coverage_accuracy"],
        "Routing accuracy": report["routing_accuracy"],
        "Risk classification accuracy": (report["risk_classification_accuracy"]),
        "Automatic rate": report["automatic_rate"],
        "Total review rate": report["total_review_rate"],
        "Failure rate": report["failure_rate"],
        "Fraud-review precision": (report["fraud_review_classification"]["precision"]),
        "Fraud-review recall": (report["fraud_review_classification"]["recall"]),
        "Fraud-review F1": (report["fraud_review_classification"]["f1_score"]),
        "Invalid citation rate": (report["citations"]["invalid_rate"]),
        "Required clause recall": (report["citations"]["required_clause_recall"]),
    }

    for name, value in metrics.items():
        table.add_row(
            name,
            (str(value) if isinstance(value, int) else f"{value:.2%}"),
        )

    for name, value in report["latency"].items():
        table.add_row(name, f"{value:.4f} ms")

    console.print(table)


def display_perturbations(results: list[dict]) -> None:
    """Print robustness-test outcomes."""

    table = Table(title="Robustness evaluation")

    table.add_column("Scenario")
    table.add_column("Actual route")
    table.add_column("Result")

    for result in results:
        table.add_row(
            result["scenario"],
            result["actual_route"],
            ("[green]PASS[/green]" if result["passed"] else "[red]FAIL[/red]"),
        )

    console.print(table)


def main() -> int:
    """Execute the evaluation suite."""

    started = perf_counter()

    initialization_started = perf_counter()
    pipeline = VeriClaimPipeline()

    initialization_ms = (perf_counter() - initialization_started) * 1000

    ingestion_started = perf_counter()
    claims = load_claims()

    ingestion_ms = (perf_counter() - ingestion_started) * 1000

    results = pipeline.process_batch(claims)

    # Reference labels are loaded only after prediction.
    expected = load_reference_labels()

    report = evaluate(results, expected)

    perturbations = run_perturbations(pipeline)

    passed = sum(result["passed"] for result in perturbations)

    report["robustness"] = {
        "total": len(perturbations),
        "passed": passed,
        "failed": len(perturbations) - passed,
        "pass_rate": (passed / len(perturbations) if perturbations else 0.0),
    }

    report["environment"] = {
        "timestamp": datetime.now(UTC).isoformat(),
        "python": platform.python_version(),
        "platform": platform.platform(),
        "processor": platform.machine(),
    }

    report["execution"] = {
        "initialization_ms": initialization_ms,
        "ingestion_ms": ingestion_ms,
        "benchmark_total_ms": (perf_counter() - started) * 1000,
        "external_model_calls": 0,
        "external_api_cost_eur": 0.0,
    }

    report["evaluation_protocol"] = {
        "dataset": "official_synthetic_development_set",
        "independent_test_set": False,
        "reference_labels_used_for_prediction": False,
        "perturbations_derived_from_development_cases": True,
        "fraud_scores_calibrated": False,
        "citation_support_manually_verified": False,
    }

    save_json(
        RESULTS_DIR / "evaluation.json",
        report,
    )

    save_json(
        RESULTS_DIR / "perturbations.json",
        perturbations,
    )

    save_predictions(
        RESULTS_DIR / "predictions.csv",
        report["predictions"],
    )

    display_metrics(report)
    display_perturbations(perturbations)

    console.print(f"\nRobustness tests: {passed}/{len(perturbations)} passed")

    console.print(f"Evaluation artifacts saved to {RESULTS_DIR}")

    return 0 if passed == len(perturbations) else 1


if __name__ == "__main__":
    raise SystemExit(main())
