from datetime import datetime
from io import BytesIO
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    HRFlowable,
    KeepTogether,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)


INK = colors.HexColor("#20302c")
MUTED = colors.HexColor("#64736c")
GREEN = colors.HexColor("#183e38")
TEAL = colors.HexColor("#287267")
LINE = colors.HexColor("#dce4df")
PALE = colors.HexColor("#f2f6f3")
WARNING = colors.HexColor("#fbf5e9")


def _text(value):
    return escape(str(value if value is not None else "")).replace("\n", "<br/>")


def _paragraph(value, style):
    return Paragraph(_text(value), style)


def _markup(value, style):
    return Paragraph(str(value), style)


def _footer(canvas, document, case_id):
    canvas.saveState()
    canvas.setStrokeColor(LINE)
    canvas.line(15 * mm, 13 * mm, A4[0] - 15 * mm, 13 * mm)
    canvas.setFont("Helvetica", 7.5)
    canvas.setFillColor(MUTED)
    canvas.drawString(15 * mm, 8.5 * mm, f"MediBridge | Research prototype | {case_id}")
    canvas.drawRightString(A4[0] - 15 * mm, 8.5 * mm, f"Page {document.page}")
    canvas.restoreState()


def create_case_pdf(record):
    output = BytesIO()
    case_id = str(record.get("id") or "Not available")
    if record.get("demo_only") and case_id.startswith("DEMO-"):
        case_id = f"Preview-{case_id.removeprefix('DEMO-')}"
    document = SimpleDocTemplate(
        output,
        pagesize=A4,
        rightMargin=16 * mm,
        leftMargin=16 * mm,
        topMargin=16 * mm,
        bottomMargin=19 * mm,
        title=f"MediBridge coding review - {case_id}",
        author="MediBridge",
    )
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(
        name="ReportBrand", parent=styles["Normal"], fontName="Helvetica-Bold",
        fontSize=11, leading=14, textColor=GREEN,
    ))
    styles.add(ParagraphStyle(
        name="ReportSubtitle", parent=styles["Normal"], fontSize=8,
        leading=10, textColor=MUTED,
    ))
    styles.add(ParagraphStyle(
        name="ReportTitle", parent=styles["Title"], fontName="Helvetica-Bold",
        fontSize=22, leading=26, alignment=TA_LEFT, textColor=GREEN,
        spaceBefore=12, spaceAfter=3,
    ))
    styles.add(ParagraphStyle(
        name="SectionTitle", parent=styles["Heading2"], fontName="Helvetica-Bold",
        fontSize=13, leading=16, textColor=GREEN, spaceBefore=13, spaceAfter=6,
        keepWithNext=True,
    ))
    styles.add(ParagraphStyle(
        name="CodeTitle", parent=styles["Heading3"], fontName="Helvetica-Bold",
        fontSize=10.5, leading=13, textColor=INK, spaceBefore=5, spaceAfter=5,
    ))
    styles.add(ParagraphStyle(
        name="BodySmall", parent=styles["BodyText"], fontSize=8.5,
        leading=12, textColor=INK, spaceAfter=4,
    ))
    styles.add(ParagraphStyle(
        name="MutedSmall", parent=styles["BodyText"], fontSize=7.5,
        leading=10, textColor=MUTED,
    ))
    styles.add(ParagraphStyle(
        name="Label", parent=styles["BodyText"], fontName="Helvetica-Bold",
        fontSize=7.5, leading=9, textColor=MUTED,
    ))
    styles.add(ParagraphStyle(
        name="CodeValue", parent=styles["BodyText"], fontName="Courier-Bold",
        fontSize=12, leading=14, textColor=GREEN,
    ))
    styles.add(ParagraphStyle(
        name="Score", parent=styles["BodyText"], fontName="Helvetica-Bold",
        fontSize=8, leading=10, alignment=TA_RIGHT, textColor=TEAL,
    ))
    styles.add(ParagraphStyle(
        name="Notice", parent=styles["BodyText"], fontSize=8.5,
        leading=12, textColor=INK, spaceAfter=0,
    ))
    styles.add(ParagraphStyle(
        name="RightSmall", parent=styles["BodyText"], fontSize=7.5,
        leading=10, alignment=TA_RIGHT, textColor=MUTED,
    ))

    recommendations = record.get("recommendations")
    recommendations = recommendations if isinstance(recommendations, list) else []
    gaps = record.get("gaps")
    gaps = gaps if isinstance(gaps, list) else []
    extracted = record.get("extracted")
    extracted = extracted if isinstance(extracted, dict) else {}
    context = record.get("clinical_context")
    context = context if isinstance(context, dict) else {}
    mentions = context.get("mentions") or extracted.get("context") or []
    mentions = [item for item in mentions if isinstance(item, dict)]

    counts = {"ICD-10-CM": 0, "HCPCS": 0}
    for item in recommendations:
        code_type = str(item.get("type") or "").upper()
        if "ICD" in code_type:
            counts["ICD-10-CM"] += 1
        elif "HCPCS" in code_type:
            counts["HCPCS"] += 1

    story = []
    brand = Table(
        [[
            _paragraph("MB", styles["ReportBrand"]),
            [
                _paragraph("MediBridge", styles["ReportBrand"]),
                _paragraph("Medical Coding Workspace", styles["ReportSubtitle"]),
            ],
            _paragraph("CODING REVIEW REPORT", styles["RightSmall"]),
        ]],
        colWidths=[12 * mm, 90 * mm, 76 * mm],
    )
    brand.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (0, 0), GREEN),
        ("TEXTCOLOR", (0, 0), (0, 0), colors.white),
        ("ALIGN", (0, 0), (0, 0), "CENTER"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    story.extend([brand, HRFlowable(width="100%", thickness=1.5, color=TEAL, spaceBefore=10)])
    story.append(_paragraph("Document coding review", styles["ReportTitle"]))
    story.append(_paragraph(record.get("document_name") or "Clinical text", styles["ReportSubtitle"]))
    created = record.get("created_at")
    try:
        created = datetime.fromisoformat(str(created)).astimezone().strftime("%Y-%m-%d %H:%M %Z")
    except (TypeError, ValueError):
        created = "Not available"
    metadata = [
        [
            _paragraph("CASE ID", styles["Label"]),
            _paragraph("STATUS", styles["Label"]),
            _paragraph("SUBMITTED", styles["Label"]),
        ],
        [
            _paragraph(case_id, styles["BodySmall"]),
            _paragraph(record.get("status") or "Pending", styles["BodySmall"]),
            _paragraph(created, styles["BodySmall"]),
        ],
    ]
    metadata_table = Table(metadata, colWidths=[55 * mm, 55 * mm, 68 * mm])
    metadata_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), PALE),
        ("BOX", (0, 0), (-1, -1), 0.5, LINE),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    story.extend([Spacer(1, 8), metadata_table])

    notice = Table([[
        _markup(
            "<b>Research-use coding candidates - not a complete or approved code set.</b><br/>"
            "This report includes every candidate returned by MediBridge for this document. "
            "Automated matching may miss required codes or include irrelevant candidates; "
            "it does not determine all codes required for the document. A qualified coder "
            "must review the entire source, verify code selection and sequencing against "
            "current official references and applicable rules, and make the final decision. "
            "Match scores are not probabilities of coding accuracy.",
            styles["Notice"],
        )
    ]], colWidths=[178 * mm])
    notice.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), WARNING),
        ("BOX", (0, 0), (-1, -1), 0.7, colors.HexColor("#d9b66f")),
        ("LINEBEFORE", (0, 0), (0, 0), 3, colors.HexColor("#99601d")),
        ("LEFTPADDING", (0, 0), (-1, -1), 9),
        ("RIGHTPADDING", (0, 0), (-1, -1), 9),
        ("TOPPADDING", (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
    ]))
    story.extend([Spacer(1, 10), notice, _paragraph("Review summary", styles["SectionTitle"])])
    summary_cells = []
    for value, label in (
        (counts["ICD-10-CM"], "ICD-10-CM candidates"),
        (counts["HCPCS"], "HCPCS candidates"),
        (len(recommendations), "Total candidates"),
        (len(gaps), "Review flags"),
    ):
        summary_cells.append([
            _markup(f"<b>{value}</b>", styles["ReportBrand"]),
            _paragraph(label, styles["MutedSmall"]),
        ])
    summary = Table([summary_cells], colWidths=[44.5 * mm] * 4)
    summary.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), PALE),
        ("BOX", (0, 0), (-1, -1), 0.5, LINE),
        ("INNERGRID", (0, 0), (-1, -1), 0.5, LINE),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 7),
        ("RIGHTPADDING", (0, 0), (-1, -1), 7),
        ("TOPPADDING", (0, 0), (-1, -1), 7),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
    ]))
    story.append(summary)

    if gaps:
        story.append(_paragraph("Items requiring coder attention", styles["SectionTitle"]))
        for gap in gaps:
            story.append(_paragraph(f"- {gap}", styles["BodySmall"]))

    story.append(_paragraph("Extracted information", styles["SectionTitle"]))
    extracted_rows = []
    for key, values in extracted.items():
        if key == "context":
            continue
        display_values = values if isinstance(values, list) else [values]
        display_values = [value for value in display_values if isinstance(value, (str, int, float))]
        value_text = ", ".join(str(value) for value in display_values) or "None identified"
        extracted_rows.append([
            _paragraph(str(key).replace("_", " ").title(), styles["Label"]),
            _paragraph(value_text, styles["BodySmall"]),
        ])
    if extracted_rows:
        extracted_table = Table(extracted_rows, colWidths=[42 * mm, 136 * mm], hAlign="LEFT")
        extracted_table.setStyle(TableStyle([
            ("BOX", (0, 0), (-1, -1), 0.5, LINE),
            ("INNERGRID", (0, 0), (-1, -1), 0.4, LINE),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("BACKGROUND", (0, 0), (0, -1), PALE),
            ("LEFTPADDING", (0, 0), (-1, -1), 7),
            ("RIGHTPADDING", (0, 0), (-1, -1), 7),
            ("TOPPADDING", (0, 0), (-1, -1), 5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ]))
        story.append(extracted_table)
    else:
        story.append(_paragraph("No structured information was returned.", styles["BodySmall"]))

    story.append(_paragraph("Document findings", styles["SectionTitle"]))
    if mentions:
        for mention in mentions:
            title = mention.get("text") or "Clinical mention"
            metadata_text = " · ".join(str(value) for value in (
                mention.get("category"), mention.get("assertion"), mention.get("experiencer")
            ) if value)
            detail = [f"<b>{_text(title)}</b>"]
            if metadata_text:
                detail.append(_text(metadata_text))
            if mention.get("evidence"):
                detail.append(_text(mention["evidence"]))
            if mention.get("start") is not None and mention.get("end") is not None:
                detail.append(f"Source characters {_text(mention['start'])}-{_text(mention['end'])}")
            story.append(_markup("<br/>".join(detail), styles["BodySmall"]))
    else:
        story.append(_paragraph("No structured clinical mentions were returned.", styles["BodySmall"]))

    grouped = {}
    for recommendation in recommendations:
        code_type = str(recommendation.get("type") or "Other candidates")
        group = "ICD-10-CM" if "ICD" in code_type.upper() else (
            "HCPCS" if "HCPCS" in code_type.upper() else "Other candidates"
        )
        grouped.setdefault(group, []).append(recommendation)
    story.append(_paragraph("Catalog-backed code candidates", styles["SectionTitle"]))
    story.append(_paragraph(
        "All candidates returned for this case are listed below, grouped by catalog. "
        "Review every item; do not treat this list as exhaustive.",
        styles["MutedSmall"],
    ))
    if not recommendations:
        story.append(_paragraph(
            "No catalog-backed candidates were returned. This does not establish that no codes are required.",
            styles["BodySmall"],
        ))
    for group_name in ("ICD-10-CM", "HCPCS", "Other candidates"):
        items = grouped.get(group_name, [])
        if not items:
            continue
        story.append(_paragraph(f"{group_name} ({len(items)})", styles["SectionTitle"]))
        for index, item in enumerate(items, start=1):
            confidence = item.get("confidence")
            if confidence is None:
                confidence = item.get("retrieval_score")
            try:
                score = max(0, min(100, round(float(confidence or 0) * 100)))
            except (TypeError, ValueError):
                score = 0
            heading = Table([[
                _paragraph(f"{index:02d}", styles["MutedSmall"]),
                _paragraph(group_name, styles["Label"]),
                _paragraph(item.get("code") or "Code unavailable", styles["CodeValue"]),
                _paragraph(f"{score}% text match", styles["Score"]),
            ]], colWidths=[10 * mm, 33 * mm, 78 * mm, 57 * mm])
            heading.setStyle(TableStyle([
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("LEFTPADDING", (0, 0), (-1, -1), 4),
                ("RIGHTPADDING", (0, 0), (-1, -1), 4),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ("BACKGROUND", (0, 0), (-1, -1), PALE),
            ]))
            story.append(KeepTogether([
                heading,
                _paragraph(item.get("description") or "Description unavailable", styles["CodeTitle"]),
                _markup("<b>Supporting text</b>", styles["Label"]),
                _paragraph(item.get("evidence") or "No matching excerpt provided.", styles["BodySmall"]),
            ]))
            source = item.get("source") or {}
            source_values = [
                source.get("catalog_type") or item.get("type"),
                source.get("catalog_version") or item.get("catalog_version"),
                source.get("source_file") or item.get("source_file"),
                source.get("source_location") or item.get("source_location"),
            ]
            source_text = " · ".join(str(value) for value in source_values if value)
            story.append(_markup(
                f"<b>Reference:</b> {_text(source_text or 'Catalog reference not provided')}",
                styles["MutedSmall"],
            ))
            for instruction in item.get("instructions") or []:
                story.append(_markup(
                    f"- <b>{_text(instruction.get('type') or 'Note')}:</b> "
                    f"{_text(instruction.get('text') or '')}",
                    styles["BodySmall"],
                ))
            validation = item.get("validation") or {}
            if validation.get("status"):
                story.append(_markup(
                    f"<b>Catalog rule check:</b> {_text(validation['status'])}",
                    styles["BodySmall"],
                ))
            for flag in validation.get("flags") or []:
                story.append(_paragraph(f"- {flag}", styles["BodySmall"]))
            story.append(Spacer(1, 7))

    story.extend([
        Spacer(1, 10),
        HRFlowable(width="100%", thickness=0.6, color=LINE),
        _paragraph(
            "Generated locally by MediBridge. Research prototype only; not for clinical decisions.",
            styles["MutedSmall"],
        ),
    ])
    document.build(
        story,
        onFirstPage=lambda canvas, doc: _footer(canvas, doc, case_id),
        onLaterPages=lambda canvas, doc: _footer(canvas, doc, case_id),
    )
    return output.getvalue()
