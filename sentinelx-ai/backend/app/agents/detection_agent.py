"""
DetectionAgent: analyzes an image (or extracted video frame) and identifies
the disaster type, confidence, hazards, affected area and explainability info.
"""
from typing import Any, Dict, List
import logging

from app.services.gemini_service import generate_json
from app.models.schemas import DetectionResult, DisasterType, DetectedObject, EvidenceItem, AlternativeProbability

logger = logging.getLogger("sentinelx.detection")

SYSTEM_INSTRUCTION = """You are a disaster-detection AI for an emergency response platform.
Analyze the provided image and identify visible disaster indicators.
Be conservative: only report what is visibly evidenced in the image.

Respond ONLY with JSON matching this exact schema, no other text.

The JSON MUST include:
{
  "disaster_type": "flood|fire|earthquake|accident|landslide|storm|building_collapse|unknown",
  "confidence": <float 0-1>,
  "description": "<2-3 sentence factual description of what is visible>",
  "visible_hazards": ["<hazard1>", "<hazard2>"],
  "affected_area_estimate": "<short estimate e.g. 'single building', 'city block', 'unknown'>",

  // Explainability (optional but preferred)
  "evidence": [
    {
      "label": "<optional label for this evidence>",
      "score": <float 0-1 (optional)>,
      "source": "<vision_model|text_prompt|other>",
      "snippet": "<short textual justification e.g. 'water at chest height near the road'>",
      "image_region": {"x": <int>, "y": <int>, "w": <int>, "h": <int>}
    }
  ],
  "detected_objects": [
    {
      "label": "<object label>",
      "confidence": <float 0-1>,
      "bbox": {"x": <int>, "y": <int>, "w": <int>, "h": <int>}
    }
  ],
  "reasoning": "<short explanation why this classification was made>",
  "confidence_breakdown": {"flood": 0.7, "fire": 0.2, "unknown": 0.1},
  "alternative_disaster_probabilities": [
    {"disaster_type": "flood", "probability": 0.7},
    {"disaster_type": "fire", "probability": 0.2}
  ]

  // OPTIONAL PHASE-1 OBSERVATION FIELDS (include if visible/estimable):
  // "disaster_category": "hydrological|meteorological|structural|other",
  // "location_type": "urban|rural|coastal|bridge|road|other",
  // "flood_depth_estimate_m": <float meters>,
  // "fire_intensity": <0-100>,
  // "smoke_density": <0-100>,
  // "water_velocity_m_s": <float m/s>,
  // "road_blockage_percentage": <0-100>,
  // "visibility_m": <float meters>,
  // "estimated_buildings_affected": <int>,
  // "estimated_vehicles_affected": <int>,
  // "estimated_people": <int>,
  // "estimated_children": <int>,
  // "estimated_elderly": <int>,
  // "estimated_animals": <int>,
  // "estimated_economic_loss": <float currency estimate>
}
"""


