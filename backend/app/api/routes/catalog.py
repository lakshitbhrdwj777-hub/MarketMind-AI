"""Catalog CRUD routes: categories, brands, competitors, products, prices, reviews."""
from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from app.api.deps import get_current_user, require_roles, serialize_product_dict
from app.core.database import get_db
from app.models.entities import (
    Brand,
    Competitor,
    CustomerReview,
    PriceObservation,
    Product,
    ProductAttribute,
    ProductCategory,
    User,
)
from app.schemas import (
    BrandCreate,
    BrandOut,
    CategoryCreate,
    CategoryOut,
    CategoryUpdate,
    CompetitorCreate,
    CompetitorOut,
    CustomerReviewIn,
    CustomerReviewOut,
    PriceObservationIn,
    PriceObservationOut,
    ProductAttributeIn,
    ProductAttributeOut,
    ProductCreate,
    ProductDetailOut,
    ProductSummaryOut,
    ProductUpdate,
)
from app.services.audit import log_activity

router = APIRouter(tags=["Catalog"])


def _slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


# --- Categories ---

@router.get("/categories", response_model=List[CategoryOut])
def list_categories(db: Session = Depends(get_db), _user: User = Depends(get_current_user)):
    return db.query(ProductCategory).order_by(ProductCategory.name.asc()).all()


@router.post("/categories", response_model=CategoryOut, status_code=status.HTTP_201_CREATED)
def create_category(
    payload: CategoryCreate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_roles("admin")),
):
    slug = payload.slug or _slugify(payload.name)
    cat = ProductCategory(name=payload.name.strip(), slug=slug, description=payload.description)
    db.add(cat)
    try:
        db.flush()
        log_activity(db, "category_created", admin.id, "category", cat.id, {"name": cat.name})
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Category name or slug already exists.") from exc
    db.refresh(cat)
    return cat


@router.patch("/categories/{category_id}", response_model=CategoryOut)
def update_category(
    category_id: int,
    payload: CategoryUpdate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_roles("admin")),
):
    cat = db.query(ProductCategory).filter(ProductCategory.id == category_id).first()
    if not cat:
        raise HTTPException(status_code=404, detail="Category not found.")
    if payload.name is not None:
        cat.name = payload.name.strip()
        cat.slug = _slugify(payload.name)
    if payload.description is not None:
        cat.description = payload.description
    if payload.is_active is not None:
        cat.is_active = payload.is_active
    try:
        log_activity(db, "category_updated", admin.id, "category", cat.id)
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Duplicate category name.") from exc
    db.refresh(cat)
    return cat


@router.delete("/categories/{category_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_category(
    category_id: int,
    db: Session = Depends(get_db),
    admin: User = Depends(require_roles("admin")),
):
    cat = db.query(ProductCategory).filter(ProductCategory.id == category_id).first()
    if not cat:
        raise HTTPException(status_code=404, detail="Category not found.")
    if db.query(Product).filter(Product.category_id == category_id).count() > 0:
        raise HTTPException(
            status_code=409,
            detail="Cannot delete category with existing products. Reassign or remove products first.",
        )
    db.delete(cat)
    log_activity(db, "category_deleted", admin.id, "category", category_id)
    db.commit()


# --- Brands ---

@router.get("/brands", response_model=List[BrandOut])
def list_brands(db: Session = Depends(get_db), _user: User = Depends(get_current_user)):
    return db.query(Brand).order_by(Brand.name.asc()).all()


@router.post("/brands", response_model=BrandOut, status_code=status.HTTP_201_CREATED)
def create_brand(
    payload: BrandCreate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_roles("admin")),
):
    brand = Brand(
        name=payload.name.strip(),
        slug=payload.slug or _slugify(payload.name),
        website=payload.website,
        country=payload.country,
        description=payload.description,
    )
    db.add(brand)
    try:
        db.flush()
        log_activity(db, "brand_created", admin.id, "brand", brand.id, {"name": brand.name})
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Brand already exists.") from exc
    db.refresh(brand)
    return brand


