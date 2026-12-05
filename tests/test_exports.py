from app.exports import to_docx, to_markdown, to_pdf
from app.schemas import ConsolidatedOutput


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


def test_docx_and_pdf_exports_are_generated():
    assert to_docx(report()).startswith(b"PK")
    assert to_pdf(report()).startswith(b"%PDF")
