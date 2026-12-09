"""Extract repair evidence from PDF and text documents."""

import hashlib
import re
from datetime import date
from pathlib import Path

import pymupdf

from src.agents.ocr import OCREngine, OCRExtractionError
from src.config import MAX_ATTACHMENT_SIZE
from src.models import Evidence


class DocumentExtractionError(ValueError):
    """Unreadable or unsupported document."""


class DocumentAgent:
    """Extract structured repair estimate information."""

    name = "document_agent"

    MAX_PAGES = 100
    MAX_TEXT_LENGTH = 500_000

    AMOUNT_PATTERN = re.compile(
        r"(?:montant\s+total(?:\s+TTC)?|"
        r"total\s+amount|repair\s+total|"
        r"total\s+TTC|total)"
        r"\s*[:=]?\s*"
        r"(\d[\d \u00a0\u202f.,]*)"
        r"\s*(?:EUR|€)",
        re.IGNORECASE,
    )

    DATE_PATTERN = re.compile(
        r"(?:date\s+du\s+devis|estimate\s+date|"
        r"repair\s+date|date)"
        r"\s*[:=]?\s*(\d{4}-\d{2}-\d{2})",
        re.IGNORECASE,
    )

    ZONE_PATTERN = re.compile(
        r"(?:zone|damage\s+area|damaged\s+part)"
        r"\s*[:=]\s*([^\r\n]+)",
        re.IGNORECASE,
    )

    REFERENCE_PATTERN = re.compile(
        r"(?:reference|référence|estimate\s+id)"
        r"\s*[:=]\s*([^\r\n]+)",
        re.IGNORECASE,
    )

    def read(self, path: Path) -> str:
        """Extract bounded text from a PDF or TXT document."""

        try:
            if path.stat().st_size > MAX_ATTACHMENT_SIZE:
                raise DocumentExtractionError("Document exceeds size limit")

            if path.suffix.lower() == ".txt":
                text = path.read_text(encoding="utf-8")

            elif path.suffix.lower() == ".pdf":
                with pymupdf.open(str(path)) as document:
                    if document.needs_pass:
                        raise DocumentExtractionError("Encrypted PDF")

                    if len(document) > self.MAX_PAGES:
                        raise DocumentExtractionError("PDF exceeds page limit")

                    pages = []
                    length = 0

                    for page in document:
                        content = page.get_text("text")
                        length += len(content)

                        if length > self.MAX_TEXT_LENGTH:
                            raise DocumentExtractionError("Document exceeds text limit")

                        pages.append(content)

                    text = "\n".join(pages)

            else:
                raise DocumentExtractionError(f"Unsupported document: {path.suffix}")

        except DocumentExtractionError:
            raise

        except Exception as exc:
            raise DocumentExtractionError(
                f"Cannot extract document: {path.name}"
            ) from exc

        if not text.strip():
            raise DocumentExtractionError("Document contains no extractable text")

        if len(text) > self.MAX_TEXT_LENGTH:
            raise DocumentExtractionError("Document exceeds text limit")

        return text

    @staticmethod
    def parse_amount(value: str) -> float:
        """Normalize common European and English amount formats."""

        value = re.sub(r"\s+", "", value)

        if "," in value and "." in value:
            if value.rfind(",") > value.rfind("."):
                value = value.replace(".", "").replace(",", ".")
            else:
                value = value.replace(",", "")

        elif "," in value or "." in value:
            separator = "," if "," in value else "."
            parts = value.split(separator)

            if len(parts) == 2 and len(parts[-1]) in (1, 2):
                value = ".".join(parts)

            elif all(len(part) == 3 for part in parts[1:]):
                value = "".join(parts)

            else:
                raise DocumentExtractionError("Ambiguous monetary amount")

        amount = float(value)

        if not 0 <= amount <= 100_000_000:
            raise DocumentExtractionError("Invalid repair amount")

        return amount

    def extract(self, path: Path) -> list[Evidence]:
        """Extract independently traceable document observations."""

        text, extraction_method, confidence = self.read_with_ocr(path)

        digest = hashlib.sha256(path.read_bytes()).hexdigest()[:12]

        prefix = f"ev-doc-{digest}"
        evidences: list[Evidence] = []

        def emit(
            field: str,
            statement: str,
            attributes: dict,
            match: re.Match,
        ) -> None:
            evidences.append(
                Evidence(
                    evidence_id=f"{prefix}-{field}",
                    source_type="pdf",
                    source_ref=(f"{path.name}#chars={match.start()}:{match.end()}"),
                    claim=statement,
                    confidence=confidence,
                    attributes={
                        **attributes,
                        "document_hash": digest,
                        "source_text": match.group(0),
                        "extraction_method": extraction_method,
                        "ocr_used": extraction_method == "tesseract_ocr",
                    },
                )
            )

        amount_matches = list(self.AMOUNT_PATTERN.finditer(text))

        for index, match in enumerate(amount_matches):
            amount = self.parse_amount(match.group(1))

            emit(
                f"amount-{index}",
                f"The repair document states {amount:.2f} EUR.",
                {"amount_eur": amount},
                match,
            )

        date_match = self.DATE_PATTERN.search(text)

        if date_match:
            try:
                estimate_date = date.fromisoformat(date_match.group(1)).isoformat()

            except ValueError as exc:
                raise DocumentExtractionError("Invalid repair estimate date") from exc

            emit(
                "date",
                f"The repair estimate is dated {estimate_date}.",
                {"estimate_date": estimate_date},
                date_match,
            )

        zone_match = self.ZONE_PATTERN.search(text)

        if zone_match:
            zone = zone_match.group(1).strip()

            emit(
                "zone",
                f"The repair document identifies {zone}.",
                {"damage_zone": zone},
                zone_match,
            )

        reference_match = self.REFERENCE_PATTERN.search(text)

        if reference_match:
            reference = reference_match.group(1).strip()

            emit(
                "reference",
                f"The document reference is {reference}.",
                {"document_reference": reference},
                reference_match,
            )

        if not evidences:
            raise DocumentExtractionError("No supported repair fields were extracted")

        return evidences

    def read_with_ocr(
        self,
        path: Path,
    ) -> tuple[str, str, float]:
        """Read native text or fall back to OCR."""

        try:
            text = self.read(path)

            if text.strip():
                return text, "native_text", 1.0

        except DocumentExtractionError:
            if path.suffix.lower() != ".pdf":
                raise

        if path.suffix.lower() != ".pdf":
            raise DocumentExtractionError("No readable document text")

        try:
            result = OCREngine().extract_pdf(path)

        except OCRExtractionError as exc:
            raise DocumentExtractionError(f"OCR failed: {exc}") from exc

        return (
            result.text,
            "tesseract_ocr",
            result.confidence,
        )
