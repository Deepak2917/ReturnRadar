"""Server-side configuration for ReturnRadar.

Loads environment variables from the project root `.env` file without ever
exposing secret values in logs, error messages, or API responses.
"""

from __future__ import annotations

import os
from datetime import date, datetime
from functools import lru_cache
from pathlib import Path
from zoneinfo import ZoneInfo

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[2]
ENV_PATH = PROJECT_ROOT / ".env"

if ENV_PATH.exists():
    load_dotenv(dotenv_path=ENV_PATH, override=False)


class Settings:
    """Application settings loaded from environment variables."""

    def __init__(self) -> None:
        self.app_name: str = "ReturnRadar"
        self.app_env: str = os.getenv("APP_ENV", "development")
        self.app_timezone: str = os.getenv("APP_TIMEZONE", "Asia/Kolkata")
        self.tz: ZoneInfo = ZoneInfo(self.app_timezone)

        # Param 2 Embedding API configuration (server-side only)
        self._param_api_key: str = os.getenv("PARAM_API_KEY", "").strip()
        self.param_api_url: str = os.getenv("PARAM_API_URL", "").strip()
        self.param_model_id: str = os.getenv("PARAM_MODEL_ID", "").strip()
        self.param_spec_path: Path = PROJECT_ROOT / "PARAM_API_SPEC.md"

        # Database configuration
        default_db = f"sqlite:///{(PROJECT_ROOT / 'returnradar.db').as_posix()}"
        self.database_url: str = os.getenv("DATABASE_URL", default_db)

        # Demo reference date (16 Dec 2026 per hackathon reproducibility brief)
        demo_date_str = os.getenv("DEMO_REFERENCE_DATE", "2026-12-16")
        self.demo_reference_date: date = date.fromisoformat(demo_date_str)

        # Competition API access cutoff (17 Dec 2026 18:00 IST)
        self.api_expiration_ist: datetime = datetime(2026, 12, 17, 18, 0, 0, tzinfo=self.tz)

        # Upload & security constraints
        self.max_upload_bytes: int = 5 * 1024 * 1024  # 5 MB
        self.max_query_length: int = 1000
        self.allowed_origins: list[str] = [
            "http://localhost:5173",
            "http://127.0.0.1:5173",
            "http://localhost:4173",
            "http://127.0.0.1:4173",
        ]

        # Retrieval thresholds (calibrated on independent dev split)
        self.product_match_threshold: float = 0.42
        self.product_ambiguity_margin: float = 0.06
        self.issue_match_threshold: float = 0.56
        self.policy_match_threshold: float = 0.53

    @property
    def has_param_credentials(self) -> bool:
        """Return True when all required Param 2 env vars are populated."""
        return bool(self._param_api_key and self.param_api_url and self.param_model_id)

    @property
    def has_param_spec(self) -> bool:
        """Return True when official PARAM_API_SPEC.md is present."""
        return self.param_spec_path.exists()

    @property
    def is_param_configured(self) -> bool:
        """Return True only when credentials and official API configuration exist."""
        return self.has_param_credentials

    def get_param_api_key(self) -> str:
        """Return the raw API key strictly for server-side HTTP headers."""
        return self._param_api_key

    def is_api_expired(self, now: datetime | None = None) -> bool:
        """Return True if current IST time is past the competition API cutoff."""
        current = now or datetime.now(self.tz)
        if current.tzinfo is None:
            current = current.replace(tzinfo=self.tz)
        return current >= self.api_expiration_ist

    def safe_public_status(self) -> dict[str, object]:
        """Return non-sensitive configuration metadata for health checks."""
        return {
            "app_name": self.app_name,
            "app_env": self.app_env,
            "timezone": self.app_timezone,
            "param_configured": self.is_param_configured,
            "param_spec_present": self.has_param_spec,
            "param_model_id": self.param_model_id or None,
            "api_expired": self.is_api_expired(),
            "demo_reference_date": self.demo_reference_date.isoformat(),
        }

    def __repr__(self) -> str:
        return (
            f"Settings(app_env={self.app_env!r}, timezone={self.app_timezone!r}, "
            f"param_configured={self.is_param_configured})"
        )


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached settings instance."""
    return Settings()
