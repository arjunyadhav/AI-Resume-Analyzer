from io import BytesIO
from zipfile import ZipFile

import pytest
from docx import Document
from fastapi.testclient import TestClient
from pypdf import PdfReader
from reportlab.pdfgen.canvas import Canvas

from app.main import app

client = TestClient(app)
RESUME = [
    "Taylor Example",
    "taylor@example.com | +91 9876543210 | github.com/taylor",
    "Professional Summary",
    "Computer science student interested in applied machine learning and language models.",
    "Technical Skills",
    "Python, SQL, pandas, NLP, scikit-learn",
    "Education",
    "Bachelor of Technology in Computer Science",
    "Selected Projects",
    "Built a natural language processing classifier using 2,400 records.",
    "Evaluated model performance and achieved 88% recall.",
    "Led a four-person project team and documented results.",
]
JD = "Required skills:\nPython and natural language processing\nDocker\nPreferred skills:\nKubernetes"


def make_docx(lines=RESUME, with_table=False):
    document = Document()
    for line in lines:
        document.add_paragraph(line)
    if with_table:
        document.add_table(rows=1, cols=1).cell(0, 0).text = "PostgreSQL"
    stream = BytesIO()
    document.save(stream)
    return stream.getvalue()


def make_pdf(lines=RESUME, pages=1):
    stream = BytesIO()
    canvas = Canvas(stream)
    for _ in range(pages):
        cursor = canvas.beginText(40, 790)
        for line in lines:
            cursor.textLine(line)
        canvas.drawText(cursor)
        canvas.showPage()
    canvas.save()
    return stream.getvalue()


def post(path, name, data, job=""):
    return client.post(path, files={"resume": (name, data)}, data={"job_description": job})


@pytest.mark.parametrize("name,make", [("sample.docx", make_docx), ("sample.pdf", make_pdf)])
def test_analysis_formats_and_matching(name, make):
    response = post("/api/analyze", name, make(), JD)
    assert response.status_code == 200, response.text
    assert response.headers["cache-control"] == "no-store"
    data = response.json()
    assert data["ats_score"] == sum(check["points"] for check in data["checks"])
    assert sum(check["maximum"] for check in data["checks"]) == 100
    assert data["document"]["format"] in ("PDF", "DOCX")
    assert data["job"]["matched_skills"] == ["NLP", "Python"]
    assert data["job"]["skill_coverage"] == 57
    assert data["job"]["gaps"] == [{"skill": "Docker", "importance": "Core"},
                                  {"skill": "Kubernetes", "importance": "Preferred"}]
    assert data["recommendations"][0]["priority"] == "High"
    assert "taylor@example.com" not in response.text


def test_docx_table_is_extracted_and_flagged():
    response = post("/api/analyze", "resume.docx", make_docx(with_table=True))
    assert response.status_code == 200
    data = response.json()
    assert data["job"] is None
    assert data["document"]["has_tables"]
    assert "PostgreSQL" in data["skills"]
    assert any("reading order" in item["title"] for item in data["recommendations"])


def test_report_is_a_downloadable_pdf_with_real_analysis():
    response = post("/api/report", "resume.docx", make_docx(), JD)
    assert response.status_code == 200
    assert response.headers["content-type"] == "application/pdf"
    assert "attachment" in response.headers["content-disposition"]
    assert response.headers["cache-control"] == "no-store"
    text = " ".join(page.extract_text() for page in PdfReader(BytesIO(response.content)).pages)
    assert "Job description match" in text
    assert "Core gap: Docker" in text
    assert "Taylor Example" not in text


@pytest.mark.parametrize("name,payload,fragment", [
    ("resume.txt", b"hello", "PDF or DOCX"),
    ("resume.docx", b"hello", "could not be read"),
    ("resume.pdf", b"hello", "valid PDF"),
    ("resume.pdf", make_pdf([""]), "readable text"),
    ("resume.pdf", make_pdf(pages=21), "20 pages"),
])
def test_invalid_documents(name, payload, fragment):
    response = post("/api/analyze", name, payload)
    assert response.status_code == 422
    assert fragment in response.json()["detail"]


def test_docx_expansion_limit():
    stream = BytesIO()
    from zipfile import ZIP_DEFLATED
    with ZipFile(stream, mode="w", compression=ZIP_DEFLATED) as archive:
        archive.writestr("word/document.xml", b"x" * (25 * 1024 * 1024 + 1))
    response = post("/api/analyze", "large.docx", stream.getvalue())
    assert response.status_code == 422
    assert "embedded content" in response.json()["detail"]


def test_limits_and_health():
    assert client.get("/api/health").json() == {"status": "ok"}
    assert post("/api/analyze", "resume.pdf", b"x" * (6 * 1024 * 1024)).status_code == 413
    assert post("/api/analyze", "resume.pdf", make_pdf(), "x" * 12_001).status_code == 422


def test_job_without_catalogued_skills_uses_lexical_overlap():
    data = post("/api/analyze", "resume.docx", make_docx(), "Document results and develop an applied classifier.").json()
    assert data["job"]["skill_coverage"] is None
    assert data["job"]["score"] == data["job"]["language_overlap"]

