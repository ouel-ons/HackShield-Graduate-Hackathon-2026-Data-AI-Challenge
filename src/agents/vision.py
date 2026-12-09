"""Vehicle image validation and synthetic damage extraction."""

import hashlib
import unicodedata
from pathlib import Path
from typing import ClassVar, Protocol

from defusedxml import ElementTree
from PIL import Image

from src.config import MAX_ATTACHMENT_SIZE
from src.models import Evidence


class VisionExtractionError(ValueError):
    """Invalid or unreadable vehicle image."""


class VisionBackend(Protocol):
    """Interface for an optional real damage detection model."""

    def predict(self, path: Path) -> list[dict]: ...


def normalize_text(text: str) -> str:
    """Normalize accents and case."""

    return (
        unicodedata.normalize("NFKD", text)
        .encode("ascii", "ignore")
        .decode("ascii")
        .lower()
    )


class VisionAgent:
    """Extract image observations without inventing damage."""

    name = "vision_agent"

    MAX_PIXELS = 25_000_000

    ZONES: ClassVar[dict[str, str]] = {
        "portiere avant gauche": "front_left_door",
        "aile avant gauche": "front_left_fender",
        "pare-chocs avant": "front_bumper",
        "carrosserie arriere": "rear_body",
        "portiere avant droite": "front_right_door",
        "pare-chocs arriere": "rear_bumper",
        "capot": "hood",
    }

    def __init__(
        self,
        backend: VisionBackend | None = None,
    ) -> None:
        self.backend = backend

    def extract(self, path: Path) -> list[Evidence]:
        """Validate an image and extract supported observations."""

        try:
            if path.stat().st_size > MAX_ATTACHMENT_SIZE:
                raise VisionExtractionError("Image exceeds size limit")

            digest = hashlib.sha256(path.read_bytes()).hexdigest()[:12]

            if path.suffix.lower() == ".svg":
                return self.extract_svg(path, digest)

            return self.extract_raster(path, digest)

        except VisionExtractionError:
            raise

        except Exception as exc:
            raise VisionExtractionError(f"Cannot process image: {path.name}") from exc

    def extract_svg(
        self,
        path: Path,
        digest: str,
    ) -> list[Evidence]:
        """Read explicitly annotated synthetic SVG illustrations."""

        root = ElementTree.parse(path).getroot()

        if root.tag.split("}")[-1] != "svg":
            raise VisionExtractionError("Invalid SVG root")

        annotations = []
        fills = []

        for element in root.iter():
            tag = element.tag.split("}")[-1]

            if tag in {"title", "desc", "text"}:
                content = "".join(element.itertext()).strip()

                if content:
                    annotations.append(content)

            fill = element.attrib.get("fill")

            if fill:
                fills.append(fill.lower())

        text = normalize_text(" ".join(annotations))

        zone = next(
            (canonical for label, canonical in self.ZONES.items() if label in text),
            "unknown",
        )

        no_damage = any(
            phrase in text
            for phrase in (
                "sans dommage",
                "aucun dommage",
                "intact",
            )
        )

        red_marker = any(fill in {"#dc4b4b", "#ff0000", "red"} for fill in fills)

        if no_damage and red_marker:
            status = "unknown"
            confidence = 0.0

        elif no_damage:
            status = "not_indicated"
            confidence = 0.9

        elif red_marker and zone != "unknown":
            status = "indicated"
            confidence = 0.9

        else:
            status = "unknown"
            confidence = 0.0

        return [
            Evidence(
                evidence_id=f"ev-image-{digest}-damage",
                source_type="image",
                source_ref=f"{path.name}#annotations",
                claim=(
                    f"Synthetic illustration indicates damage "
                    f"status '{status}' for zone '{zone}'."
                ),
                confidence=confidence,
                attributes={
                    "damage_zone": zone,
                    "damage_status": status,
                    "image_hash": digest,
                    "method": "synthetic_svg_annotations",
                    "synthetic": True,
                    "annotations": annotations,
                    "red_marker_detected": red_marker,
                },
            )
        ]

    def extract_raster(
        self,
        path: Path,
        digest: str,
    ) -> list[Evidence]:
        """Validate raster images and optionally run a model."""

        with Image.open(path) as image:
            width, height = image.size
            image_format = image.format

            if width * height > self.MAX_PIXELS:
                raise VisionExtractionError("Image exceeds pixel limit")

            image.verify()

        with Image.open(path) as image:
            image.load()

        evidences = [
            Evidence(
                evidence_id=f"ev-image-{digest}-quality",
                source_type="image",
                source_ref=path.name,
                claim=(
                    f"Readable {image_format} image with dimensions {width}x{height}."
                ),
                confidence=1.0,
                attributes={
                    "width": width,
                    "height": height,
                    "format": image_format,
                    "image_hash": digest,
                    "quality": ("low" if min(width, height) < 128 else "readable"),
                },
            )
        ]

        if self.backend is None:
            evidences.append(
                Evidence(
                    evidence_id=f"ev-image-{digest}-damage",
                    source_type="image",
                    source_ref=path.name,
                    claim=(
                        "Vehicle damage could not be assessed "
                        "because no vision model is configured."
                    ),
                    confidence=0.0,
                    attributes={
                        "damage_status": "unknown",
                        "method": "unavailable",
                    },
                )
            )

            return evidences

        predictions = self.backend.predict(path)

        for index, prediction in enumerate(predictions):
            zone = prediction["damage_zone"]
            confidence = prediction["confidence"]

            evidences.append(
                Evidence(
                    evidence_id=(f"ev-image-{digest}-prediction-{index}"),
                    source_type="image",
                    source_ref=f"{path.name}#prediction-{index}",
                    claim=f"Vision model predicts damage at {zone}.",
                    confidence=confidence,
                    attributes={
                        **prediction,
                        "damage_status": "indicated",
                        "method": "vision_model",
                    },
                )
            )

        if not predictions:
            evidences.append(
                Evidence(
                    evidence_id=f"ev-image-{digest}-unknown",
                    source_type="image",
                    source_ref=path.name,
                    claim="No confident damage prediction available.",
                    confidence=0.0,
                    attributes={
                        "damage_status": "unknown",
                        "method": "vision_model",
                    },
                )
            )

        return evidences
