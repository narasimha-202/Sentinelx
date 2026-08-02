"""
Generates professional PDF incident reports from an IncidentReport object.
"""
import os
from datetime import datetime

from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    HRFlowable,
)

from app.config import settings
from app.models.schemas import IncidentReport

SEVERITY_COLORS = {
    "low": colors.HexColor("#2e7d32"),
    "medium": colors.HexColor("#f9a825"),
    "high": colors.HexColor("#ef6c00"),
    "critical": colors.HexColor("#c62828"),
}


def generate_incident_pdf(report: IncidentReport) -> str:
    filename = f"{report.incident_id}.pdf"
    filepath = os.path.join(settings.REPORTS_DIR, filename)

    doc = SimpleDocTemplate(
        filepath, pagesize=A4,
        topMargin=18 * mm, bottomMargin=18 * mm,
        leftMargin=18 * mm, rightMargin=18 * mm,
    )
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "TitleX", parent=styles["Title"], fontSize=20, spaceAfter=4
    )
    h2 = ParagraphStyle("H2", parent=styles["Heading2"], spaceBefore=14, spaceAfter=6)
    body = styles["BodyText"]

    story = []
    story.append(Paragraph("SentinelX AI — Incident Report", title_style))
    story.append(
        Paragraph(
            f"Incident ID: {report.incident_id} &nbsp;|&nbsp; Generated: "
            f"{datetime.utcnow().strftime('%Y-%m-%d %H:%M UTC')}",
            body,
        )
    )
    story.append(HRFlowable(width="100%", color=colors.grey, thickness=0.5, spaceBefore=6, spaceAfter=10))

    # Severity badge
    sev_color = SEVERITY_COLORS.get(report.severity.level.value, colors.grey)
    sev_table = Table(
        [[f"SEVERITY: {report.severity.level.value.upper()}  (score {report.severity.score}/100)"]],
        colWidths=[170 * mm],
    )
    sev_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), sev_color),
                ("TEXTCOLOR", (0, 0), (-1, -1), colors.white),
                ("FONTSIZE", (0, 0), (-1, -1), 12),
                ("FONTNAME", (0, 0), (-1, -1), "Helvetica-Bold"),
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("TOPPADDING", (0, 0), (-1, -1), 8),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
            ]
        )
    )
    story.append(sev_table)
    story.append(Spacer(1, 10))

    # Location
    if report.address or report.location:
        loc_text = report.address or f"{report.location.lat}, {report.location.lng}"
        story.append(Paragraph(f"<b>Location:</b> {loc_text}", body))

    # Detection
    story.append(Paragraph("Disaster Detection", h2))
    d = report.detection
    story.append(Paragraph(f"<b>Type:</b> {d.disaster_type.value.replace('_', ' ').title()}", body))
    story.append(Paragraph(f"<b>Confidence:</b> {round(d.confidence * 100)}%", body))
    story.append(Paragraph(f"<b>Description:</b> {d.description}", body))
    if d.visible_hazards:
        story.append(Paragraph(f"<b>Visible hazards:</b> {', '.join(d.visible_hazards)}", body))

    # Severity reasoning
    story.append(Paragraph("Severity Assessment", h2))
    s = report.severity
    story.append(Paragraph(f"<b>Reasoning:</b> {s.reasoning}", body))
    if s.estimated_people_at_risk:
        story.append(Paragraph(f"<b>Est. people at risk:</b> {s.estimated_people_at_risk}", body))
    if s.infrastructure_damage:
        story.append(Paragraph(f"<b>Infrastructure damage:</b> {s.infrastructure_damage}", body))

    # Rescue plan
    story.append(Paragraph("Recommended Rescue Plan", h2))
    rp = report.rescue_plan
    if rp.evacuation_recommended:
        story.append(Paragraph(f"<b>⚠ Evacuation recommended.</b> {rp.evacuation_notes or ''}", body))
    action_rows = [["#", "Action", "Responsible", "Timeframe"]]
    for a in sorted(rp.actions, key=lambda x: x.priority):
        action_rows.append([str(a.priority), a.action, a.responsible_party, a.timeframe])
    action_table = Table(action_rows, colWidths=[10 * mm, 90 * mm, 40 * mm, 30 * mm])
    action_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1565c0")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ]
        )
    )
    story.append(action_table)
    if rp.resources_needed:
        story.append(Spacer(1, 6))
        story.append(Paragraph(f"<b>Resources needed:</b> {', '.join(rp.resources_needed)}", body))

    # Nearby services
    story.append(Paragraph("Nearby Emergency Services", h2))
    svc_rows = [["Name", "Type", "Address", "Distance (km)"]]
    for svc in report.nearby_services[:10]:
        svc_rows.append([svc.name, svc.type, svc.address, str(svc.distance_km or "-")])
    if len(svc_rows) > 1:
        svc_table = Table(svc_rows, colWidths=[55 * mm, 25 * mm, 70 * mm, 20 * mm])
        svc_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2e7d32")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                    ("FONTSIZE", (0, 0), (-1, -1), 8),
                ]
            )
        )
        story.append(svc_table)
    else:
        story.append(Paragraph("No services found nearby.", body))

    # Multilingual guidance
    story.append(Paragraph("Multilingual Emergency Guidance", h2))
    for g in report.guidance:
        story.append(Paragraph(f"<b>{g.language_name}:</b> {g.instructions}", body))
        story.append(Spacer(1, 4))

    doc.build(story)
    return filepath
