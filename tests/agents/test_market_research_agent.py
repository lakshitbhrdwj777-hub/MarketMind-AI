"""Tests for Agent 1: Market Research Agent."""
from __future__ import annotations

import json
import pytest

from app.agents.base import GeminiClient
from app.agents.market_research import MarketResearchAgent

SAMPLE_CONTEXT = {
    "pricing_summary": {"total_products": 3, "priced_products": 3, "missing_price_count": 0, "average_price": 300.0, "min_price": 200.0, "max_price": 400.0},
    "category_distribution": [{"category_name": "Smartphones", "product_count": 3, "brand_count": 2, "average_price": 300.0}],
    "demo_product_count": 3,
}


@pytest.mark.agents
def test_market_research_agent_demo_fallback_grounded():
    agent = MarketResearchAgent(client=GeminiClient(api_key=""))
    res = agent.run(SAMPLE_CONTEXT)
    assert res["agent_name"] == "market_research_agent"
    assert res["execution_mode"] == "demo_mode"
    assert res["status"] == "completed"
    assert "300.00" in res["output_json"]["summary"]
    assert any("demonstration" in w.lower() for w in res["output_json"]["data_warnings"])


@pytest.mark.agents
def test_market_research_agent_mocked_gemini_live():
    def mock_transport(_url, body):
        payload_text = body["contents"][0]["parts"][0]["text"]
        assert "Smartphones" in payload_text
        return {
            "candidates": [{
                "content": {"parts": [{"text": json.dumps({
                    "summary": "Smartphones segment holds 3 products at $300.00 mean price.",
                    "category_highlights": ["Smartphones: 3 products"],
                    "trends": ["Mean price is $300.00"],
                    "data_warnings": ["Demo records"],
                })}]}
            }]
        }

    agent = MarketResearchAgent(client=GeminiClient(api_key="fake-test-key-1234", transport=mock_transport))
    res = agent.run(SAMPLE_CONTEXT)
    assert res["execution_mode"] == "gemini_live"
    assert res["status"] == "completed"
    assert "$300.00" in res["output_json"]["summary"]


@pytest.mark.agents
def test_market_research_agent_missing_data():
    agent = MarketResearchAgent(client=GeminiClient(api_key=""))
    res = agent.run({"pricing_summary": {"total_products": 0}, "category_distribution": []})
    assert res["status"] == "insufficient_data"


@pytest.mark.agents
def test_market_research_agent_handles_api_failure():
    def failing_transport(_url, _body):
        raise ConnectionError("Gemini endpoint unavailable")

    agent = MarketResearchAgent(client=GeminiClient(api_key="fake-test-key-1234", transport=failing_transport))
    res = agent.run(SAMPLE_CONTEXT)
    assert res["status"] == "failed"
    assert res["execution_mode"] == "fallback_error"
    assert "unavailable" in res["error_message"].lower()
    assert "300.00" in res["output_json"]["summary"]
