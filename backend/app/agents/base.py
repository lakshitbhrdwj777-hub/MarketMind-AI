"""Shared Gemini API client and base agent contract.

Enforces grounding rules so agents never invent prices, specs, reviews, or
market statistics. Falls back transparently to `demo_mode` when GEMINI_API_KEY
is not configured, and handles API errors/unexpected outputs safely.
"""
from __future__ import annotations

import json
import time
from abc import ABC, abstractmethod
from typing import Any, Callable, Dict, Optional

import httpx

from app.core.config import settings
from app.core.logging import logger


GROUNDING_SYSTEM_RULES = (
    "You are a specialist AI agent inside MarketMind AI. "
    "STRICT GROUNDING RULES: "
    "1. Use ONLY the verified database metrics and analytics provided in the prompt JSON. "
    "2. NEVER invent product prices, specifications, customer reviews, or market statistics. "
    "3. Explicitly state when data is missing, sparse, or marked as demonstration data. "
    "4. Always return valid JSON matching the requested schema."
)


class GeminiClient:
    """Thin, injectable HTTP client for the Google Gemini generateContent API."""

    def __init__(
        self,
        api_key: Optional[str] = None,
        model: Optional[str] = None,
        timeout_seconds: Optional[int] = None,
        transport: Optional[Callable[[str, Dict[str, Any]], Dict[str, Any]]] = None,
    ) -> None:
        self.api_key = settings.gemini_api_key if api_key is None else api_key
        self.model = model or settings.gemini_model
        self.timeout_seconds = timeout_seconds or settings.ai_request_timeout_seconds
        self._transport = transport

    @property
    def is_configured(self) -> bool:
        if self._transport is not None:
            return True
        return bool(self.api_key and len(self.api_key.strip()) >= 10)

    def generate_json(self, system_instruction: str, user_payload: Dict[str, Any]) -> Dict[str, Any]:
        """Call Gemini API and parse structured JSON output."""
        if not self.is_configured:
            raise RuntimeError("GEMINI_API_KEY is not configured.")

        endpoint = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{self.model}:generateContent"
        )
        request_body = {
            "system_instruction": {"parts": [{"text": f"{GROUNDING_SYSTEM_RULES}\n\n{system_instruction}"}]},
            "contents": [
                {
                    "role": "user",
                    "parts": [{"text": json.dumps(user_payload, default=str)}],
                }
            ],
            "generationConfig": {
                "temperature": 0.2,
                "responseMimeType": "application/json",
            },
        }

        if self._transport is not None:
            raw = self._transport(endpoint, request_body)
        else:
            headers = {"Content-Type": "application/json", "x-goog-api-key": self.api_key}
            with httpx.Client(timeout=self.timeout_seconds) as client:
                resp = client.post(endpoint, headers=headers, json=request_body)
                resp.raise_for_status()
                raw = resp.json()

        return self._extract_json_from_response(raw)

    @staticmethod
    def _extract_json_from_response(raw: Dict[str, Any]) -> Dict[str, Any]:
        if not isinstance(raw, dict):
            raise ValueError("Unexpected AI response format: expected JSON object.")
        candidates = raw.get("candidates")
        if not candidates or not isinstance(candidates, list):
            raise ValueError("Unexpected AI response: missing 'candidates'.")
        parts = candidates[0].get("content", {}).get("parts", [])
        if not parts or "text" not in parts[0]:
            raise ValueError("Unexpected AI response: missing text content.")
        text = str(parts[0]["text"]).strip()
        if text.startswith("```"):
            lines = text.splitlines()
            text = "\n".join(line for line in lines if not line.strip().startswith("```")).strip()
        parsed = json.loads(text)
        if not isinstance(parsed, dict):
            raise ValueError("AI output JSON must be an object.")
        return parsed


class BaseAgent(ABC):
    """Abstract base for all five specialized MarketMind AI agents."""

    agent_name: str = "base_agent"
    role_description: str = ""
    system_instruction: str = ""

    def __init__(self, client: Optional[GeminiClient] = None) -> None:
        self.client = client or GeminiClient()

    @abstractmethod
    def build_fallback_output(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Produce deterministic, strictly data-grounded output when Gemini is unconfigured."""

    @abstractmethod
    def has_sufficient_data(self, context: Dict[str, Any]) -> bool:
        """Check whether context has enough real/sample data to perform analysis."""

    def run(self, context: Dict[str, Any]) -> Dict[str, Any]:
        start = time.perf_counter()

        if not self.has_sufficient_data(context):
            duration_ms = int((time.perf_counter() - start) * 1000)
            return {
                "agent_name": self.agent_name,
                "execution_mode": "demo_mode" if not self.client.is_configured else "gemini_live",
                "status": "insufficient_data",
                "prompt_summary": f"{self.agent_name} skipped LLM call due to insufficient input data.",
                "output_json": {
                    "summary": "Insufficient data available to produce a grounded analysis. Add products, prices, or reviews first.",
                    "findings": [],
                    "data_warnings": ["No sufficient records matched the selected scope."],
                    "grounded_in_records": 0,
                },
                "confidence_note": "Insufficient data — no fabricated claims generated.",
                "duration_ms": duration_ms,
                "error_message": None,
            }

        if not self.client.is_configured:
            output = self.build_fallback_output(context)
            duration_ms = int((time.perf_counter() - start) * 1000)
            return {
                "agent_name": self.agent_name,
                "execution_mode": "demo_mode",
                "status": "completed",
                "prompt_summary": f"{self.agent_name} executed in safe grounded demonstration mode (GEMINI_API_KEY not set).",
                "output_json": output,
                "confidence_note": "Demonstration Mode: narrative synthesized deterministically from verified DB analytics without external Gemini API call.",
                "duration_ms": duration_ms,
                "error_message": None,
            }

        try:
            ai_output = self.client.generate_json(self.system_instruction, context)
            if "summary" not in ai_output:
                raise ValueError("AI response missing required 'summary' field.")
            duration_ms = int((time.perf_counter() - start) * 1000)
            return {
                "agent_name": self.agent_name,
                "execution_mode": "gemini_live",
                "status": "completed",
                "prompt_summary": f"{self.agent_name} executed via Gemini ({self.client.model}).",
                "output_json": ai_output,
                "confidence_note": "Generated by Gemini using deterministic Python analytics as grounding context.",
                "duration_ms": duration_ms,
                "error_message": None,
            }
        except Exception as exc:
            logger.warning("Agent %s failed calling Gemini: %s", self.agent_name, exc)
            fallback = self.build_fallback_output(context)
            duration_ms = int((time.perf_counter() - start) * 1000)
            return {
                "agent_name": self.agent_name,
                "execution_mode": "fallback_error",
                "status": "failed",
                "prompt_summary": f"{self.agent_name} encountered an AI API/response error and returned deterministic grounded fallback.",
                "output_json": fallback,
                "confidence_note": "External AI call failed; showing deterministic grounded output only.",
                "duration_ms": duration_ms,
                "error_message": str(exc)[:500],
            }
