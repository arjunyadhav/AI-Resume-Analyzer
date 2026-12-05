"""Bounded extraction for supported résumé formats."""
from io import BytesIO
from pathlib import Path
from zipfile import BadZipFile, ZipFile

from docx import Document
from docx.opc.exceptions import PackageNotFoundError
from docx.table import Table
from docx.text.paragraph import Paragraph
from lxml.etree import XMLSyntaxError
from pypdf import PdfReader
from pypdf.errors import PdfReadError

MAX_FILE = 5 * 1024 * 1024
MAX_TEXT = 60_000
MAX_PDF_PAGES = 20
MAX_DOCX_EXPANDED = 25 * 1024 * 1024


def extract_resume(filename: str, data: bytes) -> tuple[str, dict]:
    suffix = Path(filename).suffix.lower()
    if suffix not in {".pdf", ".docx"}:
        raise ValueError("Upload a PDF or DOCX file.")
    if not data or len(data) > MAX_FILE:
        raise ValueError("Upload a non-empty file no larger than 5 MB.")
    meta = {"format": suffix[1:].upper(), "pages": None, "has_tables": False}
    try:
        if suffix == ".pdf":
            if not data.startswith(b"%PDF-"):
                raise ValueError("The file is not a valid PDF.")
            reader = PdfReader(BytesIO(data))
            if reader.is_encrypted:
                raise ValueError("Remove password protection from the PDF and try again.")
            meta["pages"] = len(reader.pages)
            if meta["pages"] > MAX_PDF_PAGES:
                raise ValueError("PDFs must be 20 pages or fewer.")
            text = "\n".join(page.extract_text() or "" for page in reader.pages)
        else:
            with ZipFile(BytesIO(data)) as archive:
                entries = archive.infolist()
                if len(entries) > 750 or sum(item.file_size for item in entries) > MAX_DOCX_EXPANDED:
                    raise ValueError("The DOCX contains too much embedded content.")
                if "word/document.xml" not in archive.namelist():
                    raise ValueError("The file is not a valid DOCX.")
            document = Document(BytesIO(data))
            meta["has_tables"] = bool(document.tables)
            lines = []
            for block in document.iter_inner_content():
                if isinstance(block, Paragraph):
                    lines.append(block.text)
                elif isinstance(block, Table):
                    for row in block.rows:
                        seen = set()
                        for cell in row.cells:
                            if cell._tc not in seen:
                                seen.add(cell._tc)
                                lines.append(cell.text)
            text = "\n".join(lines)
    except (BadZipFile, PackageNotFoundError, XMLSyntaxError, PdfReadError, KeyError,
            IndexError, OSError, TypeError, RuntimeError) as exc:
        raise ValueError("The document could not be read. Export a fresh copy and try again.") from exc
    text = text.replace("\x00", "").strip()
    if sum(char.isalpha() for char in text) < 40:
        raise ValueError("Too little readable text. Export a text-based PDF or upload a DOCX.")
    if len(text) > MAX_TEXT:
        raise ValueError("The extracted résumé text is longer than 60,000 characters.")
    return text, meta

