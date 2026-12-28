"""Shared API dependencies: authentication, RBAC, and DB serialization helpers."""
from __future__ import annotations

from typing import Any, Dict, List, Optional

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session, joinedload

from app.core.database import get_db
from app.core.security import TokenError, decode_access_token
from app.models.entities import CustomerReview, PriceObservation, Product, User

bearer_scheme = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    if not credentials or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication credentials required.",
        )
    try:
        payload = decode_access_token(credentials.credentials)
    except TokenError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(exc),
        ) from exc

    user_id = payload.get("sub")
    user = db.query(User).filter(User.id == int(user_id)).first() if str(user_id).isdigit() else None
    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User account not found or deactivated.",
        )
    return user


def require_roles(*allowed_roles: str):
    def _checker(current_user: User = Depends(get_current_user)) -> User:
        if current_user.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Insufficient permissions. Required role: {', '.join(allowed_roles)}.",
            )
        return current_user

    return _checker


def serialize_product_dict(product: Product) -> Dict[str, Any]:
    """Convert an ORM Product (with eager-loaded relations) into an analytics/API dict."""
    prices = sorted(product.price_observations or [], key=lambda o: o.observed_at)
    latest_price = float(prices[-1].price) if prices else None
    reviews = product.reviews or []
    avg_rating = round(sum(r.rating for r in reviews) / len(reviews), 2) if reviews else None
    attrs = [
        {
            "id": a.id,
            "attr_key": a.attr_key,
            "attr_value": a.attr_value,
            "value_type": a.value_type,
            "unit": a.unit,
            "is_feature": a.is_feature,
        }
        for a in (product.attributes or [])
    ]
    return {
        "id": product.id,
        "name": product.name,
        "sku": product.sku,
        "model_number": product.model_number,
        "category_id": product.category_id,
        "category_name": product.category.name if product.category else "Uncategorized",
        "brand_id": product.brand_id,
        "brand_name": product.brand.name if product.brand else "Unknown",
        "competitor_id": product.competitor_id,
        "competitor_name": product.competitor.name if product.competitor else None,
        "description": product.description,
        "currency": product.currency,
        "latest_price": latest_price,
        "avg_rating": avg_rating,
        "review_count": len(reviews),
        "feature_count": sum(1 for a in attrs if a["is_feature"]),
        "is_demo": product.is_demo,
        "validation_status": product.validation_status,
        "source_name": product.data_source.name if product.data_source else None,
        "source_type": product.data_source.source_type if product.data_source else None,
        "updated_at": product.updated_at,
        "attributes": attrs,
    }


def load_analytics_dataset(
    db: Session,
    category_id: Optional[int] = None,
    brand_ids: Optional[List[int]] = None,
):
    """Fetch scoped products, price observations, and reviews for analytics/agents."""
    query = db.query(Product).options(
        joinedload(Product.category),
        joinedload(Product.brand),
        joinedload(Product.competitor),
        joinedload(Product.data_source),
        joinedload(Product.attributes),
        joinedload(Product.price_observations),
        joinedload(Product.reviews),
    )
    if category_id:
        query = query.filter(Product.category_id == category_id)
    if brand_ids:
        query = query.filter(Product.brand_id.in_(brand_ids))

    products_orm = query.all()
    products_dicts = [serialize_product_dict(p) for p in products_orm]
    product_ids = [p.id for p in products_orm]

    if not product_ids:
        return products_dicts, [], []

    obs_rows = (
        db.query(PriceObservation)
        .filter(PriceObservation.product_id.in_(product_ids))
        .order_by(PriceObservation.observed_at.asc())
        .all()
    )
    prod_lookup = {p.id: (p.name, p.brand.name if p.brand else "") for p in products_orm}
    obs_dicts = [
        {
            "product_id": o.product_id,
            "product_name": prod_lookup[o.product_id][0],
            "brand_name": prod_lookup[o.product_id][1],
            "price": float(o.price),
            "currency": o.currency,
            "source_label": o.source_label,
            "observed_at": o.observed_at.isoformat(),
            "is_demo": o.is_demo,
        }
        for o in obs_rows
    ]

    rev_rows = (
        db.query(CustomerReview)
        .filter(CustomerReview.product_id.in_(product_ids))
        .order_by(CustomerReview.reviewed_at.desc())
        .all()
    )
    rev_dicts = [
        {
            "id": r.id,
            "product_id": r.product_id,
            "rating": r.rating,
            "sentiment": r.sentiment,
            "body": r.body,
            "requested_features": r.requested_features or [],
            "reported_issues": r.reported_issues or [],
            "reviewed_at": r.reviewed_at.isoformat(),
            "is_demo": r.is_demo,
        }
        for r in rev_rows
    ]
    return products_dicts, obs_dicts, rev_dicts
