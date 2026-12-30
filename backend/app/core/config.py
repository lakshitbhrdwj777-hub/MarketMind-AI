"""Application settings loaded strictly from environment variables."""
from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path
from typing import List


def _load_dotenv_if_present() -> None:
    """Minimal .env loader so local Windows runs work without extra packages."""
    for candidate in (Path(".env"), Path(__file__).resolve().parents[3] / ".env"):
        if candidate.is_file():
            file_values = {}
            for raw_line in candidate.read_text(encoding="utf-8").splitlines():
                line = raw_line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                key, value = line.split("=", 1)
                key = key.strip()
                value = value.strip().strip('"').strip("'")
                file_values[key] = value
            for key, value in file_values.items():
                if not os.environ.get(key, "").strip():
                    os.environ[key] = value
            break


_load_dotenv_if_present()


class Settings:
    """Centralized configuration with safe development defaults."""

    def __init__(self) -> None:
        self.app_name: str = os.getenv("APP_NAME", "MarketMind AI")
        self.app_env: str = os.getenv("APP_ENV", "development").lower()
        self.debug: bool = os.getenv("DEBUG", "false").lower() in ("1", "true", "yes")
        self.secret_key: str = os.getenv(
            "SECRET_KEY",
            "dev-only-insecure-secret-key-replace-in-production-32chars!",
        )
        self.access_token_expire_minutes: int = int(
            os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "480")
        )
        origins_raw = os.getenv(
            "ALLOWED_ORIGINS",
            "http://localhost:5173,http://127.0.0.1:5173,http://localhost:4173",
        )
        self.allowed_origins: List[str] = [
            o.strip() for o in origins_raw.split(",") if o.strip()
        ]

        # Database
        self.database_url: str = os.getenv(
            "DATABASE_URL", "sqlite:///./marketmind_dev.db"
        )
        self.test_database_url: str = os.getenv("TEST_DATABASE_URL", "")

        # Gemini AI integration
        self.gemini_api_key: str = os.getenv("GEMINI_API_KEY", "").strip()
        self.gemini_model: str = os.getenv("GEMINI_MODEL", "gemini-2.0-flash").strip()
        self.ai_request_timeout_seconds: int = int(
            os.getenv("AI_REQUEST_TIMEOUT_SECONDS", "30")
        )

        # Demonstration seed settings (explicitly labeled as demo_sample data)
        self.seed_demo_data: bool = os.getenv("SEED_DEMO_DATA", "true").lower() in (
            "1",
            "true",
            "yes",
        )
        self.demo_admin_email: str = os.getenv(
            "DEMO_ADMIN_EMAIL", "admin@marketmind.local"
        )
        self.demo_admin_password: str = os.getenv(
            "DEMO_ADMIN_PASSWORD", "ChangeMeAdmin!123"
        )
        self.demo_analyst_email: str = os.getenv(
            "DEMO_ANALYST_EMAIL", "analyst@marketmind.local"
        )
        self.demo_analyst_password: str = os.getenv(
            "DEMO_ANALYST_PASSWORD", "ChangeMeAnalyst!123"
        )

        # Upload restrictions
        self.max_upload_size_mb: int = int(os.getenv("MAX_UPLOAD_SIZE_MB", "10"))
        self.max_upload_size_bytes: int = self.max_upload_size_mb * 1024 * 1024
        ext_raw = os.getenv("ALLOWED_UPLOAD_EXTENSIONS", ".csv,.xlsx,.xls")
        self.allowed_upload_extensions: List[str] = [
            e.strip().lower() for e in ext_raw.split(",") if e.strip()
        ]

    @property
    def is_gemini_configured(self) -> bool:
        return bool(self.gemini_api_key and len(self.gemini_api_key) >= 10)

    @property
    def is_sqlite(self) -> bool:
        return self.database_url.startswith("sqlite")


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
