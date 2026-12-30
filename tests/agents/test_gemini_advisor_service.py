from __future__ import annotations

import asyncio
import json
from types import SimpleNamespace

import pytest

from app.services import gemini_advisor
from app.services.gemini_advisor import GeminiAdvisorError, GeminiAdvisorService


class FakeModels:
    def __init__(self, response=None, error=None):
        self.response = response
        self.error = error
        self.request = None

    async def generate_content(self, **kwargs):
        self.request = kwargs
        if self.error:
            raise self.error
        return self.response


class FakeAsyncClient:
    def __init__(self, models):
        self.models = models

    async def __aenter__(self):
        return self

    async def __aexit__(self, *_args):
        return None


@pytest.mark.asyncio
async def test_advisor_service_uses_async_sdk_and_returns_model_text(monkeypatch):
    models = FakeModels(response=SimpleNamespace(text="Verified test response."))
    async_client = FakeAsyncClient(models)
    options = {}

    class FakeClient:
        def __init__(self, **kwargs):
            options.update(kwargs)
            self.aio = async_client

    monkeypatch.setattr(gemini_advisor.genai, "Client", FakeClient)
    service = GeminiAdvisorService(
        api_key="test-api-key-value",
        model="test-model",
        timeout_seconds=4,
    )

    answer = await service.answer(
        "Summarize the data.",
        [{"role": "user", "content": "Previous question"}],
        {"pricing_summary": {"total_products": 2}},
    )

    assert answer == "Verified test response."
    assert options["http_options"].timeout == 4000
    assert models.request["model"] == "test-model"
    payload = json.loads(models.request["contents"])
    assert payload["current_question"] == "Summarize the data."
    assert payload["conversation_history"][0]["content"] == "Previous question"
    assert payload["verified_marketmind_analytics"]["pricing_summary"]["total_products"] == 2


@pytest.mark.asyncio
async def test_advisor_service_returns_safe_rate_limit_error(monkeypatch):
    api_error = gemini_advisor.errors.APIError(
        429,
        {"error": {"code": 429, "message": "private provider details"}},
    )
    models = FakeModels(error=api_error)
    async_client = FakeAsyncClient(models)

    class FakeClient:
        def __init__(self, **_kwargs):
            self.aio = async_client

    monkeypatch.setattr(gemini_advisor.genai, "Client", FakeClient)
    service = GeminiAdvisorService(api_key="test-api-key-value")

    with pytest.raises(GeminiAdvisorError) as error:
        await service.answer("Question", [], {})

    assert error.value.status_code == 429
    assert "rate-limited" in str(error.value)
    assert "private provider details" not in str(error.value)


@pytest.mark.asyncio
async def test_advisor_service_requires_api_key():
    service = GeminiAdvisorService(api_key="")

    with pytest.raises(GeminiAdvisorError, match="not configured"):
        await service.answer("Question", [], {})


@pytest.mark.asyncio
async def test_advisor_service_reports_timeout_without_provider_details(monkeypatch):
    async_client = FakeAsyncClient(FakeModels())

    class FakeClient:
        def __init__(self, **_kwargs):
            self.aio = async_client

    async def timeout_request(awaitable, timeout):
        awaitable.close()
        raise asyncio.TimeoutError

    monkeypatch.setattr(gemini_advisor.genai, "Client", FakeClient)
    monkeypatch.setattr(gemini_advisor.asyncio, "wait_for", timeout_request)
    service = GeminiAdvisorService(api_key="test-api-key-value")

    with pytest.raises(GeminiAdvisorError) as error:
        await service.answer("Question", [], {})

    assert error.value.status_code == 504
    assert "timed out" in str(error.value)
