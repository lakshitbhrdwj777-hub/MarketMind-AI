"""Manual CSV / Excel validation, cleaning, duplicate detection, and ingestion."""
from __future__ import annotations

import io
import re
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import pandas as pd
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.entities import (
    Brand,
    Competitor,
    CustomerReview,
    DataSource,
    PriceObservation,
    Product,
    ProductAttribute,
    ProductCategory,
    UploadBatch,
)

REQUIRED_COLUMNS = {"name", "category", "brand"}
KNOWN_COLUMNS = {
    "name",
    "sku",
    "category",
    "brand",
    "competitor",
    "price",
    "currency",
    "description",
    "features",
    "review_text",
    "review_rating",
    "requested_features",
    "reported_issues",
    "sentiment",
    "source_label",
}


class IngestionValidationError(Exception):
    """Raised when an uploaded file cannot be accepted safely."""


def _slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def _parse_kv_features(raw: str) -> List[Tuple[str, str]]:
    """Parse 'Feature A: Yes; Battery: 5000mAh' into (key, value) pairs."""
    pairs: List[Tuple[str, str]] = []
    if not raw or str(raw).lower() in ("nan", "none"):
        return pairs
    for item in re.split(r"[;|]", str(raw)):
        item = item.strip()
        if not item:
            continue
        if ":" in item:
            k, v = item.split(":", 1)
            pairs.append((k.strip(), v.strip()))
        else:
            pairs.append((item, "Yes"))
    return pairs


def _parse_list_cell(raw: Any) -> List[str]:
    if raw is None or (isinstance(raw, float) and pd.isna(raw)):
        return []
    text = str(raw).strip()
    if not text or text.lower() in ("nan", "none"):
        return []
    return [t.strip() for t in re.split(r"[;|,]", text) if t.strip()]


def load_dataframe_from_bytes(filename: str, content: bytes) -> Tuple[pd.DataFrame, str]:
    """Safely validate extension/size and load CSV or Excel bytes into a DataFrame."""
    if not filename:
        raise IngestionValidationError("Filename is required.")
    ext = Path(filename).suffix.lower()
    if ext not in settings.allowed_upload_extensions:
        raise IngestionValidationError(
            f"Unsupported file type '{ext}'. Allowed: {', '.join(settings.allowed_upload_extensions)}"
        )
    if len(content) == 0:
        raise IngestionValidationError("Uploaded file is empty.")
    if len(content) > settings.max_upload_size_bytes:
        raise IngestionValidationError(
            f"File exceeds maximum allowed size of {settings.max_upload_size_mb} MB."
        )

    try:
        if ext == ".csv":
            df = pd.read_csv(io.BytesIO(content))
        else:
            df = pd.read_excel(io.BytesIO(content))
    except Exception as exc:
        raise IngestionValidationError(f"Failed to parse {ext} file: {exc}") from exc

    df.columns = [str(c).strip().lower().replace(" ", "_") for c in df.columns]
    missing = REQUIRED_COLUMNS - set(df.columns)
    if missing:
        raise IngestionValidationError(
            f"Missing required column(s): {', '.join(sorted(missing))}. "
            f"Required: {', '.join(sorted(REQUIRED_COLUMNS))}."
        )
    return df, ext.lstrip(".")