async def run_detection(image_bytes: bytes, mime_type: str, reporter_note: str = "") -> DetectionResult:
    """
    Calls the underlying vision/text model to produce a detection JSON object,
    then defensively normalizes it into the DetectionResult Pydantic model.

    Keeps backward compatibility: existing fields remain required exactly as
    before; new explainability and observation fields are optional.
    """
    prompt = (
        "Analyze this image for disaster indicators. "
        f"Reporter context: '{reporter_note}'. "
        "Return the JSON object only as specified."
    )
    data = await generate_json(
        prompt=prompt,
        system_instruction=SYSTEM_INSTRUCTION,
        image_bytes=image_bytes,
        image_mime_type=mime_type,
    )

    if not isinstance(data, dict):
        logger.warning("DetectionAgent: expected dict from model, got %s", type(data))
        data = {}

    # Defensive normalization for core fields
    dt = data.get("disaster_type")
    if dt not in [e.value for e in DisasterType]:
        dt = DisasterType.UNKNOWN.value

    try:
        confidence = float(data.get("confidence", 0.0))
    except (TypeError, ValueError):
        confidence = 0.0
    confidence = max(0.0, min(1.0, confidence))

    description = data.get("description", "") or ""
    visible_hazards = data.get("visible_hazards") or []
    if not isinstance(visible_hazards, list):
        visible_hazards = [str(visible_hazards)]

    affected_area_estimate = data.get("affected_area_estimate")

    # Parse explainability fields defensively
    evidence_raw = data.get("evidence") or []
    evidence = []
    if isinstance(evidence_raw, list):
        for e in evidence_raw:
            if not isinstance(e, dict):
                continue
            evidence.append({
                "label": e.get("label"),
                "score": (float(e["score"]) if isinstance(e.get("score"), (int, float)) else None) if e.get("score") is not None else None,
                "source": e.get("source"),
                "snippet": e.get("snippet"),
                "image_region": e.get("image_region"),
            })

    detected_objects_raw = data.get("detected_objects") or []
    detected_objects = []
    if isinstance(detected_objects_raw, list):
        for o in detected_objects_raw:
            if not isinstance(o, dict):
                continue
            label = o.get("label")
            try:
                conf = float(o.get("confidence", 0.0))
            except (TypeError, ValueError):
                conf = 0.0
            bbox = o.get("bbox") or o.get("image_region")
            detected_objects.append({"label": label or "unknown", "confidence": max(0.0, min(1.0, conf)), "bbox": bbox})

    cb_raw = data.get("confidence_breakdown") or {}
    confidence_breakdown = {}
    if isinstance(cb_raw, dict):
        for k, v in cb_raw.items():
            try:
                confidence_breakdown[str(k)] = float(v)
            except (TypeError, ValueError):
                continue

    alt_raw = data.get("alternative_disaster_probabilities") or []
    alternative_disaster_probabilities = []
    if isinstance(alt_raw, list):
        for a in alt_raw:
            if not isinstance(a, dict):
                continue
            dtype = a.get("disaster_type")
            prob = a.get("probability", None)
            try:
                prob = float(prob) if prob is not None else None
            except (TypeError, ValueError):
                prob = None
            if dtype in [e.value for e in DisasterType] and prob is not None:
                alternative_disaster_probabilities.append({"disaster_type": dtype, "probability": max(0.0, min(1.0, prob))})

    # Parse detected_visual_features (new)
    dvf_raw = data.get("detected_visual_features") or []
    detected_visual_features = []
    if isinstance(dvf_raw, list):
        for f in dvf_raw:
            if not isinstance(f, dict):
                continue
            name = f.get("name") or f.get("label") or None
            desc = f.get("description")
            conf = None
            if f.get("confidence") is not None:
                try:
                    conf = float(f.get("confidence"))
                except (TypeError, ValueError):
                    conf = None
            image_region = f.get("image_region") or f.get("bbox")
            detected_visual_features.append({
                "name": name,
                "description": desc,
                "confidence": conf,
                "image_region": image_region,
            })

    # Parse Phase-1 observation fields (defensive/coercive)
    disaster_category = data.get("disaster_category") or None
    location_type = data.get("location_type") or None

    def _as_float(v):
        try:
            return float(v)
        except (TypeError, ValueError):
            return None

    def _as_int(v):
        try:
            return int(v)
        except (TypeError, ValueError):
            return None

    flood_depth_estimate_m = _as_float(data.get("flood_depth_estimate_m"))
    fire_intensity = _as_float(data.get("fire_intensity"))
    if fire_intensity is not None:
        fire_intensity = max(0.0, min(100.0, fire_intensity))

    smoke_density = _as_float(data.get("smoke_density"))
    if smoke_density is not None:
        smoke_density = max(0.0, min(100.0, smoke_density))

    water_velocity_m_s = _as_float(data.get("water_velocity_m_s"))

    road_blockage_percentage = _as_float(data.get("road_blockage_percentage"))
    if road_blockage_percentage is not None:
        road_blockage_percentage = max(0.0, min(100.0, road_blockage_percentage))

    visibility_m = _as_float(data.get("visibility_m"))

    estimated_buildings_affected = _as_int(data.get("estimated_buildings_affected"))
    estimated_vehicles_affected = _as_int(data.get("estimated_vehicles_affected"))
    estimated_people = _as_int(data.get("estimated_people"))
    estimated_children = _as_int(data.get("estimated_children"))
    estimated_elderly = _as_int(data.get("estimated_elderly"))
    estimated_animals = _as_int(data.get("estimated_animals"))

    estimated_economic_loss = _as_float(data.get("estimated_economic_loss"))

    reasoning = data.get("reasoning")

    normalized = {
        "disaster_type": dt,
        "confidence": confidence,
        "description": description,
        "visible_hazards": visible_hazards,
        "affected_area_estimate": affected_area_estimate,
        "evidence": evidence,
        "detected_objects": detected_objects,
        "reasoning": reasoning,
        "confidence_breakdown": confidence_breakdown,
        "alternative_disaster_probabilities": alternative_disaster_probabilities,
        "detected_visual_features": detected_visual_features,

        # Phase-1 observation fields (optional)
        "disaster_category": disaster_category,
        "location_type": location_type,
        "flood_depth_estimate_m": flood_depth_estimate_m,
        "fire_intensity": fire_intensity,
        "smoke_density": smoke_density,
        "water_velocity_m_s": water_velocity_m_s,
        "road_blockage_percentage": road_blockage_percentage,
        "visibility_m": visibility_m,
        "estimated_buildings_affected": estimated_buildings_affected,
        "estimated_vehicles_affected": estimated_vehicles_affected,
        "estimated_people": estimated_people,
        "estimated_children": estimated_children,
        "estimated_elderly": estimated_elderly,
        "estimated_animals": estimated_animals,
        "estimated_economic_loss": estimated_economic_loss,
    }

    # Pydantic model will validate and coerce as necessary
    return DetectionResult(**normalized)
