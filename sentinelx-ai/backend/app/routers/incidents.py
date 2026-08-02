import os
import uuid
import logging
from typing import Optional, List

from fastapi import APIRouter, UploadFile, File, Form, HTTPException, BackgroundTasks
from fastapi.responses import FileResponse

from app.config import settings
from app.models.schemas import (
    IncidentReport,
    IncidentSummary,
    IncidentStatus,
    IncidentStatusResponse,
)
from app.agents.orchestrator import run_pipeline
from app.services import firebase_service as fb
from app.utils.video import extract_keyframe, VideoProcessingError

logger = logging.getLogger("sentinelx.incidents")
router = APIRouter(prefix="/api/incidents", tags=["incidents"])

ALLOWED_IMAGE_TYPES = {"image/jpeg", "image/png", "image/webp", "image/jpg"}
ALLOWED_VIDEO_TYPES = {"video/mp4", "video/quicktime", "video/webm", "video/x-matroska"}
ALLOWED_CONTENT_TYPES = ALLOWED_IMAGE_TYPES | ALLOWED_VIDEO_TYPES


async def _prepare_upload(file: UploadFile) -> tuple[bytes, str]:
    """
    Validates the upload and, if it's a video, extracts a representative
    keyframe so the rest of the pipeline (built around Gemini Vision on
    stills) can process it unchanged.
    """
    if file.content_type not in ALLOWED_CONTENT_TYPES:
        raise HTTPException(400, f"Unsupported file type: {file.content_type}")

    contents = await file.read()
    size_mb = len(contents) / (1024 * 1024)
    if size_mb > settings.MAX_UPLOAD_MB:
        raise HTTPException(400, f"File too large ({size_mb:.1f}MB > {settings.MAX_UPLOAD_MB}MB)")

    if file.content_type in ALLOWED_VIDEO_TYPES:
        try:
            frame_bytes, mime_type = extract_keyframe(contents, file.filename or "upload.mp4")
        except VideoProcessingError as e:
            raise HTTPException(422, f"Could not process video: {e}")
        return frame_bytes, mime_type

    return contents, file.content_type


@router.post("/analyze", response_model=IncidentReport)
async def analyze_incident(
    file: UploadFile = File(...),
    reporter_note: Optional[str] = Form(""),
    lat: Optional[float] = Form(None),
    lng: Optional[float] = Form(None),
    address: Optional[str] = Form(None),
    languages: Optional[str] = Form("en"),  # comma-separated e.g. "en,te,hi"
):
    """
    Upload a photo OR short video of a disaster scene. Videos are reduced
    to a representative keyframe via ffmpeg before analysis. Runs the full
    multi-agent pipeline SYNCHRONOUSLY and returns the completed report.
    For slow connections or high traffic, prefer /analyze-async below.
    """
    image_bytes, mime_type = await _prepare_upload(file)
    incident_id = f"INC-{uuid.uuid4().hex[:10].upper()}"
    _save_original(incident_id, file.filename, image_bytes if mime_type.startswith("image") else None)

    lang_list = _parse_languages(languages)

    try:
        report = await run_pipeline(
            incident_id=incident_id,
            image_bytes=image_bytes,
            mime_type=mime_type,
            reporter_note=reporter_note or "",
            lat=lat,
            lng=lng,
            address=address,
            languages=lang_list,
        )
    except Exception as e:  # noqa: BLE001
        logger.exception("Analysis failed")
        raise HTTPException(500, f"Analysis pipeline failed: {e}")

    return report


@router.post("/analyze-async", response_model=IncidentStatusResponse, status_code=202)
async def analyze_incident_async(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    reporter_note: Optional[str] = Form(""),
    lat: Optional[float] = Form(None),
    lng: Optional[float] = Form(None),
    address: Optional[str] = Form(None),
    languages: Optional[str] = Form("en"),
):
    """
    Same as /analyze but returns immediately with status="new" and runs
    the pipeline in the background. Poll GET /api/incidents/{id}/status
    until status is "analyzed" or "failed", then GET /api/incidents/{id}
    for the full report. Preferred for production use — the synchronous
    /analyze endpoint can take 10-30s depending on Gemini latency.
    """
    image_bytes, mime_type = await _prepare_upload(file)
    incident_id = f"INC-{uuid.uuid4().hex[:10].upper()}"
    _save_original(incident_id, file.filename, image_bytes if mime_type.startswith("image") else None)

    lang_list = _parse_languages(languages)

    # Mark as queued immediately so a poll right after this returns cleanly
    fb.save_incident(incident_id, {"incident_id": incident_id, "status": IncidentStatus.NEW.value})

    background_tasks.add_task(
        _run_pipeline_background,
        incident_id,
        image_bytes,
        mime_type,
        reporter_note or "",
        lat,
        lng,
        address,
        lang_list,
    )

    return IncidentStatusResponse(incident_id=incident_id, status=IncidentStatus.NEW)


