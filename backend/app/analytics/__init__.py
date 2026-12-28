"""Deterministic Pandas & NumPy analytics engine for MarketMind AI."""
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

__all__ = [
    "compute_pricing_summary",
    "compute_price_positioning",
    "compute_category_distribution",
    "compute_historical_price_analysis",
    "compute_feature_comparison_matrix",
    "compute_competitor_comparison",
    "compute_review_feedback_frequency",
    "detect_product_gaps",
]
