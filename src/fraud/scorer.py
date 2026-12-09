"""Deterministic and explainable fraud-risk scoring."""

from src.config import FRAUD_REVIEW_THRESHOLD
from src.fraud.signals import FraudSignalDetector
from src.models import Evidence, FraudAssessment, FraudRisk


class FraudScorer:
    """Aggregate evidence-based risk indicators."""

    def __init__(self) -> None:
        self.detector = FraudSignalDetector()

    def assess(
        self,
        evidences: list[Evidence],
    ) -> tuple[FraudAssessment, list[Evidence]]:
        """Return a risk assessment and traceable signal evidence."""

        signals = self.detector.detect(evidences)

        weights: dict[str, float] = {}

        for signal in signals:
            weights[signal.code] = max(
                weights.get(signal.code, 0.0),
                signal.weight,
            )

        score = round(
            min(1.0, sum(weights.values())),
            4,
        )

        assessment = FraudAssessment(
            score=score,
            signals=[signal.description for signal in signals],
        )

        return assessment, []

    @staticmethod
    def classify(
        score: float,
        insufficient_evidence: bool = False,
    ) -> FraudRisk:
        """Convert a heuristic score into a risk category."""

        if score >= FRAUD_REVIEW_THRESHOLD:
            return "high"

        if insufficient_evidence:
            return "unknown"

        if score >= 0.30:
            return "medium"

        return "low"
