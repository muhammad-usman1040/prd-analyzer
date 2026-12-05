import io
from datetime import date
from xml.sax.saxutils import escape

from docx import Document
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app.schemas import ConsolidatedOutput


def to_markdown(report: ConsolidatedOutput) -> str:
    lines = [
        f"# {report.title}",
        "",
        f"**Version:** {report.version}  ",
        f"**Status:** {report.status}  ",
        f"**Date:** {report.date or date.today().isoformat()}  ",
        f"**Scope:** {report.scope_note}",
        "",
        "## Executive Summary",
        "",
        report.executive_summary,
    ]
    for section in report.sections:
        title = str(section.get("heading", section.get("title", "Section")))
        body = section.get("content", section.get("text", ""))
        lines += ["", f"## {title}", "", str(body)]
    lines += ["", "## Requirements", "", "| ID | Requirement | Modal | MoSCoW | Type | Source | Verification | TBD |",
              "|---|---|---|---|---|---|---|---|"]
    for item in report.requirements:
        values = [item.id, item.requirement, item.modal or "—", item.moscow, item.type,
                  item.source, item.verification_method, "Yes" if item.tbd else "No"]
        lines.append("| " + " | ".join(value.replace("|", "\\|").replace("\n", " ") for value in values) + " |")
    lines += ["", "## Open Items / TBD", "", "| ID | Item | Clarification question |", "|---|---|---|"]
    for item in report.open_items:
        lines.append(f"| {item.id} | {item.item} | {item.clarification_question} |")
    lines += ["", "## Change Log", "", "| ID | Original | Final | Reason |", "|---|---|---|---|"]
    for item in report.change_log:
        lines.append(f"| {item.id} | {item.original} | {item.final} | {item.reason} |")
    lines += ["", "## Traceability", "", "| Requirement | Source location |", "|---|---|"]
    for item in report.traceability:
        lines.append(f"| {item.get('requirement', '')} | {item.get('source_location', '')} |")
    lines += ["", "## Unresolved Conflicts", ""]
    lines.extend(f"- {conflict}" for conflict in report.unresolved_conflicts)
    lines += ["", "## Readiness Note", "", report.readiness_note, ""]
    return "\n".join(lines)


def to_docx(report: ConsolidatedOutput) -> bytes:
    doc = Document()
    doc.add_heading(report.title, 0)
    doc.add_paragraph(f"Version: {report.version} | Status: {report.status} | Date: {report.date}")
    doc.add_paragraph(f"Scope: {report.scope_note}")
    doc.add_heading("Executive Summary", level=1)
    doc.add_paragraph(report.executive_summary)
    for section in report.sections:
        doc.add_heading(str(section.get("heading", section.get("title", "Section"))), level=1)
        doc.add_paragraph(str(section.get("content", section.get("text", ""))))
    doc.add_heading("Requirements", level=1)
    _add_table(doc, ["ID", "Requirement", "Modal", "MoSCoW", "Type", "Source", "Verification", "TBD"],
               [[r.id, r.requirement, r.modal or "", r.moscow, r.type, r.source, r.verification_method, str(r.tbd)]
                for r in report.requirements])
    doc.add_heading("Open Items / TBD", level=1)
    _add_table(doc, ["ID", "Item", "Clarification question"],
               [[i.id, i.item, i.clarification_question] for i in report.open_items])
    doc.add_heading("Change Log", level=1)
    _add_table(doc, ["ID", "Original", "Final", "Reason"],
               [[i.id, i.original, i.final, i.reason] for i in report.change_log])
    doc.add_heading("Traceability", level=1)
    _add_table(doc, ["Requirement", "Source location"],
               [[str(i.get("requirement", "")), str(i.get("source_location", ""))] for i in report.traceability])
    doc.add_heading("Unresolved Conflicts", level=1)
    for conflict in report.unresolved_conflicts:
        doc.add_paragraph(conflict, style="List Bullet")
    doc.add_heading("Readiness Note", level=1)
    doc.add_paragraph(report.readiness_note)
    output = io.BytesIO()
    doc.save(output)
    return output.getvalue()


def _add_table(doc: Document, headers: list[str], rows: list[list[str]]) -> None:
    table = doc.add_table(rows=1, cols=len(headers))
    table.style = "Light Shading Accent 1"
    for cell, value in zip(table.rows[0].cells, headers):
        cell.text = value
    for row in rows:
        cells = table.add_row().cells
        for cell, value in zip(cells, row):
            cell.text = value


def to_pdf(report: ConsolidatedOutput) -> bytes:
    output = io.BytesIO()
    styles = getSampleStyleSheet()
    story = [
        Paragraph(escape(report.title), styles["Title"]),
        Paragraph(escape(f"Version: {report.version} | Status: {report.status} | Date: {report.date}"), styles["Normal"]),
        Paragraph(escape(f"Scope: {report.scope_note}"), styles["Normal"]),
        Spacer(1, 10),
        Paragraph("Executive Summary", styles["Heading1"]),
        Paragraph(escape(report.executive_summary), styles["BodyText"]),
    ]
    for section in report.sections:
        story += [
            Paragraph(escape(str(section.get("heading", section.get("title", "Section")))), styles["Heading1"]),
            Paragraph(escape(str(section.get("content", section.get("text", "")))), styles["BodyText"]),
        ]
    data = [["ID", "Requirement", "Modal", "MoSCoW", "Type", "Source", "Verify", "TBD"]]
    data += [[r.id, r.requirement, r.modal or "-", r.moscow, r.type, r.source, r.verification_method, str(r.tbd)]
             for r in report.requirements]
    table = Table(data, colWidths=[34, 250, 40, 60, 35, 100, 65, 25], repeatRows=1, hAlign="LEFT")
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#183153")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.3, colors.grey),
        ("FONTSIZE", (0, 0), (-1, -1), 7),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#eef3f8")]),
    ]))
    story += [Paragraph("Requirements", styles["Heading1"]), table]
    for title, entries in [
        ("Open Items / TBD", [[i.id, i.item, i.clarification_question] for i in report.open_items]),
        ("Change Log", [[i.id, i.original, i.final, i.reason] for i in report.change_log]),
        ("Traceability", [[str(i.get("requirement", "")), str(i.get("source_location", ""))]
                          for i in report.traceability]),
    ]:
        story.append(Paragraph(title, styles["Heading1"]))
        if entries:
            story.append(Table([[str(value) for value in row] for row in entries],
                               repeatRows=0, style=TableStyle([("GRID", (0, 0), (-1, -1), 0.3, colors.grey),
                                                              ("FONTSIZE", (0, 0), (-1, -1), 8)])))
    story += [Paragraph("Unresolved Conflicts", styles["Heading1"])]
    story.extend(Paragraph(escape(f"- {conflict}"), styles["BodyText"]) for conflict in report.unresolved_conflicts)
    story += [Paragraph("Readiness Note", styles["Heading1"]), Paragraph(escape(report.readiness_note), styles["BodyText"])]
    SimpleDocTemplate(output, pagesize=landscape(A4), rightMargin=32, leftMargin=32, topMargin=36, bottomMargin=36).build(story)
    return output.getvalue()
