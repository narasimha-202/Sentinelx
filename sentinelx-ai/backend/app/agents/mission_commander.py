import logging
from typing import Optional

from app.services.gemini_service import generate_json
from app.models.schemas import MissionPlan, DetectionResult, SeverityResult, ResourceAllocation, RiskPrediction

logger = logging.getLogger("sentinelx.mission")

SYSTEM_INSTRUCTION = """You are a mission planning agent for emergency response.
Given detection, severity, resource allocation, and risk predictions, produce a step-by-step
MissionPlan JSON that outlines objectives, ordered steps, assignments, and estimates.
Return ONLY JSON matching the MissionPlan model:
{
  "mission_id": "<optional id>",
  "objective": "<short objective>",
  "steps": [{"step_number":1, "description":"...","assigned_to":"team X","eta_minutes":30}],
  "estimated_duration_minutes": 120,
  "commanding_officer": "<name>",
  "notes": "..."
}
Be concise, actionable, and conservative. If inputs are missing, indicate reduced confidence in notes.
"""


async def run_mission_planner(
    detection: DetectionResult,
    severity: SeverityResult,
    resource_allocation: Optional[ResourceAllocation] = None,
    risk_prediction: Optional[RiskPrediction] = None,
    lat: Optional[float] = None,
    lng: Optional[float] = None,
) -> Optional[MissionPlan]:
    try:
        prompt_parts = [
            f"Disaster: {detection.disaster_type}.",
            f"Severity score: {getattr(severity, 'score', None)}.",
            f"Estimated people at risk: {getattr(severity, 'estimated_people_at_risk', 'unknown')}.",
        ]
        if resource_allocation:
            prompt_parts.append(f"Resources: {len(resource_allocation.recommended_resources)} types recommended.")
        if risk_prediction and risk_prediction.short_term:
            prompt_parts.append(f"Short-term risk: {risk_prediction.short_term[0].probability_increase if risk_prediction.short_term else 'n/a'}")
        if lat is not None and lng is not None:
            prompt_parts.append(f"Location: {lat},{lng}.")

        prompt = " ".join(prompt_parts)

        data = await generate_json(prompt=prompt, system_instruction=SYSTEM_INSTRUCTION)
        if not isinstance(data, dict):
            logger.debug("Mission commander returned non-dict result: %s", type(data))
            return None

        try:
            mp = MissionPlan(**data)
            return mp
        except Exception:
            # Attempt normalization
            try:
                normalized = {
                    "mission_id": data.get("mission_id") if isinstance(data.get("mission_id"), str) else None,
                    "objective": data.get("objective") or "Respond to incident",
                    "steps": data.get("steps") or [],
                    "estimated_duration_minutes": data.get("estimated_duration_minutes") or None,
                    "commanding_officer": data.get("commanding_officer") or None,
                    "notes": data.get("notes") or None,
                }
                mp = MissionPlan(**normalized)
                return mp
            except Exception:
                logger.exception("MissionPlan parsing failed")
                return None

    except Exception:
        logger.exception("run_mission_planner failed")
        return None
