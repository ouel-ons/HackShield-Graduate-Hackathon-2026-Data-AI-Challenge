"""Claim loading, normalization and attachment validation."""

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from pydantic import ValidationError

from src.config import (
    CLAIMS_PATH,
    DATA_DIR,
    MAX_ATTACHMENT_SIZE,
    MAX_JSON_SIZE,
    POLICIES_PATH,
    SUPPORTED_AUDIO,
    SUPPORTED_DOCUMENTS,
    SUPPORTED_IMAGES,
)
from src.models import Attachment, Claim, Policy


class IngestionError(ValueError):
    """Invalid or unreadable claim input."""


@dataclass
class IngestionIssue:
    """A recoverable problem discovered during ingestion."""

    code: str
    message: str
    source: str | None = None


@dataclass
class IngestionResult:
    """Validated claim and associated policy."""

    claim: Claim
    policy: Policy | None
    issues: list[IngestionIssue] = field(default_factory=list)


def load_json(path: Path) -> Any:
    """Read a bounded JSON file."""

    try:
        if path.stat().st_size > MAX_JSON_SIZE:
            raise IngestionError(f"JSON file too large: {path}")

        return json.loads(path.read_text(encoding="utf-8"))

    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise IngestionError(f"Cannot read JSON file: {path}: {exc}") from exc


def classify_attachment(path: str) -> str:
    """Determine attachment modality from its extension."""

    extension = Path(path).suffix.lower()

    if extension in SUPPORTED_IMAGES:
        return "image"

    if extension in SUPPORTED_DOCUMENTS:
        return "pdf"

    if extension in SUPPORTED_AUDIO:
        return "audio"

    raise IngestionError(f"Unsupported attachment format: {extension}")


def resolve_attachment(
    path: str,
    base_dir: Path,
    allowed_root: Path = DATA_DIR,
) -> Path:
    """Resolve an attachment without allowing directory escape."""

    resolved = (base_dir / path).resolve()
    root = allowed_root.resolve()

    if not resolved.is_relative_to(root):
        raise IngestionError(f"Attachment outside allowed directory: {path}")

    return resolved


def normalize_attachments(
    attachments: list[Any],
    base_dir: Path,
    issues: list[IngestionIssue],
    allowed_root: Path = DATA_DIR,
) -> list[Attachment]:
    """Normalize and validate attachment references."""

    normalized: list[Attachment] = []

    for item in attachments:
        source = str(item)

        try:
            if isinstance(item, str):
                raw_path = item
                declared_type = None

            elif isinstance(item, dict):
                raw_path = item.get("path")
                declared_type = item.get("type")

            else:
                raise IngestionError("Invalid attachment representation")

            if not isinstance(raw_path, str) or not raw_path.strip():
                raise IngestionError("Missing attachment path")

            source = raw_path
            actual_type = classify_attachment(raw_path)

            if declared_type is not None and declared_type != actual_type:
                raise IngestionError(
                    "Declared attachment type does not match extension"
                )

            resolved = resolve_attachment(
                raw_path,
                base_dir,
                allowed_root,
            )

            if not resolved.is_file():
                issues.append(
                    IngestionIssue(
                        code="missing_attachment",
                        message="Attachment does not exist",
                        source=raw_path,
                    )
                )
                continue

            size = resolved.stat().st_size

            if size == 0:
                issues.append(
                    IngestionIssue(
                        code="empty_attachment",
                        message="Attachment is empty",
                        source=raw_path,
                    )
                )
                continue

            if size > MAX_ATTACHMENT_SIZE:
                issues.append(
                    IngestionIssue(
                        code="attachment_too_large",
                        message="Attachment exceeds size limit",
                        source=raw_path,
                    )
                )
                continue

            attachment = Attachment.model_validate(
                {
                    "type": actual_type,
                    "path": str(resolved),
                }
            )

            if attachment not in normalized:
                normalized.append(attachment)

        except (
            IngestionError,
            ValidationError,
            OSError,
            ValueError,
            RuntimeError,
        ) as exc:
            issues.append(
                IngestionIssue(
                    code="invalid_attachment",
                    message=str(exc),
                    source=source,
                )
            )

    return normalized


