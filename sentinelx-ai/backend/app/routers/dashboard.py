from fastapi import APIRouter
from app.services import firebase_service as fb
from app.models.schemas import DashboardStats

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])

@router.get("/aggregates", response_model=DashboardStats)
async def get_aggregates():
    # Lightweight aggregation endpoint for charts: samples latest 500 incidents
    records = fb.list_incidents(limit=500)

    by_severity = {}
    by_type = {}
    by_status = {}
    recent = []

    for r in records:
        sev = r.get("severity", {}).get("level", "unknown")
        typ = r.get("detection", {}).get("disaster_type", "unknown")
        st = r.get("status", "unknown")
        by_severity[sev] = by_severity.get(sev, 0) + 1
        by_type[typ] = by_type.get(typ, 0) + 1
        by_status[st] = by_status.get(st, 0) + 1

    for r in records[:10]:
        try:
            recent.append({
                "incident_id": r.get("incident_id"),
                "disaster_type": r.get("detection", {}).get("disaster_type", "unknown"),
                "severity_level": r.get("severity", {}).get("level", "low"),
                "status": r.get("status", "new"),
                "created_at": r.get("created_at"),
                "location": r.get("location"),
                "address": r.get("address"),
            })
        except Exception:
            continue

    return DashboardStats(
        total_incidents=len(records),
        by_severity=by_severity,
        by_type=by_type,
        by_status=by_status,
        recent=recent,
    )
