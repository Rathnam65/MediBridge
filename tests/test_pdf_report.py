from io import BytesIO

from pypdf import PdfReader

from backend.services.pdf_report import create_case_pdf


def test_pdf_report_includes_all_candidates_and_escapes_user_text():
    record = {
        "id": "MB-1234ABCD",
        "created_at": "2026-03-01T10:00:00+00:00",
        "document_name": "Sample <note>.txt",
        "status": "Review",
        "overall_confidence": 70,
        "extracted": {"diagnoses": ["Condition <review>"]},
        "clinical_context": {
            "mentions": [{
                "text": "Condition <review>",
                "category": "diagnosis",
                "assertion": "affirmed",
                "experiencer": "patient",
                "evidence": "Sample <review> text",
                "start": 0,
                "end": 10,
            }],
        },
        "gaps": ["Confirm <source> documentation"],
        "recommendations": [
            {
                "type": "ICD-10-CM",
                "code": "I10",
                "description": "Essential hypertension",
                "evidence": "Hypertension <affirmed>",
                "confidence": 0.9,
                "source": {"catalog_type": "ICD-10-CM"},
            },
            {
                "type": "HCPCS",
                "code": "A1234",
                "description": "Example supply",
                "evidence": "Supply documented",
                "confidence": 0.8,
                "instructions": [{"type": "Note", "text": "Review <catalog> guidance"}],
            },
        ],
    }

    content = create_case_pdf(record)
    assert content.startswith(b"%PDF-")
    extracted_text = "\n".join(
        page.extract_text() or "" for page in PdfReader(BytesIO(content)).pages
    )
    assert "I10" in extracted_text
    assert "A1234" in extracted_text
    assert "not a complete or approved code set" in extracted_text
    assert "Sample <note>.txt" in extracted_text
    assert "Sample &lt;note&gt;.txt" not in extracted_text


def test_preview_report_uses_a_professional_reference_label():
    content = create_case_pdf({"id": "DEMO-1234ABCD", "demo_only": True})
    extracted_text = "\n".join(
        page.extract_text() or "" for page in PdfReader(BytesIO(content)).pages
    )
    assert "Preview-1234ABCD" in extracted_text
    assert "DEMO-" not in extracted_text
