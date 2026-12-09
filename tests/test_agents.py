"""Tests for form and document extraction agents."""

import pymupdf
import pytest

from src.agents.document import (
    DocumentAgent,
    DocumentExtractionError,
)
from src.agents.form import FormAgent
from src.config import SAMPLE_DIR
from src.ingestion import load_claims


def test_form_extraction():
    claim = load_claims()[0].claim

    evidences = FormAgent().extract(claim)

    assert len(evidences) == 6

    records = {evidence.evidence_id: evidence for evidence in evidences}

    assert records["ev-form-incident-date"].attributes["incident_date"] == "2026-11-17"

    assert (
        records["ev-form-estimated-amount"].attributes["estimated_amount_eur"] == 1850
    )


def test_document_extraction():
    path = SAMPLE_DIR / "repair-estimate.txt"

    evidences = DocumentAgent().extract(path)

    attributes = {}

    for evidence in evidences:
        attributes.update(evidence.attributes)

    assert attributes["amount_eur"] == 1850
    assert attributes["estimate_date"] == "2026-11-18"
    assert attributes["document_reference"] == "DEV-001"
    assert "gauche" in attributes["damage_zone"]


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("1850", 1850.0),
        ("1 850", 1850.0),
        ("1,850.50", 1850.50),
        ("1.850,50", 1850.50),
        ("1850,50", 1850.50),
        ("1,850", 1850.0),
    ],
)
def test_amount_parsing(value, expected):
    assert DocumentAgent.parse_amount(value) == expected


def test_empty_document(tmp_path):
    path = tmp_path / "empty.txt"
    path.write_text("")

    with pytest.raises(DocumentExtractionError):
        DocumentAgent().extract(path)


def test_unrecognized_document(tmp_path):
    path = tmp_path / "unknown.txt"
    path.write_text("Unrelated document")

    with pytest.raises(DocumentExtractionError):
        DocumentAgent().extract(path)


def test_missing_document(tmp_path):
    with pytest.raises(DocumentExtractionError):
        DocumentAgent().extract(tmp_path / "missing.pdf")


def test_real_pdf_extraction(tmp_path):
    path = tmp_path / "estimate.pdf"

    with pymupdf.open() as document:
        page = document.new_page()

        page.insert_text(
            (72, 72),
            "Reference: DEV-002\n"
            "Total amount: 2500 EUR\n"
            "Estimate date: 2026-11-19\n"
            "Damage area: front bumper",
        )

        document.save(str(path))

    evidences = DocumentAgent().extract(path)

    assert any(evidence.attributes.get("amount_eur") == 2500 for evidence in evidences)


def test_multiple_amounts(tmp_path):
    path = tmp_path / "estimate.txt"

    path.write_text("Total amount: 1850 EUR\nTotal amount: 9800 EUR\n")

    evidences = DocumentAgent().extract(path)

    amounts = {
        evidence.attributes["amount_eur"]
        for evidence in evidences
        if "amount_eur" in evidence.attributes
    }

    assert amounts == {1850.0, 9800.0}


def test_invalid_estimate_date(tmp_path):
    path = tmp_path / "estimate.txt"

    path.write_text("Total amount: 1850 EUR\nEstimate date: 2026-99-99\n")

    with pytest.raises(DocumentExtractionError):
        DocumentAgent().extract(path)
