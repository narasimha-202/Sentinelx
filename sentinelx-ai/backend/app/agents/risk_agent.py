"""
RiskPredictionAgent: Predict short- and medium-term risk evolution for an incident.
Returns a RiskPrediction Pydantic model or None on failure.
"""
from typing import Optional
import logging

from app.services.gemini_service import generate_json
from app.models.schemas import RiskPrediction, DetectionResult, SeverityResult

logger = logging.getLogger("sentinelx.risk")

SYSTEM_INSTRUCTION = """You are a risk-prediction AI for emergency response.
Given the detection summary, structured severity metrics, the incident location
(latitude/longitude) and the incident timestamp, predict short-term (1h, 6h)
and medium-term (24h, 72h) risk evolution. Return ONLY a JSON object matching
this schema:
{
  "overall_confidence": <float 0-1>,
  "short_term": [
    {"horizon_hours": <int>, "probability_increase": <float 0-1>,
     "expected_severity": <int 0-100>, "expected_people_at_risk_change": "<+X-Y>",
     "key_drivers": ["<driver>"], "confidence": <float 0-1> }
  ],
  "medium_term": [ ... ],
  "recommended_actions": ["<action1>", "<action2>"],
  "provenance": {"agent_version":"risk-agent-v1","model":"<model>"}
}
Use conservative, evidence-backed statements. If location is missing or
weather data unavailable, state that in the provenance and reduce confidence.
"""


async def run_risk_prediction(
    detection: DetectionResult,
    severity: SeverityResult,
    lat: Optional[float] = None,
    lng: Optional[float] = None,
    timestamp: Optional[str] = None,
) -> Optional[RiskPrediction]:
    try:
        prompt_parts = [
            f"Disaster type: {detection.disaster_type}.",
            f"Detection confidence: {getattr(detection, 'confidence', None)}.",
            f"Description: {getattr(detection, 'description', '')}.",
            f"Severity score: {getattr(severity, 'score', None)}.",
        ]

        if detection.detected_visual_features:
            features = ", ".join([f.name for f in detection.detected_visual_features if getattr(f, 'name', None)])
            prompt_parts.append(f"Detected visual features: {features}.")

        if lat is not None and lng is not None:
            prompt_parts.append(f"Location (lat,lng): {lat},{lng}.")
        else:
            prompt_parts.append("Location: unknown.")

        if timestamp:
            prompt_parts.append(f"Timestamp: {timestamp}.")

        prompt = " ".join(prompt_parts)

        data = await generate_json(
            prompt=prompt,
            system_instruction=SYSTEM_INSTRUCTION,
        )

        if not isinstance(data, dict):
            logger.debug("Risk agent received non-dict data, skipping: %s", type(data))
            return None

        # Defensive construction using Pydantic model
        try:
            rp = RiskPrediction(**data)
            return rp
        except Exception:
            # Model may return extra/missing fields — attempt to normalize
            try:
                normalized = {
                    "overall_confidence": float(data.get("overall_confidence")) if data.get("overall_confidence") is not None else None,
                    "short_term": data.get("short_term") or [],
                    "medium_term": data.get("medium_term") or [],
                    "recommended_actions": data.get("recommended_actions") or [],
                    "provenance": data.get("provenance") or {},
                }
                rp = RiskPrediction(**normalized)
                return rp
            except Exception:
                logger.exception("RiskPrediction parsing failed")
                return None

    except Exception:
        logger.exception("run_risk_prediction failed")
        return None
