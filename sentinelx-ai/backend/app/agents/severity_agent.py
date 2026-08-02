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
Be calibrated and explain your reasoning briefly. Respond ONLY with JSON:
{
  "score": <int 0-100>,
  "reasoning": "<2-3 sentences justifying the score>",
  "estimated_people_at_risk": "<short estimate or 'unknown'>",
  "infrastructure_damage": "<short description or 'none visible'>"
}"""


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
    score = max(0, min(100, int(data.get("score", 0))))
    return SeverityResult(
        score=score,
        level=_level_from_score(score),
        reasoning=data.get("reasoning", ""),
        estimated_people_at_risk=data.get("estimated_people_at_risk"),
        infrastructure_damage=data.get("infrastructure_damage"),
    )
