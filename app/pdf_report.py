
from io import BytesIO
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    PageBreak,
)


def create_pdf_report(result):
    """Generate a downloadable PDF from actual GeneWeaver results."""

    buffer = BytesIO()

    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=18 * mm,
        leftMargin=18 * mm,
        topMargin=18 * mm,
        bottomMargin=18 * mm,
        title="GeneWeaver DNA Analysis Report",
        author="GeneWeaver",
    )

    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        "ReportTitle",
        parent=styles["Title"],
        alignment=TA_CENTER,
        textColor=colors.HexColor("#17365D"),
        spaceAfter=8,
    )

    heading_style = ParagraphStyle(
        "SectionHeading",
        parent=styles["Heading2"],
        textColor=colors.HexColor("#17365D"),
        spaceBefore=12,
        spaceAfter=7,
    )

    body_style = styles["BodyText"]

    cell_style = ParagraphStyle(
        "TableCell",
        parent=body_style,
        fontSize=7,
        leading=9,
        wordWrap="CJK",
    )

    story = []

    summary = result.get("summary", {})

    # Report title
    story.append(Paragraph(
        "GENEWEAVER",
        title_style,
    ))

    story.append(Paragraph(
        "GPU-Accelerated CRISPR Alignment Engine",
        ParagraphStyle(
            "Subtitle",
            parent=body_style,
            alignment=TA_CENTER,
            spaceAfter=15,
        ),
    ))

    story.append(Paragraph(
        "DNA Sequence Analysis Report",
        heading_style,
    ))

    # Analysis summary
    summary_data = [
        ["Metric", "Result"],
        [
            "Records Processed",
            str(summary.get("records_processed", 0)),
        ],
        [
            "Chunks Aligned",
            str(summary.get("chunks_aligned", 0)),
        ],
        [
            "Guide RNA Matches",
            str(summary.get("guide_matches_found", 0)),
        ],
        [
            "Execution Backends",
            ", ".join(summary.get("alignment_backends", [])) or "None",
        ],
    ]

    summary_table = Table(
        summary_data,
        colWidths=[65 * mm, 95 * mm],
        repeatRows=1,
    )

    summary_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0),
         colors.HexColor("#17365D")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("BACKGROUND", (0, 1), (-1, -1),
         colors.HexColor("#F2F5F9")),
        ("PADDING", (0, 0), (-1, -1), 7),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ]))

    story.append(summary_table)
    story.append(Spacer(1, 12))

    # Individual records
    for record in result.get("records", []):

        story.append(Paragraph(
            f"Record: {escape(str(record.get('record_id', 'Unknown')))}",
            heading_style,
        ))

        story.append(Paragraph(
            f"Description: {escape(str(record.get('description', 'N/A')))}",
            body_style,
        ))

        story.append(Paragraph(
            f"Sequence Length: {record.get('sequence_length', 'N/A')} bp",
            body_style,
        ))

        story.append(Paragraph(
            f"Alignment Backend: {escape(str(record.get('alignment_backend', 'N/A')))}",
            body_style,
        ))

        story.append(Spacer(1, 8))

        # Alignment results
        story.append(Paragraph(
            "Alignment Results",
            styles["Heading3"],
        ))

        alignment_data = [[
            "Chunk",
            "Start",
            "End",
            "Score",
            "Aligned DNA",
            "Aligned Target",
        ]]

        for item in record.get("alignments", []):

            alignment = item.get("alignment", {})

            alignment_data.append([
                str(item.get("chunk_id", "")),
                str(item.get("start", "")),
                str(item.get("end", "")),
                str(alignment.get("score", "")),
                Paragraph(
                    escape(str(alignment.get("aligned_sequence1", ""))),
                    cell_style,
                ),
                Paragraph(
                    escape(str(alignment.get("aligned_sequence2", ""))),
                    cell_style,
                ),
            ])

        if len(alignment_data) > 1:

            alignment_table = Table(
                alignment_data,
                colWidths=[
                    15 * mm,
                    15 * mm,
                    15 * mm,
                    15 * mm,
                    48 * mm,
                    48 * mm,
                ],
                repeatRows=1,
            )

            alignment_table.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0),
                 colors.HexColor("#305496")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 7),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
                ("PADDING", (0, 0), (-1, -1), 5),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ]))

            story.append(alignment_table)

        else:
            story.append(Paragraph(
                "No alignment results available.",
                body_style,
            ))

        # Guide RNA matches
        story.append(Spacer(1, 10))

        story.append(Paragraph(
            "Guide RNA Matches",
            styles["Heading3"],
        ))

        matches = record.get("guide_matches", [])

        if matches:

            guide_data = [[
                "Start",
                "End",
                "Strand",
                "Matched Sequence",
            ]]

            for match in matches:
                guide_data.append([
                    str(match.get("start", "")),
                    str(match.get("end", "")),
                    str(match.get("strand", "")),
                    str(match.get("matched_sequence", "")),
                ])

            guide_table = Table(
                guide_data,
                colWidths=[30 * mm, 30 * mm, 35 * mm, 60 * mm],
                repeatRows=1,
            )

            guide_table.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0),
                 colors.HexColor("#548235")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
                ("PADDING", (0, 0), (-1, -1), 6),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
            ]))

            story.append(guide_table)

        else:
            story.append(Paragraph(
                "No guide RNA matches found.",
                body_style,
            ))

        story.append(Spacer(1, 15))

    # Report footer
    story.append(Spacer(1, 10))

    story.append(Paragraph(
        "End of GeneWeaver Analysis Report",
        ParagraphStyle(
            "FooterText",
            parent=body_style,
            alignment=TA_CENTER,
            textColor=colors.grey,
        ),
    ))

    document.build(story)

    return buffer.getvalue()
