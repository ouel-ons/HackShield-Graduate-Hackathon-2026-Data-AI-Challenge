"""Tests for local OCR extraction."""

from pathlib import Path

import pymupdf
import pytest
from PIL import Image

from src.agents.ocr import (
    OCREngine,
    OCRExtractionError,
)


@pytest.fixture
def scanned_pdf(tmp_path: Path) -> Path:
    """Generate a synthetic scanned repair estimate."""

    path = tmp_path / "scanned-estimate.pdf"

    with pymupdf.open() as source:
        page = source.new_page(
            width=595,
            height=842,
        )

        page.insert_text(
            (50, 100),
            "REPAIR ESTIMATE",
            fontsize=24,
        )

        page.insert_text(
            (50, 160),
            "Total amount: 1850 EUR",
            fontsize=20,
        )

        page.insert_text(
            (50, 210),
            "Estimate date: 2026-11-18",
            fontsize=20,
        )

        pixmap = page.get_pixmap(dpi=200)

        with pymupdf.open() as scanned:
            target = scanned.new_page(
                width=595,
                height=842,
            )

            target.insert_image(
                target.rect,
                stream=pixmap.tobytes("png"),
            )

            scanned.save(path)

    return path


def test_preprocess():
    engine = OCREngine()

    image = Image.new(
        "RGB",
        (500, 300),
        "white",
    )

    result = engine.preprocess(image)

    assert result.mode == "L"
    assert result.size == (500, 300)


def test_oversized_image(monkeypatch):
    engine = OCREngine()

    monkeypatch.setattr(
        engine,
        "MAX_PIXELS",
        100,
    )

    image = Image.new(
        "RGB",
        (20, 20),
        "white",
    )

    with pytest.raises(OCRExtractionError):
        engine.preprocess(image)


def test_scanned_pdf(scanned_pdf):
    engine = OCREngine()

    result = engine.extract_pdf(scanned_pdf)

    assert "1850" in result.text
    assert "EUR" in result.text
    assert "2026-11-18" in result.text
    assert 0 <= result.confidence <= 1


def test_empty_image():
    engine = OCREngine()

    image = Image.new(
        "RGB",
        (500, 500),
        "white",
    )

    with pytest.raises(OCRExtractionError):
        engine.extract_image(image)


def test_pdf_page_limit(scanned_pdf, monkeypatch):
    engine = OCREngine()

    monkeypatch.setattr(
        engine,
        "MAX_PAGES",
        0,
    )

    with pytest.raises(OCRExtractionError):
        engine.extract_pdf(scanned_pdf)


def test_document_agent_ocr(scanned_pdf):
    from src.agents.document import DocumentAgent

    agent = DocumentAgent()

    evidences = agent.extract(scanned_pdf)

    amounts = [
        evidence for evidence in evidences if "amount_eur" in evidence.attributes
    ]

    assert amounts
    assert amounts[0].attributes["amount_eur"] == 1850
    assert amounts[0].attributes["ocr_used"] is True
    assert amounts[0].attributes["extraction_method"] == "tesseract_ocr"
