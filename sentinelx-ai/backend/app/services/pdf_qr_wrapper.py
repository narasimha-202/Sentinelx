from reportlab.lib.utils import ImageReader
from reportlab.lib.pagesizes import A4
from reportlab.platypus import Image
import qrcode
import io
import os
from datetime import datetime

from app.services.pdf_service import generate_incident_pdf as base_generate
from app.config import settings


def generate_qr_link(incident_id: str) -> ImageReader:
    url = f"{settings.FRONTEND_ORIGIN}/incidents/{incident_id}"
    qr = qrcode.make(url)
    bio = io.BytesIO()
    qr.save(bio, format='PNG')
    bio.seek(0)
    return ImageReader(bio)


def generate_incident_pdf(report):
    # delegate to existing generator but try to inject a cover page and QR
    # For simplicity, call base generator then post-process would be ideal,
    # but ReportLab builds from a list — so instead we will add a small cover
    # wrapper that includes a QR image if qrcode is available.
    try:
        qr = generate_qr_link(report.incident_id)
    except Exception:
        qr = None

    # Use the existing generator but add a front cover by creating a temporary
    # story and prepending it to the base story — to avoid duplicating code,
    # we'll wrap base_generate if it's implemented as modular; otherwise, fallback.
    try:
        # If base_generate is the original function returning filepath, call it and then
        # open the PDF to prepend a cover — that's complex. To keep it simple and safe,
        # we'll try to create a small cover PDF alongside the main one when QR available.
        main_path = base_generate(report)
        if qr:
            # create a small cover PDF with the QR and move into the same directory
            from reportlab.pdfgen import canvas
            from PyPDF2 import PdfReader, PdfWriter

            cover_path = os.path.join(settings.REPORTS_DIR, f"{report.incident_id}_cover.pdf")
            c = canvas.Canvas(cover_path, pagesize=A4)
            c.setFont("Helvetica-Bold", 20)
            c.drawString(40, 800, "SentinelX AI — Incident Report")
            c.setFont("Helvetica", 12)
            c.drawString(40, 780, f"Incident ID: {report.incident_id}")
            # draw QR
            c.drawImage(qr, 40, 600, width=120, height=120)
            c.save()

            # merge cover + main
            writer = PdfWriter()
            for p in [cover_path, main_path]:
                reader = PdfReader(p)
                for page in reader.pages:
                    writer.add_page(page)
            merged_path = os.path.join(settings.REPORTS_DIR, f"{report.incident_id}_full.pdf")
            with open(merged_path, "wb") as fh:
                writer.write(fh)
            return merged_path
        return main_path
    except Exception:
        # On any failure, fall back to base generator
        return base_generate(report)
