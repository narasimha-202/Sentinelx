from typing import Dict, Any, List
from datetime import datetime
import logging

import firebase_admin
from firebase_admin import credentials, firestore

from app.config import settings

logger = logging.getLogger("sentinelx.firebase")

_db = None
_mock_incidents: Dict[str, Dict[str, Any]] = {}

COLLECTION = "incidents"


def init_firebase():
    global _db

    if _db is not None:
        return

    try:
        cred = credentials.Certificate(settings.FIREBASE_CREDENTIALS_PATH)
        firebase_admin.initialize_app(cred)
        _db = firestore.client()
        logger.info("Firebase initialized successfully.")
    except Exception:
        logger.warning(
            "Firebase credentials not found or invalid. Running in LOCAL MOCK mode."
        )
        _db = None


def is_live():
    return _db is not None


def save_incident(incident_id: str, data: Dict[str, Any]) -> None:
    data = {**data, "updated_at": datetime.utcnow().isoformat()}

    if is_live():
        _db.collection(COLLECTION).document(incident_id).set(data, merge=True)
    else:
        _mock_incidents.setdefault(incident_id, {}).update(data)


def persist_full_incident(incident_id: str, incident_report: Dict[str, Any]) -> None:
    payload = dict(incident_report)

    payload.setdefault("incident_id", incident_id)
    payload.setdefault("created_at", datetime.utcnow().isoformat())
    payload["updated_at"] = datetime.utcnow().isoformat()

    if is_live():
        _db.collection(COLLECTION).document(incident_id).set(payload, merge=True)
    else:
        _mock_incidents.setdefault(incident_id, {}).update(payload)


def get_incident(incident_id: str):
    if is_live():
        doc = _db.collection(COLLECTION).document(incident_id).get()
        return doc.to_dict() if doc.exists else None

    return _mock_incidents.get(incident_id)


def list_incidents(limit: int = 50) -> List[Dict[str, Any]]:
    if is_live():
        docs = (
            _db.collection(COLLECTION)
            .limit(limit)
            .stream()
        )
        return [doc.to_dict() for doc in docs]

    return list(_mock_incidents.values())[:limit]
