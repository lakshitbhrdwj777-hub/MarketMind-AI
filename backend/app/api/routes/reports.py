"""Report generation, listing, and PDF/CSV export routes."""
from __future__ import annotations

from typing import List

from fastapi import APIRouter, Depends, HTTPException, Response, status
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
from app.models.entities import Report, User
from app.schemas import ReportGenerateRequest, ReportOut
from app.services.audit import log_activity
from app.services.report_generator import generate_report_csv, generate_report_pdf

router = APIRouter(prefix="/reports", tags=["Reports"])


@router.get("", response_model=List[ReportOut])
def list_reports(db: Session = Depends(get_db), _user: User = Depends(get_current_user)):
    return db.query(Report).order_by(Report.created_at.desc()).all()


@router.post("/generate", response_model=ReportOut, status_code=status.HTTP_201_CREATED)
def generate_report(
    payload: ReportGenerateRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    products, observations, reviews = load_analytics_dataset(
        db, category_id=payload.category_id, brand_ids=payload.brand_ids
    )
    if payload.report_type == "market_analysis":
        pricing = compute_pricing_summary(products)
        cats = compute_category_distribution(products)
        content = {"pricing_summary": pricing, "category_distribution": cats}
        summary = (
            f"Market analysis covering {len(products)} product(s) across {len(cats)} category(ies). "
            f"Average price: {pricing['average_price']}."
        )
        default_title = "Market Analysis Report"
    elif payload.report_type == "competitor_comparison":
        comp = compute_competitor_comparison(products, brand_ids=payload.brand_ids)
        matrix = compute_feature_comparison_matrix(products)
        content = {"competitor_comparison": comp, "feature_coverage": matrix["coverage"]}
        summary = f"Competitor comparison spanning {len(comp)} brand(s) and {len(matrix['features'])} feature(s)."
        default_title = "Competitor Comparison Report"
    elif payload.report_type == "pricing":
        pricing = compute_pricing_summary(products)
        pos = compute_price_positioning(products)
        hist = compute_historical_price_analysis(observations)
        content = {"pricing_summary": pricing, "positioning": pos, "historical_trends": hist["products"]}
        summary = (
            f"Pricing report for {pricing['priced_products']} priced product(s); "
            f"range {pricing['min_price']} – {pricing['max_price']}."
        )
        default_title = "Pricing Intelligence Report"
    else:
        gaps = detect_product_gaps(products, reviews)
        fb = compute_review_feedback_frequency(reviews)
        content = {"product_gaps": gaps, "feedback_summary": fb}
        opps = sum(1 for g in gaps if g["classification"] in ("high_opportunity", "moderate_opportunity"))
        summary = f"Product gap report surfacing {opps} evidence-backed opportunity(ies) from {len(reviews)} review(s)."
        default_title = "Product Gap Intelligence Report"

    report = Report(
        report_type=payload.report_type,
        title=payload.title or default_title,
        category_id=payload.category_id,
        filters_json={"category_id": payload.category_id, "brand_ids": payload.brand_ids},
        content_json=content,
        summary=summary,
        created_by_id=user.id,
    )
    db.add(report)
    db.flush()
    log_activity(db, "report_generated", user.id, "report", report.id, {"type": payload.report_type})
    db.commit()
    db.refresh(report)
    return report


@router.get("/{report_id}", response_model=ReportOut)
def get_report(report_id: int, db: Session = Depends(get_db), _user: User = Depends(get_current_user)):
    report = db.query(Report).filter(Report.id == report_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Report not found.")
    return report


@router.get("/{report_id}/export/{fmt}")
def export_report(
    report_id: int,
    fmt: str,
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    report = db.query(Report).filter(Report.id == report_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Report not found.")
    fmt_lower = fmt.lower()
    if fmt_lower == "pdf":
        data = generate_report_pdf(report.title, report.report_type, report.summary, report.content_json)
        return Response(
            content=data,
            media_type="application/pdf",
            headers={"Content-Disposition": f'attachment; filename="marketmind_report_{report.id}.pdf"'},
        )
    if fmt_lower == "csv":
        data = generate_report_csv(report.title, report.report_type, report.content_json)
        return Response(
            content=data,
            media_type="text/csv",
            headers={"Content-Disposition": f'attachment; filename="marketmind_report_{report.id}.csv"'},
        )
    raise HTTPException(status_code=400, detail="Unsupported export format. Use 'pdf' or 'csv'.")
