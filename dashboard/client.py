"""HTTP client for the VeriClaim backend."""

from typing import Any

import requests


class APIError(RuntimeError):
    """Backend communication failure."""


class VeriClaimClient:
    """Communicate with the local FastAPI backend."""

    def __init__(
        self,
        base_url: str = "http://127.0.0.1:8000",
    ) -> None:
        self.base_url = base_url.rstrip("/")

    def request(
        self,
        method: str,
        endpoint: str,
        **kwargs: Any,
    ) -> Any:
        try:
            response = requests.request(
                method,
                f"{self.base_url}{endpoint}",
                timeout=30,
                **kwargs,
            )

            response.raise_for_status()

            return response.json()

        except requests.RequestException as exc:
            raise APIError(f"Backend request failed: {exc}") from exc

    def health(self) -> dict:
        return self.request("GET", "/health")

    def claims(self) -> list[dict]:
        return self.request("GET", "/claims")

    def claim(self, claim_id: str) -> dict:
        return self.request(
            "GET",
            f"/claims/{claim_id}",
        )

    def analyze(self, claim_id: str) -> dict:
        return self.request(
            "POST",
            f"/claims/{claim_id}/analyze",
        )

    def analyze_batch(
        self,
        claim_ids: list[str] | None = None,
    ) -> dict:
        return self.request(
            "POST",
            "/analyze/batch",
            json={
                "claim_ids": claim_ids or [],
            },
        )