def normalize_claim(
    raw: dict[str, Any],
    base_dir: Path,
    allowed_root: Path = DATA_DIR,
) -> tuple[Claim, list[IngestionIssue]]:
    """Normalize both official claim representations."""

    issues: list[IngestionIssue] = []

    if not isinstance(raw, dict):
        raise IngestionError("Claim must be a JSON object")

    incident = raw.get("incident")

    if not isinstance(incident, dict):
        raise IngestionError("Missing or invalid incident object")

    incident = incident.copy()

    amount = raw.get(
        "estimated_amount_eur",
        incident.pop("estimated_amount_eur", None),
    )

    policy_id = raw.get("policy_id")
    embedded_policy = raw.get("policy")

    if policy_id is None and isinstance(embedded_policy, dict):
        policy_id = embedded_policy.get("policy_id")

    if not incident.get("type"):
        incident["type"] = "unknown"

        issues.append(
            IngestionIssue(
                code="missing_incident_type",
                message="Incident type was not explicitly declared",
            )
        )

    attachments = raw.get("attachments", [])

    if not isinstance(attachments, list):
        raise IngestionError("Attachments must be a list")

    normalized_attachments = normalize_attachments(
        attachments,
        base_dir,
        issues,
        allowed_root,
    )

    try:
        claim = Claim.model_validate(
            {
                "claim_id": raw.get("claim_id"),
                "policy_id": policy_id,
                "domain": raw.get("domain", "auto"),
                "incident": incident,
                "estimated_amount_eur": amount,
                "attachments": normalized_attachments,
                "reported_by": raw.get("reported_by"),
            }
        )

    except ValidationError as exc:
        raise IngestionError(f"Invalid claim: {exc}") from exc

    return claim, issues


def load_policies(
    path: Path = POLICIES_PATH,
) -> dict[str, Policy]:
    """Load and validate the policy registry."""

    raw = load_json(path)

    if not isinstance(raw, list):
        raise IngestionError("Policies must be a JSON array")

    policies: dict[str, Policy] = {}

    for item in raw:
        try:
            policy = Policy.model_validate(item)

        except ValidationError as exc:
            raise IngestionError(f"Invalid policy: {exc}") from exc

        if policy.policy_id in policies:
            raise IngestionError(f"Duplicate policy: {policy.policy_id}")

        policies[policy.policy_id] = policy

    return policies


def ingest_claim(
    raw: dict[str, Any],
    policies: dict[str, Policy],
    base_dir: Path,
    allowed_root: Path = DATA_DIR,
) -> IngestionResult:
    """Validate a claim and resolve its insurance policy."""

    claim, issues = normalize_claim(
        raw,
        base_dir,
        allowed_root,
    )

    policy = policies.get(claim.policy_id)

    if policy is None:
        issues.append(
            IngestionIssue(
                code="missing_policy",
                message=f"Policy not found: {claim.policy_id}",
            )
        )

    if not claim.attachments:
        issues.append(
            IngestionIssue(
                code="missing_evidence",
                message="No valid supporting attachments",
            )
        )

    return IngestionResult(
        claim=claim,
        policy=policy,
        issues=issues,
    )


def load_claims(
    claims_path: Path = CLAIMS_PATH,
    policies_path: Path = POLICIES_PATH,
    allowed_root: Path = DATA_DIR,
) -> list[IngestionResult]:
    """Load a single claim or a collection of claims."""

    raw = load_json(claims_path)
    policies = load_policies(policies_path)

    if isinstance(raw, dict):
        raw = [raw]

    if not isinstance(raw, list):
        raise IngestionError("Claims must be a JSON object or array")

    results: list[IngestionResult] = []
    seen: set[str] = set()

    for item in raw:
        result = ingest_claim(
            item,
            policies,
            claims_path.parent,
            allowed_root,
        )

        claim_id = result.claim.claim_id

        if claim_id in seen:
            raise IngestionError(f"Duplicate claim: {claim_id}")

        seen.add(claim_id)
        results.append(result)

    return results
