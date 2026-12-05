"""Generate a paginated PDF from the same analysis shown in the browser."""
from html import escape
from io import BytesIO
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

for path in (
    Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
    Path("C:/Windows/Fonts/arial.ttf"),
    Path("/System/Library/Fonts/Supplemental/Arial.ttf"),
):
    if path.is_file():
        pdfmetrics.registerFont(TTFont("ReportSans", str(path)))
        break

FONT = "ReportSans" if "ReportSans" in pdfmetrics.getRegisteredFontNames() else "Helvetica"


def render_report(analysis):
    output = BytesIO()
    document = SimpleDocTemplate(output, pagesize=A4, leftMargin=46, rightMargin=46,
                                 topMargin=43, bottomMargin=47, title="Resume Analysis Report")
    styles = {
        "title": ParagraphStyle("Title", fontName=FONT, fontSize=25, leading=32, textColor=colors.HexColor("#17212e")),
        "heading": ParagraphStyle("Heading", fontName=FONT, fontSize=14, leading=20,
                                  textColor=colors.HexColor("#087252"), spaceBefore=15, spaceAfter=6, keepWithNext=True),
        "body": ParagraphStyle("Body", fontName=FONT, fontSize=10, leading=15,
                               textColor=colors.HexColor("#263444"), spaceAfter=5),
    }
    story = []

    def add(value, style="body"):
        story.append(Paragraph(escape(str(value)), styles[style]))

    add("Resume Analysis Report", "title")
    story.append(Spacer(1, 8))
    add("ATS compatibility: " + str(analysis["ats_score"]) + " / 100")
    detail = analysis["document"]
    add(f'{detail["format"]} • {detail["words"]:,} words' + (f' • {detail["pages"]} pages' if detail["pages"] else ""))
    add("Scoring breakdown", "heading")
    for check in analysis["checks"]:
        add(f'{check["name"]}: {check["points"]}/{check["maximum"]} — {check["detail"]}')
    if analysis["job"] is not None:
        job = analysis["job"]
        add(f'Job description match: {job["score"]} / 100', "heading")
        coverage = job["skill_coverage"]
        if coverage is not None:
            add(f'Weighted skill coverage: {coverage}%')
        add(f'Language overlap: {job["language_overlap"]}%')
        add("Matched skills: " + (", ".join(job["matched_skills"]) or "None detected"))
        if job["gaps"]:
            for gap in job["gaps"]:
                add(f'{gap["importance"]} gap: {gap["skill"]}')
        else:
            add("No gaps in recognized skills." if coverage is not None else "No catalogued skills found in the job description.")
    add("Skills detected", "heading")
    add(", ".join(analysis["skills"]) or "No catalogued skills detected.")
    add("Recommendations", "heading")
    for item in analysis["recommendations"]:
        add(f'{item["priority"]} • {item["title"]}', "heading")
        add(item["detail"])
    add("Scoring notes", "heading")
    add("Scores are estimates based on extracted text and a fixed skill catalog. Employer screening rules vary.")

    def footer(canvas, doc):
        canvas.setFont(FONT, 9)
        canvas.setFillColor(colors.HexColor("#586675"))
        canvas.drawString(46, 26, "Resume Analyzer")
        canvas.drawRightString(A4[0] - 46, 26, str(doc.page))

    document.build(story, onFirstPage=footer, onLaterPages=footer)
    return output.getvalue()

