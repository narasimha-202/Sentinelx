"""
Central configuration for SentinelX AI backend.
All secrets are loaded from environment variables — never hardcode keys.
"""
import os
from dotenv import load_dotenv

load_dotenv()


class Settings:
    # --- Gemini (Vision + LLM) ---
    GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "")
    GEMINI_VISION_MODEL: str = os.getenv("GEMINI_VISION_MODEL", "gemini-2.5-pro")
    GEMINI_TEXT_MODEL: str = os.getenv("GEMINI_TEXT_MODEL", "gemini-2.5-flash")

    # --- Firebase ---
    FIREBASE_CREDENTIALS_PATH: str = os.getenv(
        "FIREBASE_CREDENTIALS_PATH", "firebase-service-account.json"
    )
    FIREBASE_STORAGE_BUCKET: str = os.getenv("FIREBASE_STORAGE_BUCKET", "")

    # --- Google Maps ---
    GOOGLE_MAPS_API_KEY: str = os.getenv("GOOGLE_MAPS_API_KEY", "")

    # --- App ---
    ENV: str = os.getenv("ENV", "development")
    ALLOWED_ORIGINS: list = os.getenv("ALLOWED_ORIGINS", "http://localhost:5173").split(",")
    MAX_UPLOAD_MB: int = int(os.getenv("MAX_UPLOAD_MB", "25"))
    REPORTS_DIR: str = os.getenv("REPORTS_DIR", "generated_reports")
    UPLOADS_DIR: str = os.getenv("UPLOADS_DIR", "uploads")

    # --- Severity thresholds (0-100 scale produced by SeverityAgent) ---
    SEVERITY_LOW_MAX: int = 33
    SEVERITY_MEDIUM_MAX: int = 66  # above this => HIGH/CRITICAL

    SUPPORTED_LANGUAGES = {
        "en": "English",
        "te": "Telugu",
        "hi": "Hindi",
        "ta": "Tamil",
        "kn": "Kannada",
        "es": "Spanish",
    }


settings = Settings()

os.makedirs(settings.REPORTS_DIR, exist_ok=True)
os.makedirs(settings.UPLOADS_DIR, exist_ok=True)
