from io import BytesIO

import pdfplumber
from docx import Document
from docx.enum.section import WD_ORIENT

from app.exports import to_docx, to_markdown, to_pdf
from app.schemas import ChangeLogEntry, ConsolidatedOutput, ConsolidatedRequirement, OpenItem


def report():
    return ConsolidatedOutput(
        title="Sample PRD",
        version="1.0",
        status="Draft",
        date="2026-01-01",
        scope_note="Sample & scope",
        executive_summary="Summary with <angle brackets>.",
        sections=[{"heading": "Goals", "content": "Improve clarity."}],
        requirements=[],
        open_items=[],
        change_log=[],
        traceability=[],
        unresolved_conflicts=[],
        readiness_note="Needs stakeholder review.",
    )


def test_markdown_export_contains_specification_sections():
    result = to_markdown(report())
    assert "# Sample PRD" in result
    assert "## Open Items / TBD" in result
    assert "## Readiness Note" in result


def test_markdown_export_escapes_table_cells():
    sample = report()
    sample.open_items = [OpenItem(id="TBD-1", item="Route | status", clarification_question="Which route?\nConfirm with team.")]
    sample.change_log = [ChangeLogEntry(id="REQ-1", original="A | B", final="A", reason="Split\ninto two items")]
    sample.traceability = [{"requirement": "REQ-1 | REQ-2", "source_location": "Page 1\nSection 2"}]

    result = to_markdown(sample)

    assert "Route \\| status" in result
    assert "A \\| B" in result
    assert "REQ-1 \\| REQ-2" in result
    assert "Which route?<br>Confirm with team." in result


def test_docx_and_pdf_exports_are_generated():
    assert to_docx(report()).startswith(b"PK")
    assert to_pdf(report()).startswith(b"%PDF")


def test_docx_and_pdf_keep_long_requirement_readable():
    sample = report()
    sample.requirements = [ConsolidatedRequirement(
        id="REQ-LONG",
        requirement="The service shall preserve a traceable audit record for every approved change. " * 8,
        modal="shall",
        moscow="Must",
        type="NFR",
        source="Page 2, Audit Requirements",
        verification_method="Test",
        tbd=False,
    )]

    docx = Document(BytesIO(to_docx(sample)))
    assert docx.sections[0].orientation == WD_ORIENT.LANDSCAPE
    docx_table_text = " ".join(cell.text for table in docx.tables for row in table.rows for cell in row.cells)
    assert "REQ-LONG" in docx_table_text
    assert "traceable audit record" in docx_table_text

    with pdfplumber.open(BytesIO(to_pdf(sample))) as pdf:
        pdf_text = " ".join(page.extract_text() or "" for page in pdf.pages)
    assert "REQ-LONG" in pdf_text
    assert "traceable audit record" in pdf_text
