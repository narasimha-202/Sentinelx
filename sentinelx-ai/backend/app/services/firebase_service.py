"""
Firebase integration: Firestore for incident records, Storage for images/PDFs.
"""
import os
import logging
from datetime import datetime
from typing import Optional, List, Dict, Any

import firebase_admin
from firebase_admin import credentials, firestore, storage

from app.config import settings

logger = logging.getLogger("sentinelx.firebase")

_app = None
_db = None


def init_firebase():
    global _app, _db
    if _app is not None:
        return
    if not os.path.exists(settings.FIREBASE_CREDENTIALS_PATH):
        logger.warning(
            "Firebase credentials file not found at %s — running in LOCAL MOCK mode.",
            settings.FIREBASE_CREDENTIALS_PATH,
        )
        return
    cred = credentials.Certificate(settings.FIREBASE_CREDENTIALS_PATH)
    _app = firebase_admin.initialize_app(
        cred, {"storageBucket": settings.FIREBASE_STORAGE_BUCKET}
    )
    _db = firestore.client()
    logger.info("Firebase initialized.")


def is_live() -> bool:
    return _db is not None


# ---- Local mock fallback (in-memory) so the app runs without credentials ----
_mock_incidents: Dict[str, Dict[str, Any]] = {}


COLLECTION = "incidents"


def save_incident(incident_id: str, data: Dict[str, Any]) -> None:
    data = {**data, "updated_at": datetime.utcnow().isoformat()}
    if is_live():
        _db.collection(COLLECTION).document(incident_id).set(data, merge=True)
    else:
        _mock_incidents.setdefault(incident_id, {}).update(data)


def get_incident(incident_id: str) -> Optional[Dict[str, Any]]:
    if is_live():
        doc = _db.collection(COLLECTION).document(incident_id).get()
        return doc.to_dict() if doc.exists else None
    return _mock_incidents.get(incident_id)


def list_incidents(limit: int = 100) -> List[Dict[str, Any]]:
    if is_live():
        docs = (
            _db.collection(COLLECTION)
            .order_by("created_at", direction=firestore.Query.DESCENDING)
            .limit(limit)
            .stream()
        )
        return [d.to_dict() for d in docs]
    return sorted(
        _mock_incidents.values(),
        key=lambda x: x.get("created_at", ""),
        reverse=True,
    )[:limit]


def upload_file(local_path: str, dest_path: str) -> str:
    """Uploads a file to Firebase Storage and returns a public/download URL.
    Falls back to returning the local path if Firebase isn't configured."""
    if is_live():
        bucket = storage.bucket()
        blob = bucket.blob(dest_path)
        blob.upload_from_filename(local_path)
        blob.make_public()
        return blob.public_url
    return local_path
