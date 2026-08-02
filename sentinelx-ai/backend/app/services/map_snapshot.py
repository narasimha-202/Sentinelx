import os
import requests
from typing import Optional
from app.config import settings


def snapshot_map(lat: float, lng: float, zoom: int = 15, width: int = 600, height: int = 300) -> Optional[str]:
    """
    Lightweight map snapshot helper. If MAP_SNAPSHOT_SERVICE_URL is configured in settings,
    call that service with lat,lng params and expect a PNG image in response. Save the image
    to REPORTS_DIR and return the filepath. If service is not configured or request fails,
    return None.
    """
    svc = getattr(settings, "MAP_SNAPSHOT_SERVICE_URL", None)
    if not svc:
        return None

    try:
        params = {"lat": lat, "lng": lng, "zoom": zoom, "width": width, "height": height}
        resp = requests.get(svc, params=params, timeout=5)
        if resp.status_code == 200 and resp.headers.get("content-type", "").startswith("image/"):
            filename = f"map_{lat}_{lng}.png".replace(".", "_")
            path = os.path.join(settings.REPORTS_DIR, filename)
            with open(path, "wb") as fh:
                fh.write(resp.content)
            return path
    except Exception:
        return None

    return None
