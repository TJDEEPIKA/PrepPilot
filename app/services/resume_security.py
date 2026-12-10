"""Extract and sanitize resume text before it can be included in an LLM prompt."""
import re
import unicodedata

INJECTION_PATTERNS = [
    re.compile(r"ignore\s+(all\s+)?previous\s+instructions", re.I),
    re.compile(r"(system|developer)\s+prompt\s*[:=]", re.I),
    re.compile(r"(role[- ]?play|act as)\s+(a|an|the)?\s*(system|assistant|developer)", re.I),
    re.compile(r"disregard\s+(all\s+)?rules", re.I),
]

def sanitize_resume(text: str) -> tuple[str, int]:
    """Strip invisible controls and remove suspicious instruction lines."""
    cleaned = "".join(ch for ch in text if not (unicodedata.category(ch) in {"Cf", "Cc"} and ch not in "\n\t\r"))
    lines, kept, removed = cleaned.splitlines(), [], 0
    for line in lines:
        if any(pattern.search(line) for pattern in INJECTION_PATTERNS):
            removed += 1
        else:
            kept.append(line)
    return "\n".join(kept).strip(), removed

def extract_resume(uploaded_file) -> str:
    """Extract PDF, DOCX, or UTF-8 text from a Streamlit upload object."""
    name = uploaded_file.name.lower()
    payload = uploaded_file.getvalue()
    if name.endswith(".pdf"):
        from pypdf import PdfReader
        from io import BytesIO
        return "\n".join(page.extract_text() or "" for page in PdfReader(BytesIO(payload)).pages)
    if name.endswith(".docx"):
        from docx import Document
        from io import BytesIO
        return "\n".join(p.text for p in Document(BytesIO(payload)).paragraphs)
    if name.endswith(".txt"):
        return payload.decode("utf-8", errors="replace")
    raise ValueError("Upload a PDF, DOCX, or TXT resume.")

def extract_keywords(text: str) -> tuple[list[str], list[str]]:
    """Return conservative skill and project keyword lists from sanitized text."""
    skills_catalog = ["Python", "SQL", "Java", "JavaScript", "React", "FastAPI", "Machine Learning", "AWS", "Docker", "C++", "Git", "PostgreSQL"]
    lowered = text.lower()
    skills = [skill for skill in skills_catalog if skill.lower() in lowered]
    projects = []
    for line in text.splitlines():
        if re.search(r"\b(project|built|developed|created)\b", line, re.I) and len(line.strip()) > 12:
            projects.append(line.strip()[:240])
    return skills, projects[:8]
