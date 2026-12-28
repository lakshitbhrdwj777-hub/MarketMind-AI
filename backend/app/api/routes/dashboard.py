"""Dashboard summary KPIs and chart datasets."""
from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, load_analytics_dataset
from app.analytics.engine import (
    compute_category_distribution,
    compute_competitor_comparison,
    compute_historical_price_analysis,
    compute_pricing_summary,
    detect_product_gaps,
)
from app.core.config import settings
from app.core.database import get_db
from app.models.entities import AIAgentOutput, AnalysisResult, Brand, Competitor, Report, User

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("/overview")
def get_dashboard_overview(
    category_id: Optional[int] = Query(None),
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    products, observations, reviews = load_analytics_dataset(db, category_id=category_id)
    pricing = compute_pricing_summary(products)
    cat_dist = compute_category_distribution(products)
    comp_cmp = compute_competitor_comparison(products)
    hist = compute_historical_price_analysis(observations)
    gaps = detect_product_gaps(products, reviews)

    opportunities = [
        g for g in gaps if g["classification"] in ("high_opportunity", "moderate_opportunity")
    ]
    demo_count = sum(1 for p in products if p.get("is_demo"))

    recent_analyses = [
        {
            "id": a.id,
            "title": a.title,
            "analysis_type": a.analysis_type,
            "summary": a.summary,
            "created_at": a.created_at.isoformat(),
        }
        for a in db.query(AnalysisResult).order_by(AnalysisResult.created_at.desc()).limit(5).all()
    ]
    recent_reports = [
        {
            "id": r.id,
            "title": r.title,
            "report_type": r.report_type,
            "created_at": r.created_at.isoformat(),
        }
        for r in db.query(Report).order_by(Report.created_at.desc()).limit(5).all()
    ]
    recent_agent_runs = db.query(AIAgentOutput).count()

    insights = []
    if opportunities:
        lead = opportunities[0]
        insights.append(
            f"Top Product Gap: '{lead['feature_name']}' requested {lead['customer_request_count']}x with only {lead['competitor_coverage_pct']}% competitor coverage."
        )
    if comp_cmp:
        insights.append(
            f"Highest Value Brand: '{comp_cmp[0]['brand_name']}' (score {comp_cmp[0].get('value_score')}/100)."
        )
    if pricing["average_price"] is not None:
        insights.append(
            f"Market Price Band: ${pricing['min_price']:.2f} – ${pricing['max_price']:.2f} (avg ${pricing['average_price']:.2f})."
        )
    if demo_count > 0:
        insights.append(
            f"Demonstration Notice: {demo_count} of {len(products)} products are fictional demo records (is_demo=True)."
        )

    return {
        "kpis": {
            "total_products": len(products),
            "total_brands": db.query(Brand).count(),
            "total_competitors": db.query(Competitor).count(),
            "average_price": pricing["average_price"],
            "min_price": pricing["min_price"],
            "max_price": pricing["max_price"],
            "identified_gaps": len(opportunities),
            "total_gap_signals": len(gaps),
            "total_reviews": len(reviews),
            "total_reports": db.query(Report).count(),
            "total_agent_runs": recent_agent_runs,
            "demo_products": demo_count,
            "is_gemini_configured": settings.is_gemini_configured,
        },
        "pricing_summary": pricing,
        "category_distribution": cat_dist,
        "brand_price_comparison": [
            {
                "brand_name": c["brand_name"],
                "average_price": c["average_price"],
                "average_rating": c["average_rating"],
                "value_score": c["value_score"],
                "product_count": c["product_count"],
            }
            for c in comp_cmp
        ],
        "price_timeline": hist["timeline"],
        "top_opportunities": opportunities[:5],
        "recent_analyses": recent_analyses,
        "recent_reports": recent_reports,
        "insights": insights,
    }
