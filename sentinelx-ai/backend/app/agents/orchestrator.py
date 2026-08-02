import asyncio
from datetime import datetime
from typing import Optional, List
import logging

from app.services import firebase_service as fb
from app.agents.detection_agent import run_detection
from app.agents.severity_agent import run_severity
from app.agents.rescue_agent import run_rescue_plan
from app.services.places_service import find_nearby_services, _empty_services
from app.agents.translation_agent import run_translation
from app.services.pdf_service import generate_incident_pdf
from app.models.schemas import (
    IncidentReport,
    GeoPoint,
    IncidentStatus,
    ExplainabilityResult,
)
from app.agents.risk_agent import run_risk_prediction
from app.agents.resource_agent import run_resource_allocation
from app.agents.mission_commander import run_mission_planner

logger = logging.getLogger("sentinelx.orchestrator")

# inside orchestrator.py, keep imports as existing and replace run_pipeline body with the enhanced version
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

        # Log explainability info for observability
        try:
            evid_count = len(getattr(detection, "evidence", []) or [])
            obj_count = len(getattr(detection, "detected_objects", []) or [])
            logger.info("Detection produced: disaster=%s confidence=%.2f evidence=%d objects=%d",
                        detection.disaster_type.value if hasattr(detection.disaster_type, "value") else detection.disaster_type,
                        float(getattr(detection, "confidence", 0.0)),
                        evid_count,
                        obj_count)
        except Exception:
            logger.debug("Couldn't log detection explainability counts", exc_info=True)

        # Step 2: Severity (depends on detection)
        severity = await run_severity(detection, image_bytes, mime_type)

        # Start risk prediction and resource allocation (both depend on detection+severity)
        # Run them concurrently with rescue/services to reduce end-to-end latency.
        risk_task = run_risk_prediction(detection, severity, lat, lng, datetime.utcnow().isoformat())
        resource_task = run_resource_allocation(detection, severity, lat, lng)

        # Steps 3-5 are independent of each other — run concurrently
        rescue_task = run_rescue_plan(detection, severity)
        services_task = (
            find_nearby_services(lat, lng) if lat is not None and lng is not None else _empty_services()
        )

        rescue, services = await asyncio.gather(rescue_task, services_task)

        guidance = await run_translation(languages, detection, severity, rescue)

        # Await risk prediction and resource allocation with short timeouts so pipeline remains responsive
        risk_prediction = None
        resource_allocation = None
        try:
            risk_prediction = await asyncio.wait_for(risk_task, timeout=10)
        except asyncio.TimeoutError:
            logger.warning("Risk prediction timed out; proceeding without it")
        except Exception:
            logger.exception("Risk prediction failed; proceeding without it")

        try:
            resource_allocation = await asyncio.wait_for(resource_task, timeout=8)
        except asyncio.TimeoutError:
            logger.warning("Resource allocation timed out; proceeding without it")
        except Exception:
            logger.exception("Resource allocation failed; proceeding without it")

        # Start mission planning using the available context — run but don't block the report generation
        mission_plan = None
        try:
            mission_task = run_mission_planner(detection, severity, resource_allocation, risk_prediction, lat, lng)
            try:
                mission_plan = await asyncio.wait_for(mission_task, timeout=7)
            except asyncio.TimeoutError:
                logger.warning("Mission planning timed out; proceeding without mission plan")
            except Exception:
                logger.exception("Mission planning failed; proceeding without it")
        except Exception:
            logger.exception("Could not start mission planning task")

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
            risk_prediction=risk_prediction,
            resource_allocation=resource_allocation,
            mission_plan=mission_plan,
        )

        # Build an aggregated explainability payload from detection if available.
        try:
            explainability_payload = {
                "evidence": getattr(detection, "evidence", []) or [],
                "confidence_breakdown": getattr(detection, "confidence_breakdown", {}) or {},
                "detected_visual_features": getattr(detection, "detected_visual_features", []) or [],
                "reasoning": getattr(detection, "reasoning", None),
            }
            has_explain = bool(
                explainability_payload["evidence"]
                or explainability_payload["confidence_breakdown"]
                or explainability_payload["detected_visual_features"]
                or explainability_payload["reasoning"]
            )
            if has_explain:
                # Validate/convert into ExplainabilityResult model when possible
                try:
                    report.explainability = ExplainabilityResult(**explainability_payload)
                except Exception:
                    logger.debug("Explainability payload validation failed — attaching raw dict", exc_info=True)
                    report.explainability = explainability_payload
        except Exception:
            logger.debug("Could not attach explainability payload", exc_info=True)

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
