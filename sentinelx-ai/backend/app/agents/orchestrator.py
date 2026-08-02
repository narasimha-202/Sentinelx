"""
Orchestrator: runs the multi-agent pipeline in the correct order and
assembles the final IncidentReport.

Pipeline:
  1. DetectionAgent      (image -> disaster type)
  2. SeverityAgent        (detection + image -> severity)
  3. RescueAgent          (detection + severity -> action plan)      \
  4. MapsService          (location -> nearby services)                > run concurrently
  5. TranslationAgent     (detection + severity + rescue -> guidance) /
  6. PDFService           (assemble final report PDF)
"""
import asyncio
import logging
from datetime import datetime
from typing import Optional, List

from app.agents.detection_agent import run_detection
from app.agents.severity_agent import run_severity
from app.agents.rescue_agent import run_rescue_plan
from app.agents.translation_agent import run_translation
from app.services.maps_service import find_nearby_services
from app.services.pdf_service import generate_incident_pdf
from app.services import firebase_service as fb
from app.models.schemas import IncidentReport, IncidentStatus, GeoPoint

logger = logging.getLogger("sentinelx.orchestrator")


async def run_pipeline(
    incident_id: str,
    image_bytes: bytes,
    mime_type: str,
    reporter_note: str = "",
    lat: Optional[float] = None,
    lng: Optional[float] = None,
    address: Optional[str] = None,
    languages: Optional[List[str]] = None,
) -> IncidentReport:
    languages = languages or ["en"]

    fb.save_incident(incident_id, {
        "incident_id": incident_id,
        "status": IncidentStatus.ANALYZING.value,
        "created_at": datetime.utcnow().isoformat(),
    })

    try:
        # Step 1: Detection (must complete first — everything depends on it)
        detection = await run_detection(image_bytes, mime_type, reporter_note)

        # Step 2: Severity (depends on detection)
        severity = await run_severity(detection, image_bytes, mime_type)

        # Steps 3-5 are independent of each other — run concurrently
        rescue_task = run_rescue_plan(detection, severity)
        services_task = (
            find_nearby_services(lat, lng) if lat is not None and lng is not None else _empty_services()
        )

        rescue, services = await asyncio.gather(rescue_task, services_task)

        guidance = await run_translation(languages, detection, severity, rescue)

        report = IncidentReport(
            incident_id=incident_id,
            detection=detection,
            severity=severity,
            rescue_plan=rescue,
            nearby_services=services,
            guidance=guidance,
            location=GeoPoint(lat=lat, lng=lng) if lat is not None and lng is not None else None,
            address=address,
            reporter_note=reporter_note,
            created_at=datetime.utcnow(),
            status=IncidentStatus.ANALYZED,
        )

        # Generate PDF report
        pdf_path = generate_incident_pdf(report)
        pdf_url = fb.upload_file(pdf_path, f"reports/{incident_id}.pdf")
        report.pdf_url = pdf_url

        fb.save_incident(incident_id, {
            **report.model_dump(mode="json"),
            "status": IncidentStatus.ANALYZED.value,
        })
        return report

    except Exception as e:  # noqa: BLE001
        logger.exception("Pipeline failed for incident %s", incident_id)
        fb.save_incident(incident_id, {"status": IncidentStatus.FAILED.value, "error": str(e)})
        raise


async def _empty_services():
    return []
