"""
SeverityAgent: given the detection result (+ original image), estimates
severity score (0-100), risk level, and human/infrastructure impact.
"""
from app.services.gemini_service import generate_json
from app.models.schemas import DetectionResult, SeverityResult, SeverityLevel
from app.config import settings

SYSTEM_INSTRUCTION = """You are a disaster-severity assessment AI used by emergency
dispatchers. Given a disaster detection summary and the source image, estimate
severity on a 0-100 scale (0=no danger, 100=catastrophic, many lives at risk).
Also return structured component metrics to help triage and resource planning.

Return ONLY JSON with these possible fields (keep existing ones for compatibility):
{
  "score": <int 0-100>,
  "reasoning": "<2-3 sentences>",
  "estimated_people_at_risk": "<short estimate or 'unknown'>",
  "infrastructure_damage": "<short description or 'none visible'>",

  // Structured metrics (optional)
  "overall_severity_score": <int 0-100>,
  "human_risk": <int 0-100>,
  "infrastructure_risk": <int 0-100>,
  "medical_risk": <int 0-100>,
  "transport_risk": <int 0-100>,
  "economic_loss_estimate": <float>,  // approximate monetary loss
  "electric_hazard_risk": <int 0-100>
}
"""


def _level_from_score(score: int) -> SeverityLevel:
    if score <= settings.SEVERITY_LOW_MAX:
        return SeverityLevel.LOW
    if score <= settings.SEVERITY_MEDIUM_MAX:
        return SeverityLevel.MEDIUM
    if score <= 85:
        return SeverityLevel.HIGH
    return SeverityLevel.CRITICAL


async def run_severity(
    detection: DetectionResult, image_bytes: bytes, mime_type: str
) -> SeverityResult:
    prompt = (
        f"Disaster type detected: {detection.disaster_type.value}. "
        f"Description: {detection.description}. "
        f"Visible hazards: {', '.join(detection.visible_hazards) or 'none listed'}. "
        "Assess severity using both this summary and the image. Return JSON only."
    )
    data = await generate_json(
        prompt=prompt,
        system_instruction=SYSTEM_INSTRUCTION,
        image_bytes=image_bytes,
        image_mime_type=mime_type,
    )

    if not isinstance(data, dict):
        # Defensive: ensure we always have a dict to parse
        try:
            # Some model clients may return JSON string — attempt to parse
            import json

            if isinstance(data, str):
                data = json.loads(data)
            else:
                data = {}
        except Exception:
            data = {}

    # Legacy score (fallback to overall_severity_score if provided)
    try:
        score = int(data.get("score", data.get("overall_severity_score", 0)))
    except (TypeError, ValueError):
        score = 0
    score = max(0, min(100, score))

    # Helper parsers
    def _int_field(name):
        try:
            v = data.get(name, None)
            return None if v is None else max(0, min(100, int(v)))
        except (TypeError, ValueError):
            return None

    def _float_field(name):
        try:
            v = data.get(name, None)
            return None if v is None else float(v)
        except (TypeError, ValueError):
            return None

    overall = _int_field("overall_severity_score") or score
    human_risk = _int_field("human_risk")
    infrastructure_risk = _int_field("infrastructure_risk")
    medical_risk = _int_field("medical_risk")
    transport_risk = _int_field("transport_risk")
    economic_loss_estimate = _float_field("economic_loss_estimate")
    electric_hazard_risk = _int_field("electric_hazard_risk")

    return SeverityResult(
        score=score,
        level=_level_from_score(overall),
        reasoning=data.get("reasoning", ""),
        estimated_people_at_risk=data.get("estimated_people_at_risk"),
        infrastructure_damage=data.get("infrastructure_damage"),
        overall_severity_score=overall,
        human_risk=human_risk,
        infrastructure_risk=infrastructure_risk,
        medical_risk=medical_risk,
        transport_risk=transport_risk,
        economic_loss_estimate=economic_loss_estimate,
        electric_hazard_risk=electric_hazard_risk,
    )
