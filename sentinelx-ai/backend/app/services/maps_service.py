"""
Google Maps Places API integration — finds nearby hospitals, shelters,
fire stations and police stations relative to an incident location.
"""
import logging
from typing import List, Optional

import httpx

from app.config import settings
from app.models.schemas import NearbyService, GeoPoint

logger = logging.getLogger("sentinelx.maps")

PLACES_NEARBY_URL = "https://maps.googleapis.com/maps/api/place/nearbysearch/json"

TYPE_QUERY_MAP = {
    "hospital": "hospital",
    "shelter": "local_government_office",  # Places API has no "shelter" type; approximate
    "fire_station": "fire_station",
    "police": "police",
}


async def find_nearby_services(
    lat: float, lng: float, radius_m: int = 5000
) -> List[NearbyService]:
    if not settings.GOOGLE_MAPS_API_KEY:
        logger.warning("GOOGLE_MAPS_API_KEY not set — returning mock services.")
        return _mock_services(lat, lng)

    results: List[NearbyService] = []
    async with httpx.AsyncClient(timeout=10) as client:
        for service_type, place_type in TYPE_QUERY_MAP.items():
            try:
                resp = await client.get(
                    PLACES_NEARBY_URL,
                    params={
                        "location": f"{lat},{lng}",
                        "radius": radius_m,
                        "type": place_type,
                        "key": settings.GOOGLE_MAPS_API_KEY,
                    },
                )
                data = resp.json()
                for place in data.get("results", [])[:5]:
                    loc = place["geometry"]["location"]
                    results.append(
                        NearbyService(
                            name=place.get("name", "Unknown"),
                            type=service_type,
                            address=place.get("vicinity", ""),
                            location=GeoPoint(lat=loc["lat"], lng=loc["lng"]),
                            distance_km=_haversine(lat, lng, loc["lat"], loc["lng"]),
                        )
                    )
            except Exception as e:  # noqa: BLE001
                logger.error("Maps lookup failed for %s: %s", service_type, e)
    results.sort(key=lambda s: s.distance_km or 999)
    return results


def _haversine(lat1, lon1, lat2, lon2) -> float:
    from math import radians, sin, cos, sqrt, atan2

    R = 6371
    dlat, dlon = radians(lat2 - lat1), radians(lon2 - lon1)
    a = sin(dlat / 2) ** 2 + cos(radians(lat1)) * cos(radians(lat2)) * sin(dlon / 2) ** 2
    return round(R * 2 * atan2(sqrt(a), sqrt(1 - a)), 2)


def _mock_services(lat: float, lng: float) -> List[NearbyService]:
    return [
        NearbyService(
            name="City General Hospital (demo data)",
            type="hospital",
            address="Set GOOGLE_MAPS_API_KEY for real results",
            location=GeoPoint(lat=lat + 0.01, lng=lng + 0.01),
            distance_km=1.2,
        ),
        NearbyService(
            name="Community Shelter (demo data)",
            type="shelter",
            address="Set GOOGLE_MAPS_API_KEY for real results",
            location=GeoPoint(lat=lat - 0.01, lng=lng + 0.005),
            distance_km=1.6,
        ),
    ]
