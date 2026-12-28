"""Tests for Agent 3: Pricing Intelligence Agent."""
from __future__ import annotations

import json
import pytest

from app.agents.base import GeminiClient
from app.agents.pricing_intelligence import PricingIntelligenceAgent

SAMPLE_CONTEXT = {
    "pricing_summary": {
        "total_products": 2, "priced_products": 2, "missing_price_count": 0,
        "average_price": 300.0, "median_price": 300.0, "min_price": 200.0, "max_price": 400.0, "price_range": 200.0,
    },
    "price_positioning": [
        {"name": "Budget X", "price": 200.0, "category_average": 300.0, "pct_from_avg": -33.33, "position": "below_market"},
        {"name": "Premium Y", "price": 400.0, "category_average": 300.0, "pct_from_avg": 33.33, "position": "above_market"},
    ],
    "historical_prices": {"total_observations": 4, "products": [{"product_id": 1, "trend": "falling"}]},
    "demo_product_count": 2,
}


@pytest.mark.agents
def test_pricing_agent_fallback_no_hallucinated_numbers():
    agent = PricingIntelligenceAgent(client=GeminiClient(api_key=""))
    res = agent.run(SAMPLE_CONTEXT)
    assert res["agent_name"] == "pricing_intelligence_agent"
    assert res["status"] == "completed"
    text = json.dumps(res["output_json"])
    assert "300.00" in text
    assert "200.00" in text
    assert "400.00" in text


@pytest.mark.agents
def test_pricing_agent_insufficient_when_no_prices():
    agent = PricingIntelligenceAgent(client=GeminiClient(api_key=""))
    res = agent.run({"pricing_summary": {"priced_products": 0}})
    assert res["status"] == "insufficient_data"


@pytest.mark.agents
def test_pricing_agent_unexpected_missing_summary_field():
    def bad_schema_transport(_url, _body):
        return {"candidates": [{"content": {"parts": [{"text": json.dumps({"wrong_key": "oops"})}]}}]}

    agent = PricingIntelligenceAgent(client=GeminiClient(api_key="fake-test-key-1234", transport=bad_schema_transport))
    res = agent.run(SAMPLE_CONTEXT)
    assert res["status"] == "failed"
    assert "missing required 'summary'" in res["error_message"].lower()
