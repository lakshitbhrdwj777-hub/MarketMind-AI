"""Send a minimal test request to the configured Gemini Developer API."""
from __future__ import annotations

import os
import re
from pathlib import Path

from dotenv import dotenv_values


_CREDENTIAL_PATTERN = re.compile(
    r"(?i)(?:authorization|proxy-authorization|x-goog-api-key|x-api-key|api-key)"
    r"\s*['\"]?\s*[:=]\s*['\"]?[^,}\r\n]*"
)
_HEADERS_PATTERN = re.compile(
    r"(?is)\b(?:request\s+)?headers?\s*[:=]\s*(?:\{.*?\}|\[.*?\]|[^\r\n]*)"
)
_URL_PATTERN = re.compile(r"https?://[^\s<>\"']+", re.IGNORECASE)
_BEARER_PATTERN = re.compile(r"(?i)\bBearer\s+[^\s,;\"']+")
_TOKEN_PATTERN = re.compile(
    r"(?i)\b(?:access[_-]?token|refresh[_-]?token|id[_-]?token)\b"
    r"\s*[:=]\s*[^,\s}\]]+"
)


class ConfigurationError(Exception):
    """Raised when the required Gemini settings are not configured."""


def _load_gemini_settings() -> tuple[str, str]:
    backend_dir = Path(__file__).resolve().parents[1]
    project_dir = backend_dir.parent
    env_path = backend_dir / ".env"
    if not env_path.is_file():
        env_path = project_dir / ".env"

    if not env_path.is_file():
        raise ConfigurationError(
            "No .env file found at backend/.env or the project root."
        )

    values = dotenv_values(env_path, interpolate=False)
    for name in ("GEMINI_API_KEY", "GEMINI_MODEL"):
        value = values.get(name)
        if value is None or not value.strip():
            raise ConfigurationError(f"{name} is missing from {env_path}.")
        os.environ[name] = value.strip()

    return os.environ["GEMINI_API_KEY"], os.environ["GEMINI_MODEL"]


def _get_http_status(error: Exception) -> int | None:
    for candidate in (
        getattr(error, "code", None),
        getattr(error, "status_code", None),
        getattr(getattr(error, "response", None), "status_code", None),
    ):
        if isinstance(candidate, int) and 100 <= candidate <= 599:
            return candidate
    return None


def _sanitize_error_message(error: Exception, api_key: str) -> str:
    message = getattr(error, "message", None)
    if not isinstance(message, str) or not message.strip():
        message = str(error)

    if api_key:
        message = message.replace(api_key, "[REDACTED]")
    message = _HEADERS_PATTERN.sub("[request headers omitted]", message)
    message = _URL_PATTERN.sub("[URL omitted]", message)
    message = _BEARER_PATTERN.sub("Bearer [REDACTED]", message)
    message = _TOKEN_PATTERN.sub("[token omitted]", message)
    message = _CREDENTIAL_PATTERN.sub("[credential field omitted]", message)
    message = " ".join(message.split())
    return message[:500] or "No safe error message was provided."


def _troubleshooting_guidance(error: Exception, status: int | None) -> str:
    details = " ".join(
        str(value)
        for value in (
            getattr(error, "status", ""),
            getattr(error, "message", ""),
        )
        if value
    ).lower()
    error_type = type(error).__name__.lower()

    if isinstance(error, ConfigurationError):
        return (
            "Set GEMINI_API_KEY and GEMINI_MODEL in backend/.env "
            "or the project-root .env."
        )
    if status == 429 or any(
        term in details for term in ("quota", "rate limit", "resource_exhausted")
    ):
        return "Check the Gemini API quota and rate limits for this AI Studio project, then retry."
    if status == 401 or any(
        term in details
        for term in (
            "unauthenticated",
            "invalid api key",
            "api key not valid",
            "api_key_invalid",
        )
    ):
        return "Verify the AI Studio API key is active and belongs to the intended Gemini Developer API project."
    if status == 403 or "permission_denied" in details:
        return "Check API-key restrictions, project permissions, and Gemini Developer API access."
    if status == 404 or any(
        term in details for term in ("model not found", "not_found")
    ):
        return (
            "Confirm GEMINI_MODEL is available to the Gemini Developer API for "
            "this key; use the exact model ID shown in AI Studio."
        )
    if any(
        term in error_type for term in ("timeout", "connect", "network", "proxy", "ssl")
    ) or any(
        term in details
        for term in ("timed out", "connection", "network", "dns", "proxy", "name resolution")
    ):
        return "Check network, DNS, proxy, and firewall access to the Gemini API."
    if status is not None and status >= 500:
        return "The Gemini API returned a server error; check service status and retry later."
    return "Check the sanitized message, model ID, and API-key access in Google AI Studio."


def main() -> int:
    api_key = ""
    try:
        api_key, model = _load_gemini_settings()
        from google import genai

        with genai.Client(api_key=api_key) as client:
            response = client.models.generate_content(
                model=model,
                contents="Explain what MarketMind AI does in one sentence.",
            )

        if not response.text:
            print("Gemini connection failed: the model returned an empty response.")
            return 1

        print(response.text)
        print("Gemini connection successful.")
        return 0
    except Exception as error:
        status = _get_http_status(error)
        status_text = str(status) if status is not None else "unavailable"
        safe_message = _sanitize_error_message(error, api_key)
        guidance = _troubleshooting_guidance(error, status)
        print("Gemini connection failed.")
        print(f"Exception: {type(error).__name__}")
        print(f"HTTP status: {status_text}")
        print(f"Message: {safe_message}")
        print(f"Guidance: {guidance}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
