"""Deterministic analytics REST endpoints."""
from __future__ import annotations

from typing import List, Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, load_analytics_dataset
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
from app.core.database import get_db
from app.models.entities import User

router = APIRouter(prefix="/analytics", tags=["Analytics"])


def _parse_brand_ids(raw: Optional[str]) -> Optional[List[int]]:
    if not raw:
        return None
    ids = []
    for part in raw.split(","):
        p = part.strip()
        if p.isdigit():
            ids.append(int(p))
    return ids or None


@router.get("/pricing")
def get_pricing_intelligence(
    category_id: Optional[int] = Query(None),
    brand_ids: Optional[str] = Query(None, description="Comma-separated brand IDs"),
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    products, observations, _ = load_analytics_dataset(
        db, category_id=category_id, brand_ids=_parse_brand_ids(brand_ids)
    )
    return {
        "summary": compute_pricing_summary(products),
        "positioning": compute_price_positioning(products),
        "history": compute_historical_price_analysis(observations),
        "categories": compute_category_distribution(products),
    }


@router.get("/competitors")
def get_competitor_intelligence(
    category_id: Optional[int] = Query(None),
    brand_ids: Optional[str] = Query(None, description="Comma-separated brand IDs"),
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    parsed_brands = _parse_brand_ids(brand_ids)
    products, _, _ = load_analytics_dataset(db, category_id=category_id, brand_ids=parsed_brands)
    return {
        "comparison": compute_competitor_comparison(products, brand_ids=parsed_brands),
        "feature_matrix": compute_feature_comparison_matrix(products),
    }


@router.get("/product-gaps")
def get_product_gap_intelligence(
    category_id: Optional[int] = Query(None),
    min_request_count: int = Query(2, ge=1, le=20),
    max_coverage_pct: float = Query(50.0, ge=1.0, le=100.0),
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    products, _, reviews = load_analytics_dataset(db, category_id=category_id)
    gaps = detect_product_gaps(
        products,
        reviews,
        min_request_count=min_request_count,
        max_coverage_pct=max_coverage_pct,
    )
    feedback = compute_review_feedback_frequency(reviews)
    feature_matrix = compute_feature_comparison_matrix(products)
    return {
        "gaps": gaps,
        "feedback_summary": feedback,
        "feature_coverage": feature_matrix["coverage"],
        "methodology_note": (
            "Signals are ranked by evidence score combining request frequency, competitor coverage gap, "
            "and breadth of affected products. Single isolated complaints are labeled 'insufficient_evidence'."
        ),
    }
