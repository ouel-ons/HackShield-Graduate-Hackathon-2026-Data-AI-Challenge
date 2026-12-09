"""Local OCR engine for scanned insurance documents."""

from dataclasses import dataclass
from pathlib import Path

import pymupdf
import pytesseract
from PIL import Image, ImageOps
from pytesseract import Output


class OCRExtractionError(ValueError):
    """Raised when OCR extraction fails."""


@dataclass(frozen=True)
class OCRResult:
    text: str
    confidence: float


class OCREngine:
    """Extract text using the local Tesseract engine."""

    MAX_PIXELS = 25_000_000
    MAX_PAGES = 10
    MAX_TEXT_LENGTH = 500_000
    TIMEOUT = 30

    def __init__(
        self,
        languages: str = "eng+fra",
        dpi: int = 200,
    ) -> None:
        self.languages = languages
        self.dpi = dpi

    def preprocess(self, image: Image.Image) -> Image.Image:
        """Prepare an image for OCR."""

        if image.width * image.height > self.MAX_PIXELS:
            raise OCRExtractionError("Image too large")

        image = ImageOps.exif_transpose(image)
        image = ImageOps.grayscale(image)
        return ImageOps.autocontrast(image)

    def extract_image(
        self,
        image: Image.Image,
    ) -> OCRResult:
        """Extract text and word-level confidence."""

        prepared = self.preprocess(image)

        try:
            data = pytesseract.image_to_data(
                prepared,
                lang=self.languages,
                config="--psm 3",
                output_type=Output.DICT,
                timeout=self.TIMEOUT,
            )
        except (
            pytesseract.TesseractError,
            RuntimeError,
            OSError,
        ) as exc:
            raise OCRExtractionError(str(exc)) from exc

        lines: dict[tuple, list[str]] = {}
        confidences: list[float] = []

        for index, value in enumerate(data["text"]):
            word = value.strip()
            confidence = float(data["conf"][index])

            if not word or confidence < 0:
                continue

            key = (
                data["page_num"][index],
                data["block_num"][index],
                data["par_num"][index],
                data["line_num"][index],
            )

            lines.setdefault(key, []).append(word)
            confidences.append(confidence)

        text = "\n".join(" ".join(words) for words in lines.values())

        if not text.strip():
            raise OCRExtractionError("No readable OCR text")

        if len(text) > self.MAX_TEXT_LENGTH:
            raise OCRExtractionError("OCR text too large")

        confidence = sum(confidences) / len(confidences) / 100 if confidences else 0.0

        return OCRResult(
            text=text,
            confidence=round(confidence, 4),
        )

    def extract_file(self, path: Path) -> OCRResult:
        """Extract text from a photographed document."""

        try:
            with Image.open(path) as image:
                return self.extract_image(image)
        except (OSError, ValueError) as exc:
            raise OCRExtractionError(str(exc)) from exc

    def extract_page(
        self,
        page: pymupdf.Page,
    ) -> OCRResult:
        """Render a PDF page and perform OCR."""

        scale = self.dpi / 72

        width = page.rect.width * scale
        height = page.rect.height * scale

        if width * height > self.MAX_PIXELS:
            raise OCRExtractionError("PDF page too large")

        pixmap = page.get_pixmap(
            dpi=self.dpi,
            colorspace=pymupdf.csGRAY,
            alpha=False,
        )

        image = Image.frombytes(
            "L",
            (pixmap.width, pixmap.height),
            pixmap.samples,
        )

        return self.extract_image(image)

    def extract_pdf(self, path: Path) -> OCRResult:
        """Extract text from scanned PDF pages."""

        texts: list[str] = []
        confidences: list[float] = []

        try:
            with pymupdf.open(path) as document:
                if document.needs_pass:
                    raise OCRExtractionError("Encrypted PDF")

                if len(document) > self.MAX_PAGES:
                    raise OCRExtractionError("OCR page limit exceeded")

                for page in document:
                    result = self.extract_page(page)
                    texts.append(result.text)
                    confidences.append(result.confidence)

        except (RuntimeError, OSError) as exc:
            raise OCRExtractionError(str(exc)) from exc

        text = "\n\n".join(texts)

        if not text.strip():
            raise OCRExtractionError("Empty OCR document")

        if len(text) > self.MAX_TEXT_LENGTH:
            raise OCRExtractionError("OCR text too large")

        return OCRResult(
            text=text,
            confidence=round(
                sum(confidences) / len(confidences),
                4,
            ),
        )