async def _run_pipeline_background(
    incident_id: str,
    image_bytes: bytes,
    mime_type: str,
    reporter_note: str,
    lat: Optional[float],
    lng: Optional[float],
    address: Optional[str],
    languages: List[str],
):
    try:
        await run_pipeline(
            incident_id=incident_id,
            image_bytes=image_bytes,
            mime_type=mime_type,
            reporter_note=reporter_note,
            lat=lat,
            lng=lng,
            address=address,
            languages=languages,
        )
    except Exception:  # noqa: BLE001
        # run_pipeline already records status=failed on Firestore/mock store;
        # nothing more to do here since there's no client connection to
        # report back to in a background task.
        logger.exception("Background analysis failed for %s", incident_id)


@router.get("/{incident_id}/status", response_model=IncidentStatusResponse)
async def get_incident_status(incident_id: str):
    """Lightweight polling endpoint — cheaper than fetching the full report
    while a job is still analyzing."""
    data = fb.get_incident(incident_id)
    if not data:
        raise HTTPException(404, "Incident not found")
    return IncidentStatusResponse(
        incident_id=incident_id,
        status=data.get("status", IncidentStatus.NEW.value),
        error=data.get("error"),
    )


@router.get("/{incident_id}", response_model=IncidentReport)
async def get_incident(incident_id: str):
    data = fb.get_incident(incident_id)
    if not data:
        raise HTTPException(404, "Incident not found")
    if data.get("status") not in (
        IncidentStatus.ANALYZED.value,
        IncidentStatus.DISPATCHED.value,
        IncidentStatus.RESOLVED.value,
    ):
        raise HTTPException(409, f"Incident is not ready yet (status={data.get('status')}). Poll /status first.")
    return data


@router.get("", response_model=List[IncidentSummary])
async def list_incidents(limit: int = 50):
    records = fb.list_incidents(limit=limit)
    summaries = []
    for r in records:
        try:
            summaries.append(
                IncidentSummary(
                    incident_id=r["incident_id"],
                    disaster_type=r.get("detection", {}).get("disaster_type", "unknown"),
                    severity_level=r.get("severity", {}).get("level", "low"),
                    status=r.get("status", "new"),
                    created_at=r.get("created_at"),
                    location=r.get("location"),
                    address=r.get("address"),
                )
            )
        except Exception:  # noqa: BLE001
            continue
    return summaries


@router.get("/{incident_id}/report.pdf")
async def download_pdf(incident_id: str):
    path = os.path.join(settings.REPORTS_DIR, f"{incident_id}.pdf")
    if not os.path.exists(path):
        raise HTTPException(404, "Report not found")
    return FileResponse(path, media_type="application/pdf", filename=f"{incident_id}.pdf")


def _parse_languages(languages: Optional[str]) -> List[str]:
    return [l.strip() for l in (languages or "en").split(",") if l.strip()]


def _save_original(incident_id: str, filename: Optional[str], image_bytes: Optional[bytes]) -> None:
    """Best-effort save of the original upload for audit purposes. Videos
    are not persisted here (only their extracted keyframe is analyzed) to
    keep this demo simple — store the raw video in Firebase Storage in
    production if you need the source clip."""
    if not image_bytes:
        return
    upload_path = os.path.join(settings.UPLOADS_DIR, f"{incident_id}{_ext(filename)}")
    with open(upload_path, "wb") as f:
        f.write(image_bytes)


def _ext(filename: Optional[str]) -> str:
    if not filename or "." not in filename:
        return ".jpg"
    return "." + filename.rsplit(".", 1)[-1]
