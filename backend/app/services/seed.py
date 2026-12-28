"""Idempotent demonstration dataset seeder.

All seeded brands, products, prices, and reviews are clearly fictional and
explicitly marked with `is_demo=True` and source_type='demo_sample'.
No real-world brand prices or reviews are fabricated.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from decimal import Decimal
import re

from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import hash_password
from app.models.entities import (
    Brand,
    Competitor,
    CustomerReview,
    DataSource,
    PriceObservation,
    Product,
    ProductAttribute,
    ProductCategory,
    User,
)


def _slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def seed_demo_data(db: Session) -> dict:
    """Seed clearly labeled demonstration users and sample catalog data if empty."""
    created_summary = {"users": 0, "categories": 0, "products": 0}

    # Seed users (idempotent)
    if not db.query(User).filter(User.email == settings.demo_admin_email.lower()).first():
        db.add(
            User(
                email=settings.demo_admin_email.lower(),
                full_name="Demo Administrator",
                hashed_password=hash_password(settings.demo_admin_password),
                role="admin",
                is_active=True,
            )
        )
        created_summary["users"] += 1

    if not db.query(User).filter(User.email == settings.demo_analyst_email.lower()).first():
        db.add(
            User(
                email=settings.demo_analyst_email.lower(),
                full_name="Demo Market Analyst",
                hashed_password=hash_password(settings.demo_analyst_password),
                role="analyst",
                is_active=True,
            )
        )
        created_summary["users"] += 1

    db.flush()

    # If products already exist, avoid reseeding demo catalog
    if db.query(Product).count() > 0:
        db.commit()
        return created_summary

    demo_source = db.query(DataSource).filter(DataSource.name == "Demonstration Dataset").first()
    if not demo_source:
        demo_source = DataSource(
            name="Demonstration Dataset",
            source_type="demo_sample",
            description="Fictional demonstration records used strictly for UI preview and testing. Replace with manual uploads or verified external APIs.",
            is_verified=False,
            last_synced_at=datetime.now(timezone.utc),
        )
        db.add(demo_source)
        db.flush()

    categories_spec = [
        ("Smartphones", "Mobile phones and flagship handsets"),
        ("Electronics", "Audio, wearables, and consumer electronics"),
        ("Home Appliances", "Smart kitchen and home care appliances"),
        ("Fitness Products", "Connected fitness gear and recovery devices"),
        ("Fashion", "Apparel, footwear, and everyday carry"),
    ]
    categories = {}
    for name, desc in categories_spec:
        cat = db.query(ProductCategory).filter(ProductCategory.name == name).first()
        if not cat:
            cat = ProductCategory(name=name, slug=_slugify(name), description=desc)
            db.add(cat)
            db.flush()
            created_summary["categories"] += 1
        categories[name] = cat

    brands_spec = [
        ("NovaTech (Demo)", "USA", "mid-range"),
        ("AetherLabs (Demo)", "Germany", "premium"),
        ("CorePulse (Demo)", "Japan", "mid-range"),
        ("PeakValue (Demo)", "South Korea", "budget"),
        ("LumenHome (Demo)", "Netherlands", "premium"),
        ("StrideGear (Demo)", "Canada", "mid-range"),
    ]
    brands = {}
    competitors = {}
    for b_name, country, tier in brands_spec:
        brand = db.query(Brand).filter(Brand.name == b_name).first()
        if not brand:
            brand = Brand(
                name=b_name,
                slug=_slugify(b_name),
                country=country,
                description=f"Fictional {tier} demonstration brand.",
            )
            db.add(brand)
            db.flush()
        brands[b_name] = brand

        comp = db.query(Competitor).filter(Competitor.name == b_name).first()
        if not comp:
            comp = Competitor(
                name=b_name,
                brand_id=brand.id,
                market_tier=tier,
                description=f"Demo competitor profile for {b_name}.",
            )
            db.add(comp)
            db.flush()
        competitors[b_name] = comp

    now = datetime.now(timezone.utc)

    demo_products = [
        {
            "name": "NovaPhone X1 (Demo)",
            "sku": "DEMO-PH-001",
            "category": "Smartphones",
            "brand": "NovaTech (Demo)",
            "description": "Mid-range demonstration smartphone with OLED display and 5G connectivity.",
            "prices": [549.00, 529.00, 499.00],
            "attrs": [
                ("5G Connectivity", "Yes", "boolean", None),
                ("OLED Display", "Yes", "boolean", None),
                ("Battery Capacity", "5000", "number", "mAh"),
                ("Fast Charging", "65", "number", "W"),
                ("Satellite SOS", "No", "boolean", None),
                ("Removable Battery", "No", "boolean", None),
            ],
            "reviews": [
                (4.0, "neutral", "Good display, wish battery were replaceable", "Solid mid-range option, but I wish it offered Removable Battery and Satellite SOS.", ["Removable Battery", "Satellite SOS"], ["Warm under heavy gaming"]),
                (5.0, "positive", "Strong value", "Smooth screen and fast top-up for daily use.", ["Wireless Charging"], []),
            ],
        },
        {
            "name": "Aether Pro 15 (Demo)",
            "sku": "DEMO-PH-002",
            "category": "Smartphones",
            "brand": "AetherLabs (Demo)",
            "description": "Premium demonstration handset targeting power users.",
            "prices": [999.00, 999.00, 949.00],
            "attrs": [
                ("5G Connectivity", "Yes", "boolean", None),
                ("OLED Display", "Yes", "boolean", None),
                ("Battery Capacity", "4800", "number", "mAh"),
                ("Fast Charging", "45", "number", "W"),
                ("Wireless Charging", "Yes", "boolean", None),
                ("Satellite SOS", "Yes", "boolean", None),
                ("Removable Battery", "No", "boolean", None),
            ],
            "reviews": [
                (3.5, "neutral", "Pricey but capable", "Camera is great, though price feels steep without Removable Battery or faster charging.", ["Removable Battery"], ["High retail price"]),
                (4.5, "positive", "Reliable flagship", "Build quality stands out and satellite safety feature adds confidence.", [], []),
            ],
        },
        {
            "name": "Peak Lite 5G (Demo)",
            "sku": "DEMO-PH-003",
            "category": "Smartphones",
            "brand": "PeakValue (Demo)",
            "description": "Budget demonstration 5G smartphone.",
            "prices": [299.00, 289.00, 279.00],
            "attrs": [
                ("5G Connectivity", "Yes", "boolean", None),
                ("OLED Display", "No", "boolean", None),
                ("Battery Capacity", "5200", "number", "mAh"),
                ("Fast Charging", "33", "number", "W"),
                ("Wireless Charging", "No", "boolean", None),
                ("Removable Battery", "No", "boolean", None),
            ],
            "reviews": [
                (3.0, "negative", "Missing essentials", "Great price, but lacks Wireless Charging and Satellite SOS for travel.", ["Wireless Charging", "Satellite SOS", "Removable Battery"], ["Average low-light camera"]),
                (4.0, "positive", "Unbeatable entry price", "Lasts two days easily on one charge.", ["OLED Display"], []),
            ],
        },
        {
            "name": "CoreSound ANC 3 (Demo)",
            "sku": "DEMO-EL-001",
            "category": "Electronics",
            "brand": "CorePulse (Demo)",
            "description": "Wireless noise-cancelling demonstration headphones.",
            "prices": [249.00, 239.00, 229.00],
            "attrs": [
                ("Active Noise Cancellation", "Yes", "boolean", None),
                ("Multipoint Bluetooth", "Yes", "boolean", None),
                ("Battery Life", "32", "number", "hrs"),
                ("Replaceable Ear Pads", "No", "boolean", None),
                ("USB-C Lossless Audio", "No", "boolean", None),
            ],
            "reviews": [
                (4.0, "neutral", "Great sound, limited longevity", "Comfortable ANC but really needs Replaceable Ear Pads and USB-C Lossless Audio.", ["Replaceable Ear Pads", "USB-C Lossless Audio"], ["Non-replaceable ear cushions"]),
            ],
        },
        {
            "name": "Aether Audio Studio (Demo)",
            "sku": "DEMO-EL-002",
            "category": "Electronics",
            "brand": "AetherLabs (Demo)",
            "description": "Premium studio-grade demonstration over-ear headphones.",
            "prices": [399.00, 389.00, 379.00],
            "attrs": [
                ("Active Noise Cancellation", "Yes", "boolean", None),
                ("Multipoint Bluetooth", "No", "boolean", None),
                ("Battery Life", "28", "number", "hrs"),
                ("Replaceable Ear Pads", "Yes", "boolean", None),
                ("USB-C Lossless Audio", "Yes", "boolean", None),
            ],
            "reviews": [
                (4.5, "positive", "Crisp audio", "Lossless USB-C is terrific; wish Multipoint Bluetooth were included.", ["Multipoint Bluetooth"], ["Heavy clamping force"]),
            ],
        },
        {
            "name": "LumenAir Purifier S2 (Demo)",
            "sku": "DEMO-HA-001",
            "category": "Home Appliances",
            "brand": "LumenHome (Demo)",
            "description": "Smart room air purifier demonstration unit.",
            "prices": [279.00, 269.00, 259.00],
            "attrs": [
                ("HEPA H13 Filter", "Yes", "boolean", None),
                ("App Control", "Yes", "boolean", None),
                ("Noise Level", "24", "number", "dB"),
                ("Washable Pre-Filter", "No", "boolean", None),
            ],
            "reviews": [
                (3.5, "neutral", "Filters get expensive", "Quiet operation, but a Washable Pre-Filter would cut replacement costs.", ["Washable Pre-Filter"], ["Filter replacement cost"]),
                (4.0, "positive", "Quiet bedroom unit", "Easy mobile scheduling and quick dust drop.", ["Washable Pre-Filter"], []),
            ],
        },
        {
            "name": "StrideBand Pro (Demo)",
            "sku": "DEMO-FP-001",
            "category": "Fitness Products",
            "brand": "StrideGear (Demo)",
            "description": "Connected fitness tracker demonstration device.",
            "prices": [169.00, 159.00, 149.00],
            "attrs": [
                ("Heart Rate Sensor", "Yes", "boolean", None),
                ("GPS Built-in", "Yes", "boolean", None),
                ("Water Resistance", "50", "number", "m"),
                ("Offline Music Storage", "No", "boolean", None),
                ("Solar Charging", "No", "boolean", None),
            ],
            "reviews": [
                (4.0, "neutral", "Solid tracker for runners", "Accurate GPS, missing Offline Music Storage so I still carry my phone.", ["Offline Music Storage", "Solar Charging"], ["Strap irritation after long runs"]),
                (4.5, "positive", "Lightweight and accurate", "Would be 5 stars with Offline Music Storage.", ["Offline Music Storage"], []),
            ],
        },
        {
            "name": "NovaFlex Running Tee (Demo)",
            "sku": "DEMO-FA-001",
            "category": "Fashion",
            "brand": "NovaTech (Demo)",
            "description": "Breathable athletic apparel demonstration item.",
            "prices": [45.00, 42.00, 39.00],
            "attrs": [
                ("Moisture Wicking", "Yes", "boolean", None),
                ("UPF Protection", "50", "number", "UPF"),
                ("Zippered Pocket", "No", "boolean", None),
            ],
            "reviews": [
                (4.0, "positive", "Comfortable fit", "Dries fast; a small Zippered Pocket for keys would make it ideal.", ["Zippered Pocket"], []),
            ],
        },
    ]

    for spec in demo_products:
        product = Product(
            name=spec["name"],
            sku=spec["sku"],
            category_id=categories[spec["category"]].id,
            brand_id=brands[spec["brand"]].id,
            competitor_id=competitors[spec["brand"]].id,
            data_source_id=demo_source.id,
            description=spec["description"],
            currency="USD",
            is_demo=True,
            validation_status="valid",
        )
        db.add(product)
        db.flush()
        created_summary["products"] += 1

        for key, val, vtype, unit in spec["attrs"]:
            db.add(
                ProductAttribute(
                    product_id=product.id,
                    attr_key=key,
                    attr_value=val,
                    value_type=vtype,
                    unit=unit,
                    is_feature=True,
                )
            )

        for idx, price_val in enumerate(spec["prices"]):
            obs_time = now - timedelta(days=(len(spec["prices"]) - idx) * 14)
            db.add(
                PriceObservation(
                    product_id=product.id,
                    data_source_id=demo_source.id,
                    price=Decimal(str(price_val)),
                    currency="USD",
                    source_label="demo_sample",
                    observed_at=obs_time,
                    is_demo=True,
                )
            )

        for r_idx, (rating, sent, title, body, req_f, issues) in enumerate(spec["reviews"]):
            db.add(
                CustomerReview(
                    product_id=product.id,
                    data_source_id=demo_source.id,
                    reviewer_label=f"Demo Reviewer #{r_idx + 1}",
                    rating=rating,
                    title=title,
                    body=body,
                    sentiment=sent,
                    requested_features=req_f,
                    reported_issues=issues,
                    reviewed_at=now - timedelta(days=5 + r_idx * 7),
                    is_demo=True,
                )
            )

    db.commit()
    return created_summary
