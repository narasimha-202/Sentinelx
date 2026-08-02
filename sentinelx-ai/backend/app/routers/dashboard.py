from collections import Counter
from fastapi import APIRouter

from app.models.schemas import DashboardStats, IncidentSummary
from app.services import firebase_service as fb

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])


@router.get("/stats", response_model=DashboardStats)
async def get_stats():
    records = fb.list_incidents(limit=500)

    severity_counter = Counter()
    type_counter = Counter()
    status_counter = Counter()
    recent: list[IncidentSummary] = []

    for r in records:
        severity_counter[r.get("severity", {}).get("level", "unknown")] += 1
        type_counter[r.get("detection", {}).get("disaster_type", "unknown")] += 1
        status_counter[r.get("status", "unknown")] += 1

    for r in records[:10]:
        try:
            recent.append(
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

    return DashboardStats(
        total_incidents=len(records),
        by_severity=dict(severity_counter),
        by_type=dict(type_counter),
        by_status=dict(status_counter),
        recent=recent,
    )
