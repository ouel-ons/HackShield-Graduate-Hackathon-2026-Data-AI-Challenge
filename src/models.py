"""Validated data models for the DeepCore VeriClaim pipeline."""

from datetime import date
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


# ============================================================
# TYPE DEFINITIONS
# ============================================================

SourceType = Literal["form", "image", "pdf", "audio", "contract"]

ConsistencyStatus = Literal[
    "consistent",
    "ambiguous",
    "inconsistent",
]

CoverageDecision = Literal[
    "covered",
    "not_covered",
    "undetermined",
]

DecisionRoute = Literal[
    "automatic",
    "human_review",
    "fraud_review",
]

FraudRisk = Literal["low", "medium", "high", "unknown"]


# ============================================================
# BASE MODEL
# ============================================================


class VeriClaimModel(BaseModel):
    """Common validation configuration."""

    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True,
        validate_assignment=True,
        allow_inf_nan=False,
    )


# ============================================================
# INPUT MODELS
# ============================================================


class Incident(VeriClaimModel):
    """Incident declared by the policyholder."""

    date: date
    type: str = Field(min_length=1)
    description: str = Field(min_length=1)
    location: str | None = None


class Attachment(VeriClaimModel):
    """Reference to a supporting document."""

    type: Literal["image", "pdf", "audio"]
    path: str = Field(min_length=1)


class Claim(VeriClaimModel):
    """Normalized automobile insurance claim."""

    claim_id: str = Field(min_length=1)
    policy_id: str = Field(min_length=1)
    domain: Literal["auto"] = "auto"

    incident: Incident

    estimated_amount_eur: float = Field(ge=0)

    attachments: list[Attachment] = Field(default_factory=list)

    reported_by: str | None = None


class Policy(VeriClaimModel):
    """Insurance policy and coverage conditions."""

    policy_id: str = Field(min_length=1)
    product: str = Field(min_length=1)

    effective_from: date
    effective_to: date

    coverage: list[str]

    deductible_eur: float = Field(ge=0)

    @model_validator(mode="after")
    def validate_dates(self) -> "Policy":
        """Reject reversed coverage periods."""

        if self.effective_to < self.effective_from:
            raise ValueError("Policy end date precedes its start date")

        return self


# ============================================================
# EVIDENCE MODELS
# ============================================================


class Evidence(VeriClaimModel):
    """One traceable observation extracted from a source."""

    evidence_id: str = Field(pattern=r"^ev-[a-z0-9-]+$")

    source_type: SourceType
    source_ref: str | None = None

    claim: str = Field(min_length=1)

    confidence: float = Field(ge=0, le=1)

    attributes: dict[str, Any] = Field(default_factory=dict)


class FraudAssessment(VeriClaimModel):
    """Explainable fraud-risk assessment."""

    score: float = Field(ge=0, le=1)

    signals: list[str] = Field(default_factory=list)


class ConsistencyAssessment(VeriClaimModel):
    """Consistency between extracted observations."""

    status: ConsistencyStatus

    issues: list[str] = Field(default_factory=list)


class EvidenceStore(VeriClaimModel):
    """Central validated evidence container."""

    claim_id: str = Field(min_length=1)

    domain: Literal["auto"] = "auto"

    evidences: list[Evidence] = Field(default_factory=list)

    fraud: FraudAssessment

    consistency: ConsistencyAssessment

    @model_validator(mode="after")
    def validate_unique_ids(self) -> "EvidenceStore":
        """Reject duplicate evidence identifiers."""

        ids = [evidence.evidence_id for evidence in self.evidences]

        if len(ids) != len(set(ids)):
            raise ValueError("Duplicate evidence identifiers")

        return self


# ============================================================
# DECISION MODELS
# ============================================================


class Citation(VeriClaimModel):
    """Reference supporting a decision."""

    evidence_id: str = Field(pattern=r"^ev-[a-z0-9-]+$")

    clause_id: str | None = Field(
        default=None,
        pattern=r"^C-[0-9]+$",
    )

    explanation: str = Field(min_length=1)


class Decision(VeriClaimModel):
    """Final recommendation produced by the blind arbiter."""

    claim_id: str = Field(min_length=1)

    coverage_decision: CoverageDecision

    route: DecisionRoute

    fraud_score: float = Field(ge=0, le=1)

    fraud_risk: FraudRisk

    fraud_signals: list[str] = Field(default_factory=list)

    eligible_amount_eur: float | None = Field(
        default=None,
        ge=0,
    )

    citations: list[Citation] = Field(min_length=1)

    confidence: float = Field(ge=0, le=1)

    needs_human_review: bool

    explanation: str = Field(min_length=1)

    @model_validator(mode="after")
    def validate_decision(self) -> "Decision":
        """Reject contradictory decision outputs."""

        review_required = self.route != "automatic"

        if self.needs_human_review != review_required:
            raise ValueError("Review flag contradicts decision route")

        if self.coverage_decision == "undetermined" and not review_required:
            raise ValueError("Undetermined claims require human review")

        if self.coverage_decision != "covered" and self.eligible_amount_eur is not None:
            raise ValueError("Compensation requires confirmed coverage")

        if self.eligible_amount_eur is not None and review_required:
            raise ValueError("Do not authorize compensation during review")

        return self
