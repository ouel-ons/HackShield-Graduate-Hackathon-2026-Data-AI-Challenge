"""Command-line interface for DeepCore VeriClaim."""

import argparse
import json
import sys
from pathlib import Path

from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from src.config import (
    CLAIMS_PATH,
    POLICIES_PATH,
    RESULTS_DIR,
)
from src.ingestion import IngestionError, load_claims
from src.orchestrator import (
    ProcessingResult,
    VeriClaimPipeline,
)

console = Console()
error_console = Console(stderr=True)


def parse_args() -> argparse.Namespace:
    """Parse command-line arguments."""

    parser = argparse.ArgumentParser(
        prog="vericlaim",
        description=("DeepCore VeriClaim — automobile insurance claim analysis"),
    )

    parser.add_argument(
        "--claims",
        type=Path,
        default=CLAIMS_PATH,
        help="Path to claim JSON file",
    )

    parser.add_argument(
        "--policies",
        type=Path,
        default=POLICIES_PATH,
        help="Path to policy registry",
    )

    parser.add_argument(
        "--claim-id",
        type=str,
        help="Process only the specified claim",
    )

    parser.add_argument(
        "--output",
        type=Path,
        default=RESULTS_DIR / "decisions.json",
        help="Output JSON file",
    )

    parser.add_argument(
        "--json",
        action="store_true",
        help="Print JSON instead of formatted output",
    )

    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Display detailed claim analysis",
    )

    parser.add_argument(
        "--no-save",
        action="store_true",
        help="Do not write results to disk",
    )

    return parser.parse_args()


def display_summary(
    results: list[ProcessingResult],
) -> None:
    """Display a formatted decision summary."""

    console.print(
        Panel(
            "[bold cyan]DEEPCORE VERICLAIM[/bold cyan]\n"
            "Evidence-grounded insurance claim analysis",
            border_style="cyan",
        )
    )

    table = Table(title="Claim Processing Results")

    table.add_column("Claim ID", style="cyan")
    table.add_column("Decision")
    table.add_column("Route")
    table.add_column("Risk")
    table.add_column("Score", justify="right")
    table.add_column("Eligible EUR", justify="right")
    table.add_column("Time (ms)", justify="right")

    for result in results:
        decision = result.decision

        if decision is None:
            table.add_row(
                result.claim_id,
                "[red]FAILED[/red]",
                "manual review",
                "-",
                "-",
                "-",
                f"{result.total_time_ms:.2f}",
            )
            continue

        coverage_colors = {
            "covered": "green",
            "not_covered": "red",
            "undetermined": "yellow",
        }

        risk_colors = {
            "low": "green",
            "medium": "yellow",
            "high": "red",
            "unknown": "yellow",
        }

        coverage_color = coverage_colors[decision.coverage_decision]

        risk_color = risk_colors[decision.fraud_risk]

        amount = (
            f"{decision.eligible_amount_eur:,.2f}"
            if decision.eligible_amount_eur is not None
            else "-"
        )

        table.add_row(
            result.claim_id,
            (f"[{coverage_color}]{decision.coverage_decision}[/{coverage_color}]"),
            decision.route,
            (f"[{risk_color}]{decision.fraud_risk}[/{risk_color}]"),
            f"{decision.fraud_score:.2f}",
            amount,
            f"{result.total_time_ms:.2f}",
        )

    console.print(table)

    completed = sum(result.status == "completed" for result in results)

    review = sum(result.status == "needs_human_review" for result in results)

    failed = sum(result.status == "failed" for result in results)

    console.print(
        f"\nClaims: {len(results)} | "
        f"[green]Automatic: {completed}[/green] | "
        f"[yellow]Review: {review}[/yellow] | "
        f"[red]Failed: {failed}[/red]"
    )


def display_details(
    result: ProcessingResult,
) -> None:
    """Display detailed evidence and decision information."""

    console.rule(result.claim_id)

    decision = result.decision
    store = result.evidence_store

    if decision is not None:
        console.print("[bold]Explanation[/bold]")

        console.print(
            decision.explanation,
            markup=False,
        )

        console.print("\n[bold]Citations[/bold]")

        for citation in decision.citations:
            console.print(
                f"  {citation.evidence_id}: {citation.explanation}",
                markup=False,
            )

    if store is not None:
        console.print(f"\nEvidence records: {len(store.evidences)}")

        console.print(f"Consistency: {store.consistency.status}")

        for signal in store.fraud.signals:
            console.print(
                f"  Risk signal: {signal}",
                markup=False,
            )

        for issue in store.consistency.issues:
            console.print(
                f"  Consistency issue: {issue}",
                markup=False,
            )

    if result.issues:
        console.print("\n[bold]Processing issues[/bold]")

        for issue in result.issues:
            console.print(
                f"  [{issue.stage}] {issue.code}: {issue.message}",
                markup=False,
            )

    console.print("\n[bold]Stage timings[/bold]")

    for stage, duration in result.timings_ms.items():
        console.print(f"  {stage}: {duration:.3f} ms")


def main() -> int:
    """Execute the complete claim-processing pipeline."""

    args = parse_args()

    try:
        claims = load_claims(
            claims_path=args.claims,
            policies_path=args.policies,
        )

        if args.claim_id:
            claims = [
                result for result in claims if result.claim.claim_id == args.claim_id
            ]

        if not claims:
            error_console.print(
                "No matching claims found.",
                style="red",
            )
            return 1

        pipeline = VeriClaimPipeline()

        results = pipeline.process_batch(claims)

        payload = [result.to_dict() for result in results]

        serialized = json.dumps(
            payload,
            indent=2,
            ensure_ascii=False,
            allow_nan=False,
        )

        if not args.no_save:
            args.output.parent.mkdir(
                parents=True,
                exist_ok=True,
            )

            args.output.write_text(
                serialized,
                encoding="utf-8",
            )

        if args.json:
            print(serialized)

        else:
            display_summary(results)

            if args.verbose:
                for result in results:
                    display_details(result)

            if not args.no_save:
                console.print(
                    f"\nResults saved to {args.output}",
                    markup=False,
                )

        return 1 if any(result.status == "failed" for result in results) else 0

    except (
        IngestionError,
        OSError,
        ValueError,
        KeyError,
    ) as exc:
        error_console.print(
            f"Processing error: {exc}",
            style="red",
            markup=False,
        )

        return 1


if __name__ == "__main__":
    sys.exit(main())
