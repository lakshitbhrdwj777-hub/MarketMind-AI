"""Tests for Agent 2: Competitor Analysis Agent."""
from __future__ import annotations

import json
import pytest

from app.agents.base import GeminiClient
from app.agents.competitor_analysis import CompetitorAnalysisAgent

SAMPLE_CONTEXT = {
    "competitor_comparison": [
        {"brand_name": "AlphaBrand", "product_count": 2, "average_price": 250.0, "average_rating": 4.4, "value_score": 82.5, "strengths": ["Low price"], "weaknesses": []},
        {"brand_name": "BetaBrand", "product_count": 1, "average_price": 500.0, "average_rating": 3.8, "value_score": 60.0, "strengths": [], "weaknesses": ["High price"]},
    ],
    "demo_product_count": 3,
}


@pytest.mark.agents
def test_competitor_agent_demo_mode_uses_exact_metrics():
    agent = CompetitorAnalysisAgent(client=GeminiClient(api_key=""))
    res = agent.run(SAMPLE_CONTEXT)
    assert res["agent_name"] == "competitor_analysis_agent"
    assert res["status"] == "completed"
    assert "AlphaBrand" in res["output_json"]["competitive_landscape_notes"][0]
    assert "82.5" in res["output_json"]["competitive_landscape_notes"][0]


@pytest.mark.agents
def test_competitor_agent_handles_malformed_ai_response():
    def bad_transport(_url, _body):
        return {"candidates": [{"content": {"parts": [{"text": "NOT VALID JSON!!!"}]}}]}

    agent = CompetitorAnalysisAgent(client=GeminiClient(api_key="fake-test-key-1234", transport=bad_transport))
    res = agent.run(SAMPLE_CONTEXT)
    assert res["status"] == "failed"
    assert res["execution_mode"] == "fallback_error"
    assert len(res["output_json"]["brand_assessments"]) == 2


@pytest.mark.agents
def test_competitor_agent_missing_data():
    agent = CompetitorAnalysisAgent(client=GeminiClient(api_key=""))
    res = agent.run({"competitor_comparison": []})
    assert res["status"] == "insufficient_data"


@pytest.mark.agents
def test_competitor_agent_mocked_live_success():
    def mock_transport(_url, _body):
        return {"candidates": [{"content": {"parts": [{"text": json.dumps({
            "summary": "AlphaBrand leads with value score 82.5.",
            "brand_assessments": [],
            "competitive_landscape_notes": ["BetaBrand is priced at $500.00"],
            "data_warnings": [],
        })}]}}]}

    agent = CompetitorAnalysisAgent(client=GeminiClient(api_key="fake-test-key-1234", transport=mock_transport))
    res = agent.run(SAMPLE_CONTEXT)
    assert res["execution_mode"] == "gemini_live"
    assert "82.5" in res["output_json"]["summary"]
