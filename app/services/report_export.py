"""Create a compact PDF progress report using ReportLab's vector canvas."""
from io import BytesIO

def build_progress_pdf(name: str, role: str, readiness: dict, mastery: list[dict],
                       adaptations: list[dict], plan: list[dict]) -> bytes:
    """Return a shareable learner progress report as PDF bytes."""
    try:
        from reportlab.lib.pagesizes import letter
        from reportlab.pdfgen import canvas
        from reportlab.lib.utils import simpleSplit
    except ImportError as exc:
        raise RuntimeError("PDF export requires ReportLab. Run pip install -r requirements.txt.") from exc
    output = BytesIO()
    pdf = canvas.Canvas(output, pagesize=letter)
    width, height = letter
    y = height - 48

    def title(text: str) -> None:
        nonlocal y
        pdf.setFont("Helvetica-Bold", 18); pdf.drawString(42, y, text); y -= 28

    def section(text: str) -> None:
        nonlocal y
        y -= 8; pdf.setFont("Helvetica-Bold", 12); pdf.drawString(42, y, text); y -= 18

    def paragraph(text: str, font_size: int = 9, max_width: int = 520) -> None:
        nonlocal y
        pdf.setFont("Helvetica", font_size)
        for line in simpleSplit(str(text), "Helvetica", font_size, max_width):
            if y < 48:
                pdf.showPage(); y = height - 48; pdf.setFont("Helvetica", font_size)
            pdf.drawString(42, y, line); y -= 13

    title("PrepPilot - Interview Readiness Report")
    paragraph(f"Learner: {name}    Target role: {role or 'Not set'}")
    paragraph(f"Generated locally · Readiness score: {readiness.get('score', 0)}/100")
    section("Readiness breakdown")
    for key in ("mastery", "coverage", "recency", "consistency"):
        label = key.title(); value = int(readiness.get(key, 0))
        paragraph(f"{label}: {value}/100")
        pdf.setFillColorRGB(.88, .91, .94); pdf.rect(42, y - 2, 430, 8, fill=1, stroke=0)
        pdf.setFillColorRGB(.12, .43, .72); pdf.rect(42, y - 2, 430 * value / 100, 8, fill=1, stroke=0)
        pdf.setFillColorRGB(0, 0, 0); y -= 13
    section("Topic mastery")
    if mastery:
        for item in mastery:
            score = max(0, min(100, float(item.get("score", 0))))
            paragraph(f"{item.get('topic', 'Topic')}: {score:.0f}% · {item.get('attempts', 0)} attempts · next review {item.get('next_due') or 'not scheduled'}")
    else: paragraph("No topic mastery scores yet.")
    section("Adaptations and reasons")
    for item in adaptations[:10]:
        paragraph(f"Change: {item.get('change', '')}")
        paragraph(f"Reason: {item.get('reason', '')}")
    if not adaptations: paragraph("Feedback adaptations will appear here after a coaching session.")
    section("Next seven days")
    for item in plan:
        paragraph(f"Day {item['day']}: {item['topic']} · {item['minutes']} min · {item['task']}")
    pdf.save()
    return output.getvalue()
