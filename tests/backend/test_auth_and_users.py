"""Backend API tests for authentication and user role management."""
from __future__ import annotations

import pytest


@pytest.mark.backend
def test_register_login_and_me(client):
    reg = client.post(
        "/api/v1/auth/register",
        json={"full_name": "New User", "email": "new@example.com", "password": "StrongPassword!1"},
    )
    assert reg.status_code == 201
    data = reg.json()
    assert data["user"]["email"] == "new@example.com"
    assert data["user"]["role"] == "analyst"
    token = data["access_token"]

    me = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["full_name"] == "New User"

    dup = client.post(
        "/api/v1/auth/register",
        json={"full_name": "Dup User", "email": "new@example.com", "password": "StrongPassword!1"},
    )
    assert dup.status_code == 409

    login_bad = client.post("/api/v1/auth/login", json={"email": "new@example.com", "password": "wrong"})
    assert login_bad.status_code == 401


@pytest.mark.backend
def test_admin_user_management_rbac(client, admin_headers, analyst_headers, test_users):
    assert client.get("/api/v1/auth/users", headers=analyst_headers).status_code == 403

    res = client.get("/api/v1/auth/users", headers=admin_headers)
    assert res.status_code == 200
    assert len(res.json()) >= 3

    target_id = test_users["viewer"].id
    patch = client.patch(f"/api/v1/auth/users/{target_id}", headers=admin_headers, json={"role": "analyst"})
    assert patch.status_code == 200
    assert patch.json()["role"] == "analyst"