def validate_and_ingest_dataframe(
    db: Session,
    df: pd.DataFrame,
    filename: str,
    file_type: str,
    uploaded_by_id: Optional[int] = None,
    commit_to_db: bool = True,
    source_name: Optional[str] = None,
) -> Dict[str, Any]:
    """Validate rows, detect missing/duplicate values, and optionally persist to DB."""
    total_rows = int(len(df))
    errors: List[Dict[str, Any]] = []
    warnings: List[Dict[str, Any]] = []
    seen_keys = set()
    skipped_duplicates = 0
    valid_rows_data: List[Dict[str, Any]] = []

    # Preload existing (name_lower, brand_lower, category_lower) keys for duplicate check
    existing_keys = {
        (p.name.strip().lower(), p.brand.name.strip().lower(), p.category.name.strip().lower())
        for p in db.query(Product).all()
    }
    existing_skus = {p.sku.strip().lower() for p in db.query(Product).filter(Product.sku.isnot(None)).all()}

    for idx, row in df.iterrows():
        row_num = int(idx) + 2  # 1-indexed with header row
        name = str(row.get("name", "")).strip() if pd.notna(row.get("name")) else ""
        category = str(row.get("category", "")).strip() if pd.notna(row.get("category")) else ""
        brand = str(row.get("brand", "")).strip() if pd.notna(row.get("brand")) else ""
        sku = str(row.get("sku", "")).strip() if pd.notna(row.get("sku")) else None

        if not name or not category or not brand:
            errors.append({"row": row_num, "reason": "Missing required value in name, category, or brand."})
            continue

        dedupe_key = (name.lower(), brand.lower(), category.lower())
        if dedupe_key in seen_keys or dedupe_key in existing_keys or (sku and sku.lower() in existing_skus):
            skipped_duplicates += 1
            warnings.append({"row": row_num, "reason": f"Duplicate record skipped for '{name}' ({brand})."})
            continue

        price_val: Optional[Decimal] = None
        if "price" in df.columns and pd.notna(row.get("price")):
            raw_price = str(row.get("price")).replace("$", "").replace(",", "").strip()
            try:
                dec = Decimal(raw_price)
                if dec <= 0:
                    errors.append({"row": row_num, "reason": f"Price must be positive (got {raw_price})."})
                    continue
                price_val = dec.quantize(Decimal("0.01"))
            except InvalidOperation:
                errors.append({"row": row_num, "reason": f"Invalid price format '{raw_price}'."})
                continue
        else:
            warnings.append({"row": row_num, "reason": f"'{name}' is missing price; marked as incomplete."})

        rating_val: Optional[float] = None
        if "review_rating" in df.columns and pd.notna(row.get("review_rating")):
            try:
                rating_val = float(row.get("review_rating"))
                if not (1.0 <= rating_val <= 5.0):
                    errors.append({"row": row_num, "reason": f"review_rating must be 1–5 (got {rating_val})."})
                    continue
            except (TypeError, ValueError):
                errors.append({"row": row_num, "reason": f"Invalid review_rating '{row.get('review_rating')}'."})
                continue

        seen_keys.add(dedupe_key)
        if sku:
            existing_skus.add(sku.lower())

        valid_rows_data.append(
            {
                "name": name,
                "sku": sku or None,
                "category": category,
                "brand": brand,
                "competitor": str(row.get("competitor", brand)).strip() if pd.notna(row.get("competitor")) else brand,
                "price": price_val,
                "currency": str(row.get("currency", "USD")).strip().upper()[:10] if pd.notna(row.get("currency")) else "USD",
                "description": str(row.get("description", "")).strip() if pd.notna(row.get("description")) else None,
                "features": _parse_kv_features(row.get("features", "")) if "features" in df.columns else [],
                "review_text": str(row.get("review_text", "")).strip() if "review_text" in df.columns and pd.notna(row.get("review_text")) else None,
                "review_rating": rating_val,
                "requested_features": _parse_list_cell(row.get("requested_features")) if "requested_features" in df.columns else [],
                "reported_issues": _parse_list_cell(row.get("reported_issues")) if "reported_issues" in df.columns else [],
                "sentiment": (
                    str(row.get("sentiment", "neutral")).strip().lower()
                    if "sentiment" in df.columns and pd.notna(row.get("sentiment"))
                    else "neutral"
                ),
                "source_label": (
                    str(row.get("source_label", filename)).strip()[:120]
                    if "source_label" in df.columns and pd.notna(row.get("source_label"))
                    else f"upload:{filename}"[:120]
                ),
                "validation_status": "valid" if price_val is not None else "incomplete",
            }
        )

    inserted_products = 0
    ds_name = source_name or f"Manual Upload: {filename}"
    data_source = None

    if commit_to_db and valid_rows_data:
        data_source = db.query(DataSource).filter(DataSource.name == ds_name).first()
        if not data_source:
            data_source = DataSource(
                name=ds_name,
                source_type="manual_upload",
                description=f"Manually uploaded via Admin Panel ({filename}).",
                is_verified=True,
                last_synced_at=datetime.now(timezone.utc),
            )
            db.add(data_source)
            db.flush()

        for item in valid_rows_data:
            cat = db.query(ProductCategory).filter(ProductCategory.name == item["category"]).first()
            if not cat:
                cat = ProductCategory(name=item["category"], slug=_slugify(item["category"]))
                db.add(cat)
                db.flush()

            brand = db.query(Brand).filter(Brand.name == item["brand"]).first()
            if not brand:
                brand = Brand(name=item["brand"], slug=_slugify(item["brand"]))
                db.add(brand)
                db.flush()

            comp = db.query(Competitor).filter(Competitor.name == item["competitor"]).first()
            if not comp:
                comp = Competitor(name=item["competitor"], brand_id=brand.id, market_tier="mid-range")
                db.add(comp)
                db.flush()

            product = Product(
                name=item["name"],
                sku=item["sku"],
                category_id=cat.id,
                brand_id=brand.id,
                competitor_id=comp.id,
                data_source_id=data_source.id,
                description=item["description"],
                currency=item["currency"],
                is_demo=False,
                validation_status=item["validation_status"],
            )
            db.add(product)
            db.flush()
            inserted_products += 1

            for f_key, f_val in item["features"]:
                db.add(
                    ProductAttribute(
                        product_id=product.id,
                        attr_key=f_key[:120],
                        attr_value=f_val[:500],
                        value_type="boolean" if f_val.lower() in ("yes", "no", "true", "false") else "text",
                        is_feature=True,
                    )
                )

            if item["price"] is not None:
                db.add(
                    PriceObservation(
                        product_id=product.id,
                        data_source_id=data_source.id,
                        price=item["price"],
                        currency=item["currency"],
                        source_label=item["source_label"],
                        observed_at=datetime.now(timezone.utc),
                        is_demo=False,
                    )
                )

            if item["review_text"] and item["review_rating"] is not None:
                sent = item["sentiment"] if item["sentiment"] in ("positive", "neutral", "negative") else "neutral"
                db.add(
                    CustomerReview(
                        product_id=product.id,
                        data_source_id=data_source.id,
                        reviewer_label="Uploaded Feedback",
                        rating=item["review_rating"],
                        body=item["review_text"],
                        sentiment=sent,
                        requested_features=item["requested_features"],
                        reported_issues=item["reported_issues"],
                        reviewed_at=datetime.now(timezone.utc),
                        is_demo=False,
                    )
                )

    batch = UploadBatch(
        filename=filename[:255],
        file_type=file_type,
        data_source_id=data_source.id if data_source else None,
        uploaded_by_id=uploaded_by_id,
        total_rows=total_rows,
        valid_rows=len(valid_rows_data),
        skipped_duplicates=skipped_duplicates,
        error_rows=len(errors),
        status="committed" if commit_to_db else "validated",
        validation_summary_json={"errors": errors[:50], "warnings": warnings[:50]},
    )
    db.add(batch)
    db.commit()
    db.refresh(batch)

    return {
        "batch_id": batch.id,
        "filename": filename,
        "status": batch.status,
        "total_rows": total_rows,
        "valid_rows": len(valid_rows_data),
        "inserted_products": inserted_products,
        "skipped_duplicates": skipped_duplicates,
        "error_rows": len(errors),
        "errors": errors[:50],
        "warnings": warnings[:50],
    }
