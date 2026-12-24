import os
from dotenv import load_dotenv

load_dotenv()


def _as_bool(name, default=False):
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "dev-only-change-me")
    DEBUG = os.getenv("FLASK_ENV") == "development"

    AI_BASE_URL = os.getenv(
        "AI_BASE_URL", "https://api.openai.com/v1"
    ).rstrip("/")
    AI_API_KEY = os.getenv("AI_API_KEY", "")
    AI_MODEL = os.getenv("AI_MODEL", "")

    AI_FALLBACK_BASE_URL = os.getenv(
        "AI_FALLBACK_BASE_URL", ""
    ).rstrip("/")
    AI_FALLBACK_API_KEY = os.getenv("AI_FALLBACK_API_KEY", "")
    AI_FALLBACK_MODEL = os.getenv("AI_FALLBACK_MODEL", "")

    AI_TIMEOUT_SECONDS = int(os.getenv("AI_TIMEOUT_SECONDS", "45"))
    AI_MAX_OUTPUT_TOKENS = int(os.getenv("AI_MAX_OUTPUT_TOKENS", "1800"))

    NOVA_INTERNAL_API_KEY = os.getenv("NOVA_INTERNAL_API_KEY", "")
    DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///nova_ai.db")

    # Flask's signed session cookie is only an anonymous session identifier,
    # not customer authentication. A real login system is a later release.
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = _as_bool(
        "SESSION_COOKIE_SECURE",
        default=os.getenv("FLASK_ENV") != "development"
    )
    PERMANENT_SESSION_LIFETIME = 60 * 60 * 24 * 7

    MAX_CONTENT_LENGTH = 32 * 1024
