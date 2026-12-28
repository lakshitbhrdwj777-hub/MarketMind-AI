"""Tests for Agent 4: Product Gap Agent."""
from __future__ import annotations

import pytest

from app.agents.base import GeminiClient
from app.agents.product_gap import ProductGapAgent

SAMPLE_CONTEXT = {
    "product_gaps": [
        {
            "feature_name": "Removable Battery",
            "classification": "high_opportunity",
            "evidence_score": 84.0,
            "customer_request_count": 4,
            "competitor_coverage_pct": 0.0,
            "evidence_summary": "4 customer requests with 0% competitor coverage.",
        },
        {
            "feature_name": "One-off Complaint",
            "classification": "insufficient_evidence",
            "evidence_score": 25.0,
            "customer_request_count": 1,
            "competitor_coverage_pct": 0.0,
            "evidence_summary": "Too sparse.",
        },
    ],
    "total_reviews": 4,
    "demo_product_count": 2,
}


@pytest.mark.agents
def test_product_gap_agent_separates_validated_from_sparse():
    agent = ProductGapAgent(client=GeminiClient(api_key=""))
    res = agent.run(SAMPLE_CONTEXT)
    assert res["agent_name"] == "product_gap_agent"
    assert res["status"] == "completed"
    opps = res["output_json"]["top_opportunities"]
    assert len(opps) == 1
    assert opps[0]["feature_name"] == "Removable Battery"
    assert any("One-off Complaint" in n for n in res["output_json"]["monitor_only_signals"])


@pytest.mark.agents
def test_product_gap_agent_missing_data():
    agent = ProductGapAgent(client=GeminiClient(api_key=""))
    res = agent.run({"product_gaps": []})
    assert res["status"] == "insufficient_data"
