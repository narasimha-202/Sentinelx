"""
RescueAgent: produces a prioritized action plan and resource list based on
the detection + severity assessment. Pure text/LLM reasoning, no image needed.
"""
from app.services.gemini_service import generate_json
from app.models.schemas import DetectionResult, SeverityResult, RescuePlan, RescueAction

SYSTEM_INSTRUCTION = """You are a rescue-operations planning AI supporting human
emergency dispatchers (you assist, you do not replace their judgment or authority).
Given a disaster type and severity assessment, produce a prioritized, practical
rescue/response plan. Respond ONLY with JSON:
{
  "actions": [
    {"priority": 1, "action": "<specific action>", "responsible_party": "<e.g. Fire Dept, Medical, Civil Defense, Police>", "timeframe": "<e.g. Immediate, Within 1 hour, Within 24 hours>"}
  ],
  "resources_needed": ["<resource1>", "<resource2>"],
  "evacuation_recommended": <true|false>,
  "evacuation_notes": "<short notes or empty string>"
}
Include 3-6 actions ordered by priority (1 = most urgent)."""


async def run_rescue_plan(detection: DetectionResult, severity: SeverityResult) -> RescuePlan:
    prompt = (
        f"Disaster type: {detection.disaster_type.value}. "
        f"Severity: {severity.level.value} (score {severity.score}/100). "
        f"Severity reasoning: {severity.reasoning}. "
        f"People at risk: {severity.estimated_people_at_risk}. "
        f"Infrastructure damage: {severity.infrastructure_damage}. "
        "Produce the rescue plan JSON only."
    )
    data = await generate_json(prompt=prompt, system_instruction=SYSTEM_INSTRUCTION)
    actions = [RescueAction(**a) for a in data.get("actions", [])]
    return RescuePlan(
        actions=actions,
        resources_needed=data.get("resources_needed", []),
        evacuation_recommended=bool(data.get("evacuation_recommended", False)),
        evacuation_notes=data.get("evacuation_notes"),
    )
