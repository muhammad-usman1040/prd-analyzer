import io
from html import escape as html_escape
from datetime import date

from docx import Document
from docx.enum.section import WD_ORIENT
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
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
    lines += ["", "## Requirements", ""]
    lines.extend(_markdown_table(
        ["ID", "Requirement", "Modal", "MoSCoW", "Type", "Source", "Verification", "TBD"],
        [[r.id, r.requirement, r.modal or "-", r.moscow, r.type, r.source,
          r.verification_method, "Yes" if r.tbd else "No"] for r in report.requirements],
    ))
    lines += ["", "## Open Items / TBD", ""]
    lines.extend(_markdown_table(
        ["ID", "Item", "Clarification question"],
        [[item.id, item.item, item.clarification_question] for item in report.open_items],
    ))
    lines += ["", "## Change Log", ""]
    lines.extend(_markdown_table(
        ["ID", "Original", "Final", "Reason"],
        [[item.id, item.original, item.final, item.reason] for item in report.change_log],
    ))
    lines += ["", "## Traceability", ""]
    lines.extend(_markdown_table(
        ["Requirement", "Source location"],
        [[item.get("requirement", ""), item.get("source_location", "")]
         for item in report.traceability],
    ))
    lines += ["", "## Unresolved Conflicts", ""]
    lines.extend(f"- {conflict}" for conflict in report.unresolved_conflicts)
    lines += ["", "## Readiness Note", "", report.readiness_note, ""]
    return "\n".join(lines)


def _markdown_cell(value: object) -> str:
    text = html_escape(str(value), quote=False).replace("|", r"\|")
    return text.replace("\r\n", "\n").replace("\r", "\n").replace("\n", "<br>")


def _markdown_table(headers: list[str], rows: list[list[object]]) -> list[str]:
    if not rows:
        return ["_None reported._"]
    lines = ["| " + " | ".join(_markdown_cell(value) for value in headers) + " |",
             "| " + " | ".join("---" for _ in headers) + " |"]
    lines.extend("| " + " | ".join(_markdown_cell(value) for value in row) + " |" for row in rows)
    return lines


def to_docx(report: ConsolidatedOutput) -> bytes:
    doc = Document()
    doc_section = doc.sections[0]
    doc_section.orientation = WD_ORIENT.LANDSCAPE
    doc_section.page_width, doc_section.page_height = doc_section.page_height, doc_section.page_width
    doc_section.top_margin = Inches(0.65)
    doc_section.bottom_margin = Inches(0.65)
    doc_section.left_margin = Inches(0.7)
    doc_section.right_margin = Inches(0.7)
    normal = doc.styles["Normal"]
    normal.font.name = "Aptos"
    normal.font.size = Pt(10)
    normal.font.color.rgb = RGBColor(35, 48, 52)

    doc.add_heading(report.title, 0)
    doc.add_paragraph(f"Version: {report.version} | Status: {report.status} | Date: {report.date}")
    doc.add_paragraph(f"Scope: {report.scope_note}")
    doc.add_heading("Executive Summary", level=1)
    doc.add_paragraph(report.executive_summary)
    for section in report.sections:
        doc.add_heading(str(section.get("heading", section.get("title", "Section"))), level=1)
        _add_docx_body(doc, str(section.get("content", section.get("text", ""))))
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
    footer = doc_section.footer.paragraphs[0]
    footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
    footer.add_run(f"PRD Analyzer  |  {report.date}  |  {report.status}").font.size = Pt(8)
    output = io.BytesIO()
    doc.save(output)
    return output.getvalue()


def _add_docx_body(doc: Document, text: str) -> None:
    for paragraph in text.split("\n\n"):
        if paragraph.strip():
            doc.add_paragraph(paragraph.strip())


def _add_table(doc: Document, headers: list[str], rows: list[list[str]]) -> None:
    if not rows:
        doc.add_paragraph("None reported.", style="Caption")
        return
    table = doc.add_table(rows=1, cols=len(headers))
    table.style = "Table Grid"
    table.autofit = True
    header_properties = table.rows[0]._tr.get_or_add_trPr()
    header_marker = OxmlElement("w:tblHeader")
    header_marker.set(qn("w:val"), "true")
    header_properties.append(header_marker)
    for cell, value in zip(table.rows[0].cells, headers):
        cell.text = value
        cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
        shading = OxmlElement("w:shd")
        shading.set(qn("w:fill"), "1E5B56")
        cell._tc.get_or_add_tcPr().append(shading)
        for run in cell.paragraphs[0].runs:
            run.bold = True
            run.font.color.rgb = RGBColor(255, 255, 255)
    for row in rows:
        cells = table.add_row().cells
        for cell, value in zip(cells, row):
            cell.text = value
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.TOP