# --- Competitors ---

@router.get("/competitors", response_model=List[CompetitorOut])
def list_competitors(db: Session = Depends(get_db), _user: User = Depends(get_current_user)):
    return db.query(Competitor).order_by(Competitor.name.asc()).all()


@router.post("/competitors", response_model=CompetitorOut, status_code=status.HTTP_201_CREATED)
def create_competitor(
    payload: CompetitorCreate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_roles("admin")),
):
    comp = Competitor(
        name=payload.name.strip(),
        brand_id=payload.brand_id,
        website=payload.website,
        market_tier=payload.market_tier,
        description=payload.description,
    )
    db.add(comp)
    try:
        db.flush()
        log_activity(db, "competitor_created", admin.id, "competitor", comp.id, {"name": comp.name})
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Competitor already exists.") from exc
    db.refresh(comp)
    return comp


# --- Products ---

@router.get("/products", response_model=List[ProductSummaryOut])
def list_products(
    search: Optional[str] = Query(None, max_length=120),
    category_id: Optional[int] = Query(None),
    brand_id: Optional[int] = Query(None),
    min_price: Optional[float] = Query(None, ge=0),
    max_price: Optional[float] = Query(None, ge=0),
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    query = db.query(Product).options(
        joinedload(Product.category),
        joinedload(Product.brand),
        joinedload(Product.competitor),
        joinedload(Product.data_source),
        joinedload(Product.attributes),
        joinedload(Product.price_observations),
        joinedload(Product.reviews),
    )
    if search:
        term = f"%{search.strip()}%"
        query = query.filter(Product.name.ilike(term))
    if category_id:
        query = query.filter(Product.category_id == category_id)
    if brand_id:
        query = query.filter(Product.brand_id == brand_id)

    items = [serialize_product_dict(p) for p in query.order_by(Product.id.asc()).all()]
    if min_price is not None:
        items = [i for i in items if i["latest_price"] is not None and i["latest_price"] >= min_price]
    if max_price is not None:
        items = [i for i in items if i["latest_price"] is not None and i["latest_price"] <= max_price]
    return items


@router.get("/products/{product_id}", response_model=ProductDetailOut)
def get_product(
    product_id: int,
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    product = (
        db.query(Product)
        .options(
            joinedload(Product.category),
            joinedload(Product.brand),
            joinedload(Product.competitor),
            joinedload(Product.data_source),
            joinedload(Product.attributes),
            joinedload(Product.price_observations),
            joinedload(Product.reviews),
        )
        .filter(Product.id == product_id)
        .first()
    )
    if not product:
        raise HTTPException(status_code=404, detail="Product not found.")
    data = serialize_product_dict(product)
    data["price_history"] = [
        PriceObservationOut.model_validate(o) for o in product.price_observations
    ]
    data["reviews"] = [CustomerReviewOut.model_validate(r) for r in product.reviews]
    return data


@router.post("/products", response_model=ProductDetailOut, status_code=status.HTTP_201_CREATED)
def create_product(
    payload: ProductCreate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_roles("admin")),
):
    if not db.query(ProductCategory).filter(ProductCategory.id == payload.category_id).first():
        raise HTTPException(status_code=404, detail="Category not found.")
    if not db.query(Brand).filter(Brand.id == payload.brand_id).first():
        raise HTTPException(status_code=404, detail="Brand not found.")

    product = Product(
        name=payload.name.strip(),
        sku=payload.sku.strip() if payload.sku else None,
        model_number=payload.model_number,
        category_id=payload.category_id,
        brand_id=payload.brand_id,
        competitor_id=payload.competitor_id,
        description=payload.description,
        currency=payload.currency.upper(),
        is_demo=payload.is_demo,
        validation_status="valid" if payload.initial_price else "incomplete",
    )
    db.add(product)
    try:
        db.flush()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Duplicate product (matching SKU or name+brand+category already exists).",
        ) from exc

    for attr in payload.attributes:
        db.add(
            ProductAttribute(
                product_id=product.id,
                attr_key=attr.attr_key.strip(),
                attr_value=attr.attr_value.strip(),
                value_type=attr.value_type,
                unit=attr.unit,
                is_feature=attr.is_feature,
            )
        )

    if payload.initial_price is not None:
        db.add(
            PriceObservation(
                product_id=product.id,
                price=payload.initial_price,
                currency=payload.currency.upper(),
                source_label="admin_manual_entry",
                observed_at=datetime.now(timezone.utc),
                is_demo=payload.is_demo,
            )
        )

    log_activity(db, "product_created", admin.id, "product", product.id, {"name": product.name})
    db.commit()
    return get_product(product.id, db=db, _user=admin)


