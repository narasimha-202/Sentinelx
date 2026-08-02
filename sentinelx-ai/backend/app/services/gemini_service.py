"""
Thin wrapper around Google's Gemini API (google-genai SDK).
All agents call through this service so model choice / retries / JSON parsing
are handled in exactly one place.
"""
import json
import re
import logging
from typing import Optional, List

from google import genai
from google.genai import types

from app.config import settings

logger = logging.getLogger("sentinelx.gemini")

_client: Optional[genai.Client] = None


def get_client() -> genai.Client:
    global _client
    if _client is None:
        if not settings.GEMINI_API_KEY:
            raise RuntimeError(
                "GEMINI_API_KEY is not set. Add it to your .env file."
            )
        _client = genai.Client(api_key=settings.GEMINI_API_KEY)
    return _client


def _extract_json(text: str) -> dict:
    """Gemini sometimes wraps JSON in markdown fences — strip them defensively."""
    cleaned = re.sub(r"^```(json)?|```$", "", text.strip(), flags=re.MULTILINE).strip()
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        # last resort: find the first {...} block
        match = re.search(r"\{.*\}", cleaned, re.DOTALL)
        if match:
            return json.loads(match.group(0))
        raise


async def generate_json(
    prompt: str,
    system_instruction: str,
    image_bytes: Optional[bytes] = None,
    image_mime_type: str = "image/jpeg",
    model: Optional[str] = None,
) -> dict:
    """
    Calls Gemini with a prompt (+ optional image) and forces JSON-only output.
    Returns a parsed dict. Raises on repeated failure.
    """
    client = get_client()
    chosen_model = model or (
        settings.GEMINI_VISION_MODEL if image_bytes else settings.GEMINI_TEXT_MODEL
    )

    contents = []
    if image_bytes:
        contents.append(
            types.Part.from_bytes(data=image_bytes, mime_type=image_mime_type)
        )
    contents.append(prompt)

    config = types.GenerateContentConfig(
        system_instruction=system_instruction,
        response_mime_type="application/json",
        temperature=0.2,
    )

    last_err = None
    for attempt in range(3):
        try:
            response = client.models.generate_content(
                model=chosen_model,
                contents=contents,
                config=config,
            )
            return _extract_json(response.text)
        except Exception as e:  # noqa: BLE001
            last_err = e
            logger.warning("Gemini call failed (attempt %s/3): %s", attempt + 1, e)
    raise RuntimeError(f"Gemini generation failed after retries: {last_err}")


async def generate_text(prompt: str, system_instruction: str, model: Optional[str] = None) -> str:
    client = get_client()
    chosen_model = model or settings.GEMINI_TEXT_MODEL
    config = types.GenerateContentConfig(
        system_instruction=system_instruction,
        temperature=0.3,
    )
    response = client.models.generate_content(
        model=chosen_model, contents=prompt, config=config
    )
    return response.text.strip()