def to_pdf(report: ConsolidatedOutput) -> bytes:
    output = io.BytesIO()
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name="ReportTitle", parent=styles["Title"], textColor=colors.HexColor("#173b3b"),
                              fontName="Helvetica-Bold", fontSize=23, leading=27, spaceAfter=8))
    styles.add(ParagraphStyle(name="ReportHeading", parent=styles["Heading1"], textColor=colors.HexColor("#1e5b56"),
                              fontName="Helvetica-Bold", fontSize=14, leading=18, spaceBefore=12, spaceAfter=6,
                              keepWithNext=True))
    styles.add(ParagraphStyle(name="ReportBody", parent=styles["BodyText"], fontName="Helvetica", fontSize=9.5,
                              leading=14, textColor=colors.HexColor("#293638"), spaceAfter=5))
    styles.add(ParagraphStyle(name="TableCell", parent=styles["BodyText"], fontName="Helvetica", fontSize=7.5,
                              leading=9.5, splitLongWords=True))
    styles.add(ParagraphStyle(name="TableHeader", parent=styles["TableCell"], fontName="Helvetica-Bold",
                              textColor=colors.white))
    story = [
        Paragraph(_pdf_text(report.title), styles["ReportTitle"]),
        Paragraph(_pdf_text(f"Version: {report.version}  |  Status: {report.status}  |  Date: {report.date}"), styles["ReportBody"]),
        Paragraph(_pdf_text(f"Scope: {report.scope_note}"), styles["ReportBody"]),
        Spacer(1, 10),
        Paragraph("Executive Summary", styles["ReportHeading"]),
        Paragraph(_pdf_text(report.executive_summary), styles["ReportBody"]),
    ]
    for section in report.sections:
        story += [
            Paragraph(_pdf_text(str(section.get("heading", section.get("title", "Section")))), styles["ReportHeading"]),
            Paragraph(_pdf_text(str(section.get("content", section.get("text", "")))), styles["ReportBody"]),
        ]
    requirement_widths = [55, 270, 48, 68, 38, 135, 109, 32]
    _add_pdf_table(story, "Requirements", ["ID", "Requirement", "Modal", "MoSCoW", "Type", "Source", "Verify", "TBD"],
                   [[r.id, r.requirement, r.modal or "-", r.moscow, r.type, r.source, r.verification_method, str(r.tbd)]
                    for r in report.requirements], styles, requirement_widths)
    for title, headers, entries in [
        ("Open Items / TBD", ["ID", "Item", "Clarification question"],
         [[i.id, i.item, i.clarification_question] for i in report.open_items]),
        ("Change Log", ["ID", "Original", "Final", "Reason"],
         [[i.id, i.original, i.final, i.reason] for i in report.change_log]),
        ("Traceability", ["Requirement", "Source location"],
         [[str(i.get("requirement", "")), str(i.get("source_location", ""))] for i in report.traceability]),
    ]:
        _add_pdf_table(story, title, headers, entries, styles)
    story.append(Paragraph("Unresolved Conflicts", styles["ReportHeading"]))
    if report.unresolved_conflicts:
        story.extend(Paragraph("- " + _pdf_text(conflict), styles["ReportBody"])
                     for conflict in report.unresolved_conflicts)
    else:
        story.append(Paragraph("None reported.", styles["ReportBody"]))
    story += [Paragraph("Readiness Note", styles["ReportHeading"]),
              Paragraph(_pdf_text(report.readiness_note), styles["ReportBody"])]
    page_width = landscape(A4)[0]

    def draw_footer(canvas, document):
        canvas.saveState()
        canvas.setStrokeColor(colors.HexColor("#d6dfdc"))
        canvas.line(36, 27, page_width - 36, 27)
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(colors.HexColor("#62716f"))
        canvas.drawString(36, 15, "PRD Analyzer")
        canvas.drawRightString(page_width - 36, 15, f"Page {document.page}")
        canvas.restoreState()

    SimpleDocTemplate(output, pagesize=landscape(A4), rightMargin=36, leftMargin=36,
                      topMargin=32, bottomMargin=40).build(story, onFirstPage=draw_footer, onLaterPages=draw_footer)
    return output.getvalue()


def _pdf_text(value: object) -> str:
    return html_escape(str(value)).replace("\r\n", "\n").replace("\r", "\n").replace("\n", "<br/>")


def _add_pdf_table(story, title: str, headers: list[str], rows: list[list[object]], styles,
                   col_widths: list[int] | None = None) -> None:
    story.append(Paragraph(html_escape(title), styles["ReportHeading"]))
    if not rows:
        story.append(Paragraph("None reported.", styles["ReportBody"]))
        return
    data = [[Paragraph(_pdf_text(value), styles["TableHeader"]) for value in headers]]
    data.extend([[Paragraph(_pdf_text(value), styles["TableCell"]) for value in row] for row in rows])
    table = Table(data, colWidths=col_widths, repeatRows=1, hAlign="LEFT", splitByRow=1)
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1e5b56")),
        ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#cbd6d2")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f0f5f3")]),
    ]))
    story.append(table)
    story.append(Spacer(1, 6))
