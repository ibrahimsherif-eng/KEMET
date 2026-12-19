"""Server-side AI credential lookup with a legacy Gemini name fallback."""
import os

KEY_NAME = "KEMET_AI_API_KEY"
LEGACY_KEY_NAME = "GEMINI_API_KEY"


def current_key() -> str:
    """An explicitly set new name wins, even when cleared in Settings."""
    if KEY_NAME in os.environ:
        return os.environ[KEY_NAME].strip()
    return os.getenv(LEGACY_KEY_NAME, "").strip()
