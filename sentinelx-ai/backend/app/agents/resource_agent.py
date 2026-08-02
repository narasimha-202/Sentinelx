"""
Resource Allocation Agent: recommend resources, staging, and personnel based on
detection, severity, location, and available services.
"""
import logging
from typing import Optional

from app.services.gemini_service import generate_json
from app.models.schemas import ResourceAllocation, DetectionResult, SeverityResult

logger = logging.getLogger("sentinelx.resource")

SYSTEM_INSTRUCTION = """You are a resource allocation advisor for emergency response teams.
Given a detection summary, structured severity metrics, and optional location,
recommend a compact ResourceAllocation JSON object. Return ONLY JSON matching:
{
  "recommended_resources": [ {"resource_type": "boat/ambulance/team", "count": <int>, "notes": "..."} ],
  "staging_locations": ["<address or description>"],
  "estimated_personnel": <int>,
  "notes": "<optional notes>"
}
Provide conservative, actionable recommendations and avoid fabricating exact stocks.
"""


async def run_resource_allocation(
    detection: DetectionResult,
    severity: SeverityResult,
    lat: Optional[float] = None,
    lng: Optional[float] = None,
) -> Optional[ResourceAllocation]:
    try:
        prompt = (
            f"Disaster type: {detection.disaster_type}. "
            f"Severity score: {getattr(severity, 'score', None)}. "
            f"Estimated people at risk: {getattr(severity, 'estimated_people_at_risk', 'unknown')}. "
        )
        if lat is not None and lng is not None:
            prompt += f"Location: {lat},{lng}."

        data = await generate_json(prompt=prompt, system_instruction=SYSTEM_INSTRUCTION)
        if not isinstance(data, dict):
            logger.debug("Resource agent returned non-dict result: %s", type(data))
            return None

        try:
            ra = ResourceAllocation(**data)
            return ra
        except Exception:
            # Try to normalize common shapes
            try:
                normalized = {
                    "recommended_resources": data.get("recommended_resources") or [],
                    "staging_locations": data.get("staging_locations") or [],
                    "estimated_personnel": int(data.get("estimated_personnel")) if data.get("estimated_personnel") is not None else None,
                    "notes": data.get("notes") or None,
                }
                ra = ResourceAllocation(**normalized)
                return ra
            except Exception:
                logger.exception("ResourceAllocation parsing failed")
                return None

    except Exception:
        logger.exception("run_resource_allocation failed")
        return None