@router.patch("/products/{product_id}", response_model=ProductDetailOut)
def update_product(
    product_id: int,
    payload: ProductUpdate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_roles("admin")),
):
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found.")
    for field, value in payload.model_dump(exclude_none=True).items():
        setattr(product, field, value)
    try:
        log_activity(db, "product_updated", admin.id, "product", product.id)
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Update violates uniqueness or foreign key constraint.") from exc
    return get_product(product.id, db=db, _user=admin)


@router.delete("/products/{product_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_product(
    product_id: int,
    db: Session = Depends(get_db),
    admin: User = Depends(require_roles("admin")),
):
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found.")
    db.delete(product)
    log_activity(db, "product_deleted", admin.id, "product", product_id)
    db.commit()


@router.post("/products/{product_id}/attributes", response_model=ProductAttributeOut, status_code=status.HTTP_201_CREATED)
def add_product_attribute(
    product_id: int,
    payload: ProductAttributeIn,
    db: Session = Depends(get_db),
    admin: User = Depends(require_roles("admin")),
):
    if not db.query(Product).filter(Product.id == product_id).first():
        raise HTTPException(status_code=404, detail="Product not found.")
    attr = ProductAttribute(
        product_id=product_id,
        attr_key=payload.attr_key.strip(),
        attr_value=payload.attr_value.strip(),
        value_type=payload.value_type,
        unit=payload.unit,
        is_feature=payload.is_feature,
    )
    db.add(attr)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Attribute key already exists for this product.") from exc
    db.refresh(attr)
    return attr


@router.post("/products/{product_id}/prices", response_model=PriceObservationOut, status_code=status.HTTP_201_CREATED)
def add_price_observation(
    product_id: int,
    payload: PriceObservationIn,
    db: Session = Depends(get_db),
    admin: User = Depends(require_roles("admin", "analyst")),
):
    """Append a historical price observation (never overwrites prior prices)."""
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found.")
    obs = PriceObservation(
        product_id=product_id,
        price=payload.price,
        currency=payload.currency.upper(),
        source_label=payload.source_label,
        observed_at=payload.observed_at or datetime.now(timezone.utc),
        is_demo=product.is_demo,
    )
    db.add(obs)
    if product.validation_status == "incomplete":
        product.validation_status = "valid"
    log_activity(db, "price_observed", admin.id, "product", product_id, {"price": str(payload.price)})
    db.commit()
    db.refresh(obs)
    return obs


@router.post("/products/{product_id}/reviews", response_model=CustomerReviewOut, status_code=status.HTTP_201_CREATED)
def add_customer_review(
    product_id: int,
    payload: CustomerReviewIn,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("admin", "analyst")),
):
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found.")
    rev = CustomerReview(
        product_id=product_id,
        reviewer_label=payload.reviewer_label,
        rating=payload.rating,
        title=payload.title,
        body=payload.body,
        sentiment=payload.sentiment,
        requested_features=payload.requested_features,
        reported_issues=payload.reported_issues,
        reviewed_at=datetime.now(timezone.utc),
        is_demo=product.is_demo,
    )
    db.add(rev)
    log_activity(db, "review_added", user.id, "product", product_id, {"rating": payload.rating})
    db.commit()
    db.refresh(rev)
    return rev
