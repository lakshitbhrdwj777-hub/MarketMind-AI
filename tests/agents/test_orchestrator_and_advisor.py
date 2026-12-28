"""Tests for Agent 5: Business Recommendation Agent and full orchestrator."""
from __future__ import annotations

import pytest

from app.agents.base import GeminiClient
from app.agents.business_recommendation import BusinessRecommendationAgent
from app.agents.orchestrator import AgentOrchestrator


@pytest.mark.agents
def test_business_recommendation_agent_synthesizes_evidence():
    context = {
        "pricing_summary": {"total_products": 2, "average_price": 300.0},
        "product_gaps": [
            {
                "feature_name": "Washable Pre-Filter",
                "classification": "high_opportunity",
                "customer_request_count": 3,
                "competitor_coverage_pct": 0.0,
                "evidence_score": 80.0,
                "evidence_summary": "3 requests, 0% coverage.",
            }
        ],
        "price_positioning": [
            {"name": "Unit A", "price": 200.0, "category_average": 300.0, "pct_from_avg": -33.3, "position": "below_market"}
        ],
        "competitor_comparison": [{"brand_name": "Brand A", "value_score": 85.0, "average_price": 200.0}],
        "demo_product_count": 2,
    }
    agent = BusinessRecommendationAgent(client=GeminiClient(api_key=""))
    res = agent.run(context)
    assert res["agent_name"] == "business_recommendation_agent"
    assert res["status"] == "completed"
    titles = [r["title"] for r in res["output_json"]["recommendations"]]
    assert any("Washable Pre-Filter" in t for t in titles)


@pytest.mark.agents
def test_orchestrator_runs_all_five_agents_and_persists(db_session):
    orchestrator = AgentOrchestrator(client=GeminiClient(api_key=""))
    products = [
        {
            "id": 1, "name": "Prod 1", "category_id": 1, "category_name": "Tech",
            "brand_id": 1, "brand_name": "Brand A", "latest_price": 100.0, "avg_rating": 4.2,
            "review_count": 2, "is_demo": True, "attributes": [{"attr_key": "USB-C", "attr_value": "Yes", "is_feature": True}],
        },
        {
            "id": 2, "name": "Prod 2", "category_id": 1, "category_name": "Tech",
            "brand_id": 2, "brand_name": "Brand B", "latest_price": 200.0, "avg_rating": 3.8,
            "review_count": 1, "is_demo": True, "attributes": [{"attr_key": "USB-C", "attr_value": "Yes", "is_feature": True}],
        },
    ]
    reviews = [
        {"product_id": 1, "rating": 4.0, "sentiment": "neutral", "requested_features": ["Solar Charge"], "reported_issues": []},
        {"product_id": 2, "rating": 3.5, "sentiment": "negative", "requested_features": ["Solar Charge"], "reported_issues": ["Slow charge"]},
    ]
    ctx = orchestrator.build_context(products, [], reviews)
    pipeline = orchestrator.run_full_pipeline(ctx, db=db_session)
    assert set(pipeline["agents"].keys()) == {
        "market_research",
        "competitor_analysis",
        "pricing_intelligence",
        "product_gap",
        "business_recommendation",
    }
    adv = orchestrator.answer_advisor_question("What features are customers requesting?", ctx)
    assert "Solar Charge" in adv["answer"]
    assert adv["execution_mode"] == "demo_mode"

    # Empty context returns honest insufficient-data message
    empty_ctx = orchestrator.build_context([], [], [])
    empty_adv = orchestrator.answer_advisor_question("What brand is best?", empty_ctx)
    assert "do not have any products" in empty_adv["answer"].lower()
