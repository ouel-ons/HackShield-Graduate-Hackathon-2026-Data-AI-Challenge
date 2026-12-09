"""Deterministic orchestration of the VeriClaim processing pipeline."""

from dataclasses import asdict, dataclass, field
from pathlib import Path
from time import perf_counter
from typing import Any

from src.agents.document import DocumentAgent
from src.agents.form import FormAgent
from src.agents.vision import VisionAgent
from src.decision.arbiter import BlindArbiter
from src.decision.auditor import ConsistencyAuditor
from src.evidence import EvidenceManager, validate_citations
from src.fraud.scorer import FraudScorer
from src.fraud.signals import FraudSignalDetector
from src.ingestion import IngestionResult
from src.models import Decision, EvidenceStore
from src.retrieval.reasoner import ContractReasoner


@dataclass
class ProcessingIssue:
    """An observable issue encountered during claim processing."""

    stage: str
    code: str
    message: str
    source: str | None = None


@dataclass
class ProcessingResult:
    """Complete structured result of a claim investigation."""

    claim_id: str
    status: str
    evidence_store: EvidenceStore | None = None
    decision: Decision | None = None

    issues: list[ProcessingIssue] = field(default_factory=list)

    timings_ms: dict[str, float] = field(default_factory=dict)

    total_time_ms: float = 0.0

    fraud_trace: list[dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        """Convert the processing result into JSON-compatible data."""

        return {
            "claim_id": self.claim_id,
            "status": self.status,
            "evidence_store": (
                self.evidence_store.model_dump(
                    mode="json",
                    exclude_none=True,
                )
                if self.evidence_store is not None
                else None
            ),
            "decision": (
                self.decision.model_dump(mode="json")
                if self.decision is not None
                else None
            ),
            "fraud_trace": self.fraud_trace,
            "issues": [asdict(issue) for issue in self.issues],
            "timings_ms": self.timings_ms,
            "total_time_ms": self.total_time_ms,
        }


class VeriClaimPipeline:
    """Coordinate specialists and enforce the evidence boundary."""

    def __init__(
        self,
        vision_agent: VisionAgent | None = None,
        reasoner: ContractReasoner | None = None,
    ) -> None:
        self.form_agent = FormAgent()
        self.document_agent = DocumentAgent()

        self.vision_agent = vision_agent if vision_agent is not None else VisionAgent()

        self.reasoner = reasoner if reasoner is not None else ContractReasoner()

        self.fraud_scorer = FraudScorer()
        self.fraud_detector = FraudSignalDetector()
        self.auditor = ConsistencyAuditor()
        self.arbiter = BlindArbiter()

    def process(
        self,
        ingestion: IngestionResult,
    ) -> ProcessingResult:
        """Process one claim through the complete pipeline."""

        pipeline_started = perf_counter()

        claim = ingestion.claim
        policy = ingestion.policy

        manager = EvidenceManager(claim.claim_id)

        result = ProcessingResult(
            claim_id=claim.claim_id,
            status="processing",
        )

        stage = "initialization"

        def record_time(
            name: str,
            started: float,
        ) -> None:
            """Record elapsed processing time in milliseconds."""

            elapsed = (perf_counter() - started) * 1000

            previous = result.timings_ms.get(
                name,
                0.0,
            )

            result.timings_ms[name] = round(
                previous + elapsed,
                4,
            )

        def add_issue(
            stage: str,
            code: str,
            message: str,
            source: str | None = None,
        ) -> None:
            """Record a structured processing issue."""

            result.issues.append(
                ProcessingIssue(
                    stage=stage,
                    code=code,
                    message=message,
                    source=source,
                )
            )

        try:
            # ==========================================
            # STAGE 1: INGESTION ISSUES
            # ==========================================

            stage = "ingestion"
            started = perf_counter()

            for issue in ingestion.issues:
                add_issue(
                    stage="ingestion",
                    code=issue.code,
                    message=issue.message,
                    source=issue.source,
                )

            record_time(stage, started)

            # ==========================================
            # STAGE 2: FORM EXTRACTION
            # ==========================================

            stage = "form"
            started = perf_counter()

            try:
                form_evidences = self.form_agent.extract(claim)

                manager.extend(form_evidences)

            finally:
                record_time(stage, started)

            # ==========================================
            # STAGE 3: MULTIMODAL EXTRACTION
            # ==========================================

            stage = "attachments"
            attachments_started = perf_counter()

            for attachment in claim.attachments:
                path = Path(attachment.path)

                agent_stage = f"agent_{attachment.type}"

                agent_started = perf_counter()

                try:
                    if attachment.type == "pdf":
                        evidences = self.document_agent.extract(path)

                    elif attachment.type == "image":
                        evidences = self.vision_agent.extract(path)

                    else:
                        add_issue(
                            stage=agent_stage,
                            code="unsupported_modality",
                            message=(f"Unsupported attachment type: {attachment.type}"),
                            source=path.name,
                        )

                        continue

                    manager.extend(evidences)

                except Exception as exc:  # noqa: BLE001
                    add_issue(
                        stage=agent_stage,
                        code="extraction_failed",
                        message=str(exc),
                        source=path.name,
                    )

                finally:
                    record_time(
                        agent_stage,
                        agent_started,
                    )

            record_time(
                stage,
                attachments_started,
            )

            # ==========================================
            # STAGE 4: CONTRACT RETRIEVAL
            # ==========================================

            stage = "contract"
            started = perf_counter()

            try:
                contract_evidences = self.reasoner.analyze(
                    claim,
                    policy,
                )

                manager.extend(contract_evidences)

            except Exception as exc:  # noqa: BLE001
                add_issue(
                    stage=stage,
                    code="contract_failed",
                    message=str(exc),
                )

            finally:
                record_time(stage, started)

            # ==========================================
            # STAGE 5: FRAUD ASSESSMENT
            # ==========================================

            stage = "fraud"
            started = perf_counter()

            try:
                evidences = manager.all()

                fraud, additional_evidences = self.fraud_scorer.assess(evidences)

                manager.extend(additional_evidences)

                # Preserve structured fraud signals.
                signals = self.fraud_detector.detect(evidences)

                valid_ids = {evidence.evidence_id for evidence in manager.all()}

                for signal in signals:
                    if not signal.evidence_ids:
                        raise ValueError(f"Fraud signal has no evidence: {signal.code}")

                    if not set(signal.evidence_ids).issubset(valid_ids):
                        raise ValueError(
                            f"Invalid fraud evidence reference: {signal.code}"
                        )

                result.fraud_trace = [
                    {
                        "code": signal.code,
                        "description": signal.description,
                        "weight": signal.weight,
                        "evidence_ids": list(signal.evidence_ids),
                    }
                    for signal in signals
                ]

            finally:
                record_time(stage, started)

            # ==========================================
            # STAGE 6: CONSISTENCY AUDIT
            # ==========================================

            stage = "consistency"
            started = perf_counter()

            try:
                ingestion_issues = [
                    issue.message
                    for issue in result.issues
                    if issue.stage == "ingestion"
                ]

                extraction_issues = [
                    issue.message
                    for issue in result.issues
                    if issue.stage != "ingestion"
                ]

                consistency = self.auditor.audit(
                    manager.all(),
                    ingestion_issues=ingestion_issues,
                    extraction_issues=extraction_issues,
                )

            finally:
                record_time(stage, started)

            # ==========================================
            # STAGE 7: VALIDATED EVIDENCE STORE
            # ==========================================

            stage = "evidence_store"
            started = perf_counter()

            try:
                store = manager.build(
                    fraud=fraud,
                    consistency=consistency,
                )

                result.evidence_store = store

            finally:
                record_time(stage, started)

            # ==========================================
            # STAGE 8: BLIND ARBITRATION
            # ==========================================

            stage = "arbiter"
            started = perf_counter()

            try:
                # The arbiter receives only the validated
                # EvidenceStore, never the raw claim,
                # policy object or attachment paths.
                decision = self.arbiter.decide(store)

            finally:
                record_time(stage, started)

            # ==========================================
            # STAGE 9: CITATION VALIDATION
            # ==========================================

            stage = "citations"
            started = perf_counter()

            try:
                validate_citations(
                    decision,
                    store,
                )

            finally:
                record_time(stage, started)

            # Publish the decision only after validation.
            result.decision = decision

            # ==========================================
            # STAGE 10: FINAL STATUS
            # ==========================================

            if decision.needs_human_review:
                result.status = "needs_human_review"

            else:
                result.status = "completed"

        except Exception as exc:  # noqa: BLE001
            code = "citation_invalid" if stage == "citations" else "processing_failed"

            add_issue(
                stage=stage,
                code=code,
                message=str(exc),
            )

            result.status = "failed"
            result.decision = None

        finally:
            result.total_time_ms = round(
                (perf_counter() - pipeline_started) * 1000,
                4,
            )

        return result

    def process_batch(
        self,
        ingestions: list[IngestionResult],
    ) -> list[ProcessingResult]:
        """Process multiple claims independently."""

        return [self.process(ingestion) for ingestion in ingestions]
