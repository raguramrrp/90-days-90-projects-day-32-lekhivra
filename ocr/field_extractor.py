"""Deterministic structured field extraction from recognized document text."""

from __future__ import annotations

import re

EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
PHONE_RE = re.compile(
    r"(?:(?:\+?\d{1,3}[\s.-]?)?(?:\(?\d{2,4}\)?[\s.-]?)\d{3,5}[\s.-]?\d{3,5})"
)
DATE_PATTERNS = [
    re.compile(r"\b\d{1,2}[/-]\d{1,2}[/-]\d{2,4}\b"),
    re.compile(r"\b\d{4}[/-]\d{1,2}[/-]\d{1,2}\b"),
    re.compile(
        r"\b(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|"
        r"Jul(?:y)?|Aug(?:ust)?|Sep(?:tember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)"
        r"\s+\d{1,2},?\s+\d{2,4}\b",
        re.IGNORECASE,
    ),
]
NAME_LABEL_RE = re.compile(
    r"(?:^|\n)\s*(?:Applicant\s+Name|Full\s+Name|Student\s+Name|Author|Prepared\s+By|Signed\s+By|Name)\s*[:\-]\s*([A-Za-z][A-Za-z .'-]{1,60})",
    re.IGNORECASE,
)


def extract_structured_fields(text: str) -> dict[str, str]:
    """
    Extract Name, Date, Phone, and Email from OCR text.
    Returns 'Not detected' for any field without a reliable match.
    """
    if not text or not text.strip():
        return {
            "Name": "Not detected",
            "Date": "Not detected",
            "Phone": "Not detected",
            "Email": "Not detected",
        }

    # Email
    email_match = EMAIL_RE.search(text)
    email_val = email_match.group(0).strip() if email_match else "Not detected"

    # Phone (require at least 7 digits to avoid false positives on short numbers/dates)
    phone_val = "Not detected"
    for match in PHONE_RE.finditer(text):
        candidate = match.group(0).strip()
        digits = re.sub(r"\D", "", candidate)
        if 7 <= len(digits) <= 15:
            phone_val = candidate
            break

    # Date
    date_val = "Not detected"
    for pattern in DATE_PATTERNS:
        m = pattern.search(text)
        if m:
            date_val = m.group(0).strip()
            break

    # Name
    name_val = "Not detected"
    name_match = NAME_LABEL_RE.search(text)
    if name_match:
        candidate = name_match.group(1).strip().rstrip(".,;:")
        if len(candidate) >= 2:
            name_val = candidate

    return {
        "Name": name_val,
        "Date": date_val,
        "Phone": phone_val,
        "Email": email_val,
    }
