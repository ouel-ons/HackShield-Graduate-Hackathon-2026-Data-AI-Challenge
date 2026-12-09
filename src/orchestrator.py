"""End-to-end VeriClaim processing pipeline."""

from dataclasses import asdict, dataclass, field
from pathlib import Path
from time import perf_counter

from src.agents.document import DocumentAgent
from src.agents.form import FormAgent
from src.agents.vision import VisionAgent
from src.decision.arbiter import BlindArbiter
from src.decision.auditor import ConsistencyAuditor
from src.evidence import EvidenceManager, validate_citations
from src.fraud.scorer import FraudScorer
from src.ingestion import IngestionResult
from src.models import Decision, EvidenceStore
from src.retrieval.reasoner import ContractReasoner


@dataclass
class ProcessingIssue:
    """Observable pipeline failure."""

    stage: str
    code: str
    message: str
    source: str | None = None


@dataclass
class ProcessingResult:
    """Complete output of a claim-processing operation."""

    claim_id: str
    status: str
    evidence_store: EvidenceStore | None = None
    decision: Decision | None = None
    issues: list[ProcessingIssue] = field(default_factory=list)
    timings_ms: dict[str, float] = field(default_factory=dict)
    total_time_ms: float = 0.0

    def to_dict(self) -> dict:
        """Return a JSON-compatible processing result."""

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
            "issues": [asdict(issue) for issue in self.issues],
            "timings_ms": self.timings_ms,
            "total_time_ms": self.total_time_ms,
        }


class VeriClaimPipeline:
    """Deterministic orchestration of specialized agents."""

    def __init__(
        self,
        vision_agent: VisionAgent | None = None,
        reasoner: ContractReasoner | None = None,
    ) -> None:
        self.form_agent = FormAgent()
        self.document_agent = DocumentAgent()
        self.vision_agent = vision_agent or VisionAgent()
        self.reasoner = reasoner or ContractReasoner()
        self.fraud_scorer = FraudScorer()
        self.auditor = ConsistencyAuditor()
        self.arbiter = BlindArbiter()

    def process(
        self,
        ingestion: IngestionResult,
    ) -> ProcessingResult:
        """Process one validated claim."""

        started = perf_counter()

        claim = ingestion.claim
        policy = ingestion.policy

        result = ProcessingResult(
            claim_id=claim.claim_id,
            status="processing",
        )

        manager = EvidenceManager(claim.claim_id)

        def record_time(
            stage: str,
            start: float,
        ) -> None:
            elapsed = (perf_counter() - start) * 1000

            result.timings_ms[stage] = round(
                result.timings_ms.get(stage, 0.0) + elapsed,
                3,
            )

        def add_issue(
            stage: str,
            code: str,
            message: str,
            source: str | None = None,
        ) -> None:
            result.issues.append(
                ProcessingIssue(
                    stage=stage,
                    code=code,
                    message=message,
                    source=source,
                )
            )

        for issue in ingestion.issues:
            add_issue(
                "ingestion",
                issue.code,
                issue.message,
                issue.source,
            )

        try:
            # 1. Form extraction
            stage = "form"
            start = perf_counter()

            manager.extend(self.form_agent.extract(claim))

            record_time(stage, start)

            # 2. Specialized attachment extraction
            stage = "attachments"
            start = perf_counter()

            for attachment in claim.attachments:
                path = Path(attachment.path)

                agent_stage = f"agent_{attachment.type}"

                agent_start = perf_counter()

                try:
                    if attachment.type == "pdf":
                        extracted = self.document_agent.extract(path)

                    elif attachment.type == "image":
                        extracted = self.vision_agent.extract(path)

                    else:
                        add_issue(
                            agent_stage,
                            "unsupported_modality",
                            "No agent configured for this modality",
                            path.name,
                        )
                        continue

                    manager.extend(extracted)

                except Exception as exc:  # noqa: BLE001
                    add_issue(
                        agent_stage,
                        "extraction_failed",
                        str(exc),
                        path.name,
                    )

                finally:
                    record_time(
                        agent_stage,
                        agent_start,
                    )

            record_time(stage, start)

            # 3. Contract retrieval and policy extraction
            stage = "contract"
            start = perf_counter()

            try:
                manager.extend(
                    self.reasoner.analyze(
                        claim,
                        policy,
                    )
                )

            except Exception as exc:  # noqa: BLE001
                add_issue(
                    stage,
                    "contract_failed",
                    str(exc),
                )

            record_time(stage, start)

            # 4. Fraud assessment
            stage = "fraud"
            start = perf_counter()

            fraud, additional = self.fraud_scorer.assess(manager.all())

            manager.extend(additional)

            record_time(stage, start)

            # 5. Consistency auditing
            stage = "consistency"
            start = perf_counter()

            consistency = self.auditor.audit(
                manager.all(),
                ingestion_issues=[issue.message for issue in ingestion.issues],
                extraction_issues=[
                    issue.message
                    for issue in result.issues
                    if issue.stage != "ingestion"
                ],
            )

            record_time(stage, start)

            # 6. Validated EvidenceStore
            stage = "evidence_store"
            start = perf_counter()

            store = manager.build(
                fraud=fraud,
                consistency=consistency,
            )

            result.evidence_store = store

            record_time(stage, start)

            # 7. Blind arbiter
            stage = "arbiter"
            start = perf_counter()

            decision = self.arbiter.decide(store)

            record_time(stage, start)

            # 8. Final citation validation
            stage = "citations"
            start = perf_counter()

            validate_citations(
                decision,
                store,
            )

            result.decision = decision

            record_time(stage, start)

            result.status = (
                "needs_human_review" if decision.needs_human_review else "completed"
            )

        except Exception as exc:  # noqa: BLE001
            add_issue(
                stage,
                ("citation_invalid" if stage == "citations" else "processing_failed"),
                str(exc),
            )

            result.status = "failed"
            result.decision = None

        finally:
            result.total_time_ms = round(
                (perf_counter() - started) * 1000,
                3,
            )

        return result

    def process_batch(
        self,
        claims: list[IngestionResult],
    ) -> list[ProcessingResult]:
        """Process claims independently."""

        return [self.process(claim) for claim in claims]
