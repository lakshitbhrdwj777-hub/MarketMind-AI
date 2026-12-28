"""Security, validation, authorization, upload, and error-handling tests."""
from __future__ import annotations

import io
import pytest

from app.core.security import create_access_token


@pytest.mark.security
def test_unauthorized_and_tampered_tokens_rejected(client):
    assert client.get("/api/v1/dashboard/overview").status_code == 401
    assert client.get("/api/v1/products", headers={"Authorization": "Bearer invalid.jwt.token"}).status_code == 401

    expired = create_access_token("1", "admin", expires_minutes=-5)
    assert client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {expired}"}).status_code == 401


@pytest.mark.security
def test_viewer_cannot_mutate_catalog_or_upload(client, viewer_headers):
    assert client.post("/api/v1/categories", headers=viewer_headers, json={"name": "HackCat"}).status_code == 403
    assert client.get("/api/v1/admin/activity", headers=viewer_headers).status_code == 403
    assert client.post(
        "/api/v1/ingestion/upload",
        headers=viewer_headers,
        files={"file": ("test.csv", io.BytesIO(b"name,category,brand\nX,Y,Z"), "text/csv")},
    ).status_code == 403


@pytest.mark.security
def test_invalid_file_uploads_rejected(client, admin_headers):
    # Unsupported extension (.exe)
    bad_ext = client.post(
        "/api/v1/ingestion/upload",
        headers=admin_headers,
        files={"file": ("malware.exe", io.BytesIO(b"MZ"), "application/octet-stream")},
    )
    assert bad_ext.status_code == 400

    # Empty file
    empty = client.post(
        "/api/v1/ingestion/upload",
        headers=admin_headers,
        files={"file": ("empty.csv", io.BytesIO(b""), "text/csv")},
    )
    assert empty.status_code == 400

    # Missing required columns
    bad_cols = client.post(
        "/api/v1/ingestion/upload",
        headers=admin_headers,
        files={"file": ("bad.csv", io.BytesIO(b"foo,bar\n1,2"), "text/csv")},
    )
    assert bad_cols.status_code == 400


@pytest.mark.security
def test_security_headers_and_input_validation(client, admin_headers):
    health = client.get("/health")
    assert health.status_code == 200
    assert health.headers.get("x-content-type-options") == "nosniff"
    assert health.headers.get("x-frame-options") == "DENY"

    bad_reg = client.post("/api/v1/auth/register", json={"full_name": "X", "email": "not-an-email", "password": "123"})
    assert bad_reg.status_code == 422

    bad_report = client.post("/api/v1/reports/generate", headers=admin_headers, json={"report_type": "invalid_type"})
    assert bad_report.status_code == 422

    unknown_agent = client.post("/api/v1/agents/run/nonexistent", headers=admin_headers, json={})
    assert unknown_agent.status_code == 404
