"""Database CRUD, constraint, duplicate detection, and transaction tests."""
from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal

import pytest
from sqlalchemy.exc import IntegrityError

from app.models.entities import (
    Brand,
    CustomerReview,
    PriceObservation,
    Product,
    ProductAttribute,
    ProductCategory,
)


@pytest.mark.database
def test_product_crud_and_price_history_immutability(db_session):
    cat = ProductCategory(name="Audio", slug="audio")
    brand = Brand(name="SonicDemo", slug="sonicdemo")
    db_session.add_all([cat, brand])
    db_session.flush()

    prod = Product(name="Sonic Ear 1", sku="SN-001", category_id=cat.id, brand_id=brand.id, is_demo=True)
    db_session.add(prod)
    db_session.commit()
    db_session.refresh(prod)

    # Flexible attributes
    db_session.add(ProductAttribute(product_id=prod.id, attr_key="ANC", attr_value="Yes", value_type="boolean"))
    # Append two historical price observations — never overwrite
    db_session.add(PriceObservation(product_id=prod.id, price=Decimal("199.99"), observed_at=datetime(2026, 1, 1, tzinfo=timezone.utc)))
    db_session.add(PriceObservation(product_id=prod.id, price=Decimal("179.99"), observed_at=datetime(2026, 2, 1, tzinfo=timezone.utc)))
    db_session.commit()

    fetched = db_session.query(Product).filter_by(id=prod.id).first()
    assert fetched is not None
    assert len(fetched.price_observations) == 2
    assert [float(p.price) for p in fetched.price_observations] == [199.99, 179.99]

    # Update product
    fetched.description = "Updated description"
    db_session.commit()
    assert db_session.query(Product).filter_by(id=prod.id).first().description == "Updated description"

    # Delete product cascades attributes and price observations
    db_session.delete(fetched)
    db_session.commit()
    assert db_session.query(Product).filter_by(id=prod.id).first() is None
    assert db_session.query(PriceObservation).filter_by(product_id=prod.id).count() == 0


@pytest.mark.database
def test_duplicate_product_constraint_raises_integrity_error(db_session):
    cat = ProductCategory(name="Watches", slug="watches")
    brand = Brand(name="TimeDemo", slug="timedemo")
    db_session.add_all([cat, brand])
    db_session.flush()

    p1 = Product(name="Pulse Watch", category_id=cat.id, brand_id=brand.id)
    p2 = Product(name="Pulse Watch", category_id=cat.id, brand_id=brand.id)
    db_session.add(p1)
    db_session.commit()

    db_session.add(p2)
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()


@pytest.mark.database
def test_negative_price_and_invalid_rating_rejected(db_session):
    cat = ProductCategory(name="Gear", slug="gear")
    brand = Brand(name="GearCo", slug="gearco")
    db_session.add_all([cat, brand])
    db_session.flush()
    prod = Product(name="Gear Item", category_id=cat.id, brand_id=brand.id)
    db_session.add(prod)
    db_session.commit()

    db_session.add(PriceObservation(product_id=prod.id, price=Decimal("-10.00")))
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()

    db_session.add(CustomerReview(product_id=prod.id, rating=6.0, body="Out of range rating"))
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()
