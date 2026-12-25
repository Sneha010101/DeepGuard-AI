import io
import json

from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle
)


NAVY = colors.HexColor("#10283B")
TEAL = colors.HexColor("#0F766E")
LIGHT = colors.HexColor("#F1F5F9")


def generate_pdf(report):

    buffer = io.BytesIO()

    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=40,
        leftMargin=40,
        topMargin=40,
        bottomMargin=40,
        title="DeepGuard AI Report",
        author="DeepGuard AI"
    )

    styles = getSampleStyleSheet()

    styles["Title"].textColor = NAVY
    styles["Heading2"].textColor = TEAL

    story = []

    def paragraph(value):

        return Paragraph(
            escape(str(value)),
            styles["BodyText"]
        )

    def add_table(rows):

        table = Table(
            [
                [paragraph(key), paragraph(value)]
                for key, value in rows
            ],
            colWidths=[155, 340],
            hAlign="LEFT"
        )

        table.setStyle(TableStyle([

            ("BACKGROUND", (0, 0), (0, -1), LIGHT),

            ("VALIGN", (0, 0), (-1, -1), "TOP"),

            ("GRID", (0, 0), (-1, -1),
             0.4, colors.HexColor("#CBD5E1")),

            ("LEFTPADDING", (0, 0), (-1, -1), 10),

            ("RIGHTPADDING", (0, 0), (-1, -1), 10),

            ("TOPPADDING", (0, 0), (-1, -1), 8),

            ("BOTTOMPADDING", (0, 0), (-1, -1), 8)
        ]))

        story.append(table)
        story.append(Spacer(1, 15))

    story.append(
        Paragraph("DeepGuard AI", styles["Title"])
    )

    story.append(paragraph(
        "AI-Based Deepfake and Synthetic "
        "Face Detection System"
    ))

    story.append(Spacer(1, 20))

    story.append(
        Paragraph(
            "DIGITAL AUTHENTICITY REPORT",
            styles["Heading2"]
        )
    )

    add_table([
        ("Report Number", report.report_number),
        ("Report Type", report.report_type),
        ("User Name", report.user.name),
        ("Email", report.user.email),
        ("Report Date", report.created_at.strftime(
            "%d-%m-%Y %H:%M UTC"
        ))
    ])

    story.append(
        Paragraph(
            "Analysis Summary",
            styles["Heading2"]
        )
    )

    if report.detection is not None:

        record = report.detection

        confidence = (
            f"{record.confidence:.2f}%"
            if record.confidence is not None
            else "See individual model results"
        )

        add_table([
            ("Detection ID", record.id),
            ("Detection Type", record.detection_type),
            ("File Name", record.file_name or "N/A"),
            ("Prediction", record.prediction),
            ("Confidence", confidence),
            ("Analysis Date", record.created_at.strftime(
                "%d-%m-%Y %H:%M UTC"
            ))
        ])

        details = record.analysis_result

    elif report.verification is not None:

        record = report.verification

        add_table([
            ("Verification ID", record.id),
            ("Status", record.status),
            (
                "Gestures Completed",
                f"{record.gestures_completed}"
                f"/{record.total_gestures}"
            ),
            ("Photo Anti-Spoofing", record.photo_status),
            ("Video Anti-Spoofing", record.video_status),
            ("Live Score", record.live_score),
            ("Spoof Score", record.spoof_score),
            ("Verification Date", record.created_at.strftime(
                "%d-%m-%Y %H:%M UTC"
            ))
        ])

        details = record.result_details

    else:

        raise ValueError("Report source not found")

    story.append(
        Paragraph(
            "Detailed Analysis",
            styles["Heading2"]
        )
    )

    def add_details(data, prefix=""):

        for key, value in data.items():

            label = (
                f"{prefix}{key}"
                .replace("_", " ")
                .title()
            )

            if isinstance(value, dict):

                story.append(
                    Paragraph(
                        escape(label),
                        styles["Heading3"]
                    )
                )

                add_details(value)

            else:

                if isinstance(value, list):
                    value = json.dumps(
                        value,
                        ensure_ascii=False
                    )

                story.append(
                    paragraph(f"{label}: {value}")
                )

                story.append(Spacer(1, 5))

    add_details(details)

    story.append(Spacer(1, 20))

    story.append(
        Paragraph(
            "Important Disclaimer",
            styles["Heading2"]
        )
    )

    story.append(paragraph(
        "This report contains experimental AI predictions. "
        "Model confidence is not a guaranteed probability "
        "of authenticity. Liveness verification is not "
        "definitive proof of physical presence. "
        "Independent human verification may be required."
    ))

    def footer(canvas, doc):

        canvas.saveState()

        canvas.setStrokeColor(TEAL)
        canvas.line(40, 35, 555, 35)

        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(NAVY)

        canvas.drawString(
            40, 22,
            "DeepGuard AI | Analysis Report"
        )

        canvas.drawRightString(
            555, 22,
            f"Page {doc.page}"
        )

        canvas.restoreState()

    document.build(
        story,
        onFirstPage=footer,
        onLaterPages=footer
    )

    buffer.seek(0)

    return buffer