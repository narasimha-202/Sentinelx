"""
TranslationAgent: generates clear, actionable emergency instructions for
civilians in multiple languages, tailored to the disaster type and severity.
"""
import asyncio
from typing import List

from app.services.gemini_service import generate_text
from app.models.schemas import DetectionResult, SeverityResult, RescuePlan, MultilingualGuidance
from app.config import settings

SYSTEM_INSTRUCTION = """You write short, clear, calm emergency safety instructions
for civilians affected by a disaster, in the requested language. Use simple
vocabulary, numbered steps, and no technical jargon. Maximum 120 words."""


async def _generate_one(
    lang_code: str, detection: DetectionResult, severity: SeverityResult, rescue: RescuePlan
) -> MultilingualGuidance:
    lang_name = settings.SUPPORTED_LANGUAGES.get(lang_code, lang_code)
    prompt = (
        f"Write civilian safety instructions in {lang_name} for a "
        f"{detection.disaster_type.value.replace('_', ' ')} of {severity.level.value} severity. "
        f"Evacuation recommended: {rescue.evacuation_recommended}. "
        "Give numbered, actionable steps. Respond only in that language."
    )
    text = await generate_text(prompt=prompt, system_instruction=SYSTEM_INSTRUCTION)
    return MultilingualGuidance(language_code=lang_code, language_name=lang_name, instructions=text)


async def run_translation(
    languages: List[str], detection: DetectionResult, severity: SeverityResult, rescue: RescuePlan
) -> List[MultilingualGuidance]:
    languages = languages or ["en"]
    tasks = [_generate_one(lc, detection, severity, rescue) for lc in languages]
    return await asyncio.gather(*tasks)
