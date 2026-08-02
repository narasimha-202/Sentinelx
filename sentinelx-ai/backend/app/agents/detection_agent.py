"""
DetectionAgent: analyzes an image (or extracted video frame) and identifies
the disaster type, confidence, hazards, and affected area.
"""
from app.services.gemini_service import generate_json
from app.models.schemas import DetectionResult, DisasterType

SYSTEM_INSTRUCTION = """You are a disaster-detection AI for an emergency response platform.
Analyze the provided image and identify visible disaster indicators.
Be conservative: only report what is visibly evidenced in the image.
Respond ONLY with JSON matching this exact schema, no other text:
{
  "disaster_type": "flood|fire|earthquake|accident|landslide|storm|building_collapse|unknown",
  "confidence": <float 0-1>,
  "description": "<2-3 sentence factual description of what is visible>",
  "visible_hazards": ["<hazard1>", "<hazard2>"],
  "affected_area_estimate": "<short estimate e.g. 'single building', 'city block', 'unknown'>"
}"""


async def run_detection(image_bytes: bytes, mime_type: str, reporter_note: str = "") -> DetectionResult:
    prompt = (
        "Analyze this image for disaster indicators. "
        f"Additional context from the reporter (may be empty): '{reporter_note}'. "
        "Return the JSON object only."
    )
    data = await generate_json(
        prompt=prompt,
        system_instruction=SYSTEM_INSTRUCTION,
        image_bytes=image_bytes,
        image_mime_type=mime_type,
    )
    # Defensive normalization in case the model returns an unexpected type string
    if data.get("disaster_type") not in [e.value for e in DisasterType]:
        data["disaster_type"] = DisasterType.UNKNOWN.value
    return DetectionResult(**data)
