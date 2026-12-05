import io
import re
from dataclasses import dataclass, field

import pymupdf
import pdfplumber
import pytesseract
from docx import Document
from PIL import Image


@dataclass
class ExtractedDocument:
    text: str
    headings: list[dict[str, str]] = field(default_factory=list)
    image_pages: list[tuple[str, bytes, str]] = field(default_factory=list)
    unreadable_parts: list[str] = field(default_factory=list)
    tables: list[str] = field(default_factory=list)


def _image_ocr(data: bytes) -> str:
    try:
        return pytesseract.image_to_string(Image.open(io.BytesIO(data))).strip()
    except Exception:
        return ""


def extract_document(filename: str, data: bytes) -> ExtractedDocument:
    suffix = filename.rsplit(".", 1)[-1].lower()
    result = ExtractedDocument(text="")

    if suffix == "pdf":
        pages: list[str] = []
        pdf_document = pymupdf.open(stream=data, filetype="pdf")
        with pdfplumber.open(io.BytesIO(data)) as pdf:
            for index, page in enumerate(pdf.pages, start=1):
                page_text = page.extract_text() or ""
                if page.extract_tables():
                    for table in page.extract_tables():
                        result.tables.append(f"Page {index}: " + "\n".join(
                            " | ".join(str(cell or "") for cell in row) for row in table
                        ))
                if len(page_text.strip()) < 20:
                    pix = pdf_document[index - 1].get_pixmap(matrix=pymupdf.Matrix(1.5, 1.5))
                    image_bytes = pix.tobytes("png")
                    ocr_text = _image_ocr(image_bytes)
                    if ocr_text:
                        page_text = ocr_text
                    result.image_pages.append(("image/png", image_bytes, f"page {index}"))
                    if not page_text.strip():
                        result.unreadable_parts.append(f"page {index}")
                pages.append(f"[Page {index}]\n{page_text}")
        pdf_document.close()
        result.text = "\n\n".join(pages + result.tables)
    elif suffix == "docx":
        doc = Document(io.BytesIO(data))
        lines: list[str] = []
        for paragraph in doc.paragraphs:
            text = paragraph.text.strip()
            if not text:
                continue
            lines.append(text)
            if paragraph.style and paragraph.style.name.startswith("Heading"):
                result.headings.append({"heading": text, "level": paragraph.style.name})
        for table_index, table in enumerate(doc.tables, start=1):
            rows = [" | ".join(cell.text.strip() for cell in row.cells) for row in table.rows]
            result.tables.append(f"[Table {table_index}]\n" + "\n".join(rows))
        result.text = "\n".join(lines + result.tables)
    else:
        image = Image.open(io.BytesIO(data))
        image.thumbnail((2200, 2200))
        output = io.BytesIO()
        image.save(output, format="PNG")
        image_bytes = output.getvalue()
        text = _image_ocr(image_bytes)
        result.text = text
        result.image_pages.append(("image/png", image_bytes, "image"))
        if not text:
            result.unreadable_parts.append("image")

    for line in result.text.splitlines():
        match = re.match(r"^\s*(#{1,6}\s+.+|(?:\d+\.)+\s+.+)$", line)
        if match:
            result.headings.append({"heading": line.strip(), "level": "detected"})
    return result
