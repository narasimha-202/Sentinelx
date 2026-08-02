def save_incident(incident_id: str, data: Dict[str, Any]) -> None:
    data = {**data, "updated_at": datetime.utcnow().isoformat()}
    if is_live():
        _db.collection(COLLECTION).document(incident_id).set(data, merge=True)
    else:
        _mock_incidents.setdefault(incident_id, {}).update(data)


# New helper: persist full IncidentReport-like dict atomically (keeps backward compatible keys)
def persist_full_incident(incident_id: str, incident_report: Dict[str, Any]) -> None:
    payload = dict(incident_report)
    # Ensure incident_id and timestamps are present
    payload.setdefault("incident_id", incident_id)
    payload.setdefault("created_at", payload.get("created_at", datetime.utcnow().isoformat()))
    payload["updated_at"] = datetime.utcnow().isoformat()

    if is_live():
        _db.collection(COLLECTION).document(incident_id).set(payload, merge=True)
    else:
        _mock_incidents.setdefault(incident_id, {}).update(payload)
