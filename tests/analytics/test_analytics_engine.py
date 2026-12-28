"""Unit tests for deterministic Pandas & NumPy analytics engine."""
from __future__ import annotations

import pytest

from app.analytics.engine import (
    compute_category_distribution,
    compute_competitor_comparison,
    compute_feature_comparison_matrix,
    compute_historical_price_analysis,
    compute_price_positioning,
    compute_pricing_summary,
    compute_review_feedback_frequency,
    detect_product_gaps,
)


SAMPLE_PRODUCTS = [
    {
        "id": 1,
        "name": "Alpha Phone",
        "category_id": 10,
        "category_name": "Smartphones",
        "brand_id": 100,
        "brand_name": "AlphaBrand",
        "latest_price": 200.0,
        "avg_rating": 4.5,
        "review_count": 2,
        "is_demo": True,
        "attributes": [
            {"attr_key": "5G", "attr_value": "Yes", "is_feature": True},
            {"attr_key": "Removable Battery", "attr_value": "No", "is_feature": True},
        ],
    },
    {
        "id": 2,
        "name": "Beta Phone",
        "category_id": 10,
        "category_name": "Smartphones",
        "brand_id": 200,
        "brand_name": "BetaBrand",
        "latest_price": 400.0,
        "avg_rating": 3.5,
        "review_count": 2,
        "is_demo": True,
        "attributes": [
            {"attr_key": "5G", "attr_value": "Yes", "is_feature": True},
            {"attr_key": "Wireless Charging", "attr_value": "Yes", "is_feature": True},
            {"attr_key": "Removable Battery", "attr_value": "No", "is_feature": True},
        ],
    },
    {
        "id": 3,
        "name": "Gamma Phone",
        "category_id": 10,
        "category_name": "Smartphones",
        "brand_id": 300,
        "brand_name": "GammaBrand",
        "latest_price": None,
        "avg_rating": None,
        "review_count": 0,
        "is_demo": True,
        "attributes": [
            {"attr_key": "5G", "attr_value": "Yes", "is_feature": True},
        ],
    },
]

SAMPLE_REVIEWS = [
    {
        "product_id": 1,
        "rating": 3.0,
        "sentiment": "negative",
        "requested_features": ["Removable Battery", "Satellite SOS"],
        "reported_issues": ["Battery drain"],
    },
    {
        "product_id": 2,
        "rating": 3.5,
        "sentiment": "neutral",
        "requested_features": ["Removable Battery", "5G"],
        "reported_issues": ["Battery drain"],
    },
    {
        "product_id": 2,
        "rating": 4.0,
        "sentiment": "positive",
        "requested_features": ["Removable Battery"],
        "reported_issues": [],
    },
]


@pytest.mark.analytics
def test_pricing_summary_exact_values():
    res = compute_pricing_summary(SAMPLE_PRODUCTS)
    assert res["total_products"] == 3
    assert res["priced_products"] == 2
    assert res["missing_price_count"] == 1
    assert res["average_price"] == 300.0
    assert res["median_price"] == 300.0
    assert res["min_price"] == 200.0
    assert res["max_price"] == 400.0
    assert res["price_range"] == 200.0
    assert res["std_dev"] == 100.0
    assert res["lowest_product"]["name"] == "Alpha Phone"
    assert res["highest_product"]["name"] == "Beta Phone"


@pytest.mark.analytics
def test_pricing_summary_empty_dataset():
    res = compute_pricing_summary([])
    assert res["total_products"] == 0
    assert res["average_price"] is None


@pytest.mark.analytics
def test_price_positioning_deltas():
    pos = {p["name"]: p for p in compute_price_positioning(SAMPLE_PRODUCTS)}
    assert pos["Alpha Phone"]["position"] == "below_market"
    assert pos["Alpha Phone"]["delta_from_avg"] == -100.0
    assert pos["Alpha Phone"]["pct_from_avg"] == pytest.approx(-33.33, abs=0.05)
    assert pos["Beta Phone"]["position"] == "above_market"
    assert pos["Gamma Phone"]["position"] == "missing_price"


@pytest.mark.analytics
def test_category_distribution():
    dist = compute_category_distribution(SAMPLE_PRODUCTS)
    assert len(dist) == 1
    assert dist[0]["category_name"] == "Smartphones"
    assert dist[0]["product_count"] == 3
    assert dist[0]["brand_count"] == 3
    assert dist[0]["average_price"] == 300.0


@pytest.mark.analytics
def test_historical_price_analysis():
    obs = [
        {"product_id": 1, "product_name": "Alpha", "brand_name": "A", "price": 500, "observed_at": "2026-01-01T00:00:00Z"},
        {"product_id": 1, "product_name": "Alpha", "brand_name": "A", "price": 450, "observed_at": "2026-02-01T00:00:00Z"},
        {"product_id": 2, "product_name": "Beta", "brand_name": "B", "price": 300, "observed_at": "2026-02-01T00:00:00Z"},
    ]
    res = compute_historical_price_analysis(obs)
    assert res["total_observations"] == 3
    prod_map = {p["product_id"]: p for p in res["products"]}
    assert prod_map[1]["change_abs"] == -50.0
    assert prod_map[1]["change_pct"] == -10.0
    assert prod_map[1]["trend"] == "falling"
    assert prod_map[2]["trend"] == "insufficient_data"


@pytest.mark.analytics
def test_feature_matrix_and_competitor_comparison():
    matrix = compute_feature_comparison_matrix(SAMPLE_PRODUCTS)
    cov_map = {c["feature_key"]: c["coverage_pct"] for c in matrix["coverage"]}
    assert cov_map["5g"] == 100.0
    assert cov_map["removable battery"] == 0.0

    comps = compute_competitor_comparison(SAMPLE_PRODUCTS)
    assert len(comps) == 3
    assert comps[0]["brand_name"] == "AlphaBrand"  # lower price + higher rating


@pytest.mark.analytics
def test_review_feedback_and_evidence_based_gap_detection():
    fb = compute_review_feedback_frequency(SAMPLE_REVIEWS)
    assert fb["total_reviews"] == 3
    assert fb["sentiment_counts"] == {"positive": 1, "neutral": 1, "negative": 1}
    assert fb["requested_features"][0]["feature"] == "Removable Battery"
    assert fb["requested_features"][0]["count"] == 3

    gaps = {g["feature_key"]: g for g in detect_product_gaps(SAMPLE_PRODUCTS, SAMPLE_REVIEWS, min_request_count=2)}
    assert gaps["removable battery"]["classification"] == "high_opportunity"
    assert gaps["removable battery"]["competitor_coverage_pct"] == 0.0
    # Single complaint should NOT be labeled a validated opportunity
    assert gaps["satellite sos"]["classification"] == "insufficient_evidence"
    # Feature already offered by 100% of products should be monitor_only
    assert gaps["5g"]["classification"] == "monitor_only"
