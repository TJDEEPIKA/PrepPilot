import pytest
pytest.importorskip("reportlab")
from io import BytesIO
from pypdf import PdfReader
from app.services.report_export import build_progress_pdf

def test_progress_report_is_a_pdf_document():
    result = build_progress_pdf("Demo Learner", "Software Engineer",
        {"score": 71, "mastery": 60, "coverage": 80, "recency": 50, "consistency": 70},
        [{"topic": "SQL", "score": 62, "attempts": 4, "next_due": "tomorrow"}],
        [{"change": "Shorten answers", "reason": "Learner tagged too long"}],
        [{"day": 1, "topic": "SQL", "minutes": 30, "task": "Retry joins"}])
    assert result.startswith(b"%PDF")
    pdf_text = " ".join(page.extract_text() or "" for page in PdfReader(BytesIO(result)).pages)
    assert "Interview Readiness Report" in pdf_text
    assert "GROUP BY" not in pdf_text  # the report contains the supplied adaptation reasons only
    assert "Retry joins" in pdf_text
