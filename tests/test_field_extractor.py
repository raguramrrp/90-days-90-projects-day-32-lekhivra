"""Unit tests for deterministic structured field extraction."""

from __future__ import annotations

from ocr.field_extractor import extract_structured_fields


def test_extract_structured_fields_complete() -> None:
    sample = (
        "Applicant Name: Karthik Subramanian\n"
        "Date: 24-11-2026\n"
        "Phone: +91 94431 77820\n"
        "Email: karthik.subramanian@example.org\n"
    )
    fields = extract_structured_fields(sample)
    assert fields["Name"] == "Karthik Subramanian"
    assert fields["Date"] == "24-11-2026"
    assert "94431" in fields["Phone"]
    assert fields["Email"] == "karthik.subramanian@example.org"


def test_extract_structured_fields_missing_values_return_not_detected() -> None:
    fields = extract_structured_fields("General meeting discussion without contact details.")
    assert fields == {
        "Name": "Not detected",
        "Date": "Not detected",
        "Phone": "Not detected",
        "Email": "Not detected",
    }


def test_extract_structured_fields_empty_input() -> None:
    fields = extract_structured_fields("")
    assert all(v == "Not detected" for v in fields.values())
