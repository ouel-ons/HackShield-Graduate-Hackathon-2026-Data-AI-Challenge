"""REST API for the DeepCore VeriClaim pipeline."""

from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel, Field

from src.ingestion import load_claims
from src.orchestrator import VeriClaimPipeline


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize shared application resources."""

    app.state.pipeline = VeriClaimPipeline()
    app.state.claims = {item.claim.claim_id: item for item in load_claims()}

    yield


app = FastAPI(
    title="DeepCore VeriClaim API",
    description=(
        "Evidence-grounded automobile insurance "
        "claim processing and fraud-risk assessment."
    ),
    version="1.0.0",
    lifespan=lifespan,
)


class BatchRequest(BaseModel):
    """Select claims for batch processing."""

    claim_ids: list[str] = Field(
        default_factory=list,
        max_length=100,
    )


@app.get("/")
def root():
    """Return API information."""

    return {
        "name": "DeepCore VeriClaim",
        "version": "1.0.0",
        "documentation": "/docs",
    }


@app.get("/health")
def health(request: Request):
    """Check pipeline availability."""

    return {
        "status": "healthy",
        "pipeline_ready": hasattr(
            request.app.state,
            "pipeline",
        ),
        "claims_available": len(request.app.state.claims),
    }


@app.get("/claims")
def list_claims(request: Request):
    """List available synthetic claims."""

    return [
        {
            "claim_id": item.claim.claim_id,
            "policy_id": item.claim.policy_id,
            "incident_type": item.claim.incident.type,
            "incident_date": (item.claim.incident.date.isoformat()),
            "estimated_amount_eur": (item.claim.estimated_amount_eur),
            "attachments": len(item.claim.attachments),
        }
        for item in request.app.state.claims.values()
    ]


@app.get("/claims/{claim_id}")
def get_claim(claim_id: str, request: Request):
    """Return a specific claim."""

    item = request.app.state.claims.get(claim_id)

    if item is None:
        raise HTTPException(
            status_code=404,
            detail="Claim not found",
        )

    payload = item.claim.model_dump(mode="json")

    # Do not expose local filesystem paths.
    for attachment in payload["attachments"]:
        attachment["path"] = attachment["path"].rsplit("/", 1)[-1]

    return payload


@app.post("/claims/{claim_id}/analyze")
def analyze_claim(claim_id: str, request: Request):
    """Run the complete pipeline for one claim."""

    item = request.app.state.claims.get(claim_id)

    if item is None:
        raise HTTPException(
            status_code=404,
            detail="Claim not found",
        )

    result = request.app.state.pipeline.process(item)

    return result.to_dict()


@app.post("/analyze/batch")
def analyze_batch(body: BatchRequest, request: Request):
    """Process selected claims or all available claims."""

    registry = request.app.state.claims

    claim_ids = list(dict.fromkeys(body.claim_ids or list(registry)))

    unknown = [claim_id for claim_id in claim_ids if claim_id not in registry]

    if unknown:
        raise HTTPException(
            status_code=404,
            detail={
                "message": "Unknown claim identifiers",
                "claim_ids": unknown,
            },
        )

    results = request.app.state.pipeline.process_batch(
        [registry[claim_id] for claim_id in claim_ids]
    )

    return {
        "total": len(results),
        "completed": sum(item.status == "completed" for item in results),
        "needs_human_review": sum(
            item.status == "needs_human_review" for item in results
        ),
        "failed": sum(item.status == "failed" for item in results),
        "results": [item.to_dict() for item in results],
    }
