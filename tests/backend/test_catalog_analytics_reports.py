"""Backend API tests for catalog, analytics, reports, and CSV ingestion."""
from __future__ import annotations

import io
import pytest


def _seed_via_api(client, admin_headers):
    cat = client.post("/api/v1/categories", headers=admin_headers, json={"name": "Smartphones"}).json()
    b1 = client.post("/api/v1/brands", headers=admin_headers, json={"name": "BrandOne"}).json()
    b2 = client.post("/api/v1/brands", headers=admin_headers, json={"name": "BrandTwo"}).json()

    p1 = client.post(
        "/api/v1/products",
        headers=admin_headers,
        json={
            "name": "Phone A",
            "sku": "PA-1",
            "category_id": cat["id"],
            "brand_id": b1["id"],
            "initial_price": 400.00,
            "is_demo": True,
            "attributes": [{"attr_key": "5G", "attr_value": "Yes", "value_type": "boolean"}],
        },
    ).json()
    p2 = client.post(
        "/api/v1/products",
        headers=admin_headers,
        json={
            "name": "Phone B",
            "sku": "PB-1",
            "category_id": cat["id"],
            "brand_id": b2["id"],
            "initial_price": 600.00,
            "is_demo": True,
            "attributes": [{"attr_key": "5G", "attr_value": "Yes", "value_type": "boolean"}],
        },
    ).json()
    client.post(
        f"/api/v1/products/{p1['id']}/reviews",
        headers=admin_headers,
        json={"rating": 3.5, "body": "Wish it had Removable Battery", "sentiment": "neutral", "requested_features": ["Removable Battery"]},
    )
    client.post(
        f"/api/v1/products/{p2['id']}/reviews",
        headers=admin_headers,
        json={"rating": 3.0, "body": "Needs Removable Battery", "sentiment": "negative", "requested_features": ["Removable Battery"]},
    )
    return cat, b1, b2, p1, p2


@pytest.mark.backend
def test_catalog_dashboard_and_analytics_flow(client, admin_headers, viewer_headers):
    cat, _, _, p1, _ = _seed_via_api(client, admin_headers)

    # Duplicate SKU returns 409
    dup = client.post(
        "/api/v1/products",
        headers=admin_headers,
        json={"name": "Phone A Dup", "sku": "PA-1", "category_id": cat["id"], "brand_id": p1["brand_id"]},
    )
    assert dup.status_code == 409

    # Viewer can read dashboard & analytics
    dash = client.get("/api/v1/dashboard/overview", headers=viewer_headers)
    assert dash.status_code == 200
    kpis = dash.json()["kpis"]
    assert kpis["total_products"] == 2
    assert kpis["average_price"] == 500.0

    gaps = client.get("/api/v1/analytics/product-gaps?min_request_count=2", headers=viewer_headers)
    assert gaps.status_code == 200
    assert any(g["feature_name"] == "Removable Battery" for g in gaps.json()["gaps"])


@pytest.mark.backend
def test_reports_generate_and_export_pdf_csv(client, admin_headers):
    _seed_via_api(client, admin_headers)
    rep = client.post(
        "/api/v1/reports/generate",
        headers=admin_headers,
        json={"report_type": "pricing", "title": "Test Pricing Report"},
    )
    assert rep.status_code == 201
    rid = rep.json()["id"]

    pdf = client.get(f"/api/v1/reports/{rid}/export/pdf", headers=admin_headers)
    assert pdf.status_code == 200
    assert pdf.headers["content-type"] == "application/pdf"
    assert pdf.content.startswith(b"%PDF")

    csv_resp = client.get(f"/api/v1/reports/{rid}/export/csv", headers=admin_headers)
    assert csv_resp.status_code == 200
    assert "Test Pricing Report" in csv_resp.text


@pytest.mark.backend
def test_csv_upload_validation_and_duplicate_skip(client, admin_headers):
    csv_body = (
        "name,category,brand,price,features,review_text,review_rating,requested_features\n"
        "Upload Watch,Fitness,UpBrand,199.50,GPS: Yes; Water Resistant: Yes,Great watch,4.5,Solar Charging\n"
        "Upload Watch,Fitness,UpBrand,199.50,GPS: Yes,Duplicate row,4.0,\n"
        "Bad Price Item,Fitness,UpBrand,-20.00,GPS: No,,\n"
    ).encode("utf-8")

    resp = client.post(
        "/api/v1/ingestion/upload?commit=true",
        headers=admin_headers,
        files={"file": ("sample.csv", io.BytesIO(csv_body), "text/csv")},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["total_rows"] == 3
    assert body["inserted_products"] == 1
    assert body["skipped_duplicates"] == 1
    assert body["error_rows"] == 1

    # Connectors endpoint lists Phase 2 stubs safely
    conns = client.get("/api/v1/ingestion/connectors", headers=admin_headers)
    assert conns.status_code == 200
    assert len(conns.json()["connectors"]) >= 2
