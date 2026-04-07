"""
Application configuration using pydantic-settings.
Loads from environment variables and .env file.
"""

from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # --- API Metadata ---
    APP_TITLE: str = "Trade Opportunities API"
    APP_DESCRIPTION: str = (
        "Analyzes market data and provides trade opportunity insights "
        "for specific sectors in India."
    )
    APP_VERSION: str = "1.0.0"

    # --- Groq AI ---
    GROQ_API_KEY: str = "your_groq_api_key_here"
    GROQ_MODEL: str = "llama-3.3-70b-versatile"

    # --- JWT Authentication ---
    JWT_SECRET: str = "super-secret-key-change-in-production-2024"
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRY_MINUTES: int = 60

    # --- Rate Limiting ---
    RATE_LIMIT_RPM: int = 10  # requests per minute

    # --- Session ---
    SESSION_TTL_MINUTES: int = 120  # auto-cleanup stale sessions after 2 hours

    # --- Debug ---
    DEBUG: bool = False

    model_config = {
        "env_file": ".env",
        "env_file_encoding": "utf-8",
        "case_sensitive": True,
    }


@lru_cache()
def get_settings() -> Settings:
    """Cached settings singleton."""
    return Settings()
