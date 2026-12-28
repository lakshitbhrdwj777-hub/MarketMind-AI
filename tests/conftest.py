"""Shared Pytest fixtures using an isolated test database (never touches production)."""
from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

BACKEND_DIR = Path(__file__).resolve().parents[1] / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.database import Base, get_db
from app.core.security import create_access_token, hash_password
from app.models.entities import User


@pytest.fixture(scope="function")
def db_engine():
    """Create an isolated SQLite in-memory DB, or PostgreSQL if TEST_DATABASE_URL is set."""
    test_url = os.getenv("TEST_DATABASE_URL", "").strip()
    if test_url:
        engine = create_engine(test_url, pool_pre_ping=True, future=True)
    else:
        engine = create_engine(
            "sqlite:///:memory:",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
            future=True,
        )

        @event.listens_for(engine, "connect")
        def _fk_on(dbapi_conn, _rec):
            cur = dbapi_conn.cursor()
            cur.execute("PRAGMA foreign_keys=ON")
            cur.close()

    Base.metadata.create_all(bind=engine)
    yield engine
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


@pytest.fixture(scope="function")
def db_session(db_engine):
    TestingSession = sessionmaker(autocommit=False, autoflush=False, bind=db_engine, future=True)
    session = TestingSession()
    try:
        yield session
    finally:
        session.rollback()
        session.close()


@pytest.fixture(scope="function")
def test_users(db_session):
    admin = User(
        email="test_admin@marketmind.local",
        full_name="Test Admin",
        hashed_password=hash_password("AdminPass!123"),
        role="admin",
        is_active=True,
    )
    analyst = User(
        email="test_analyst@marketmind.local",
        full_name="Test Analyst",
        hashed_password=hash_password("AnalystPass!123"),
        role="analyst",
        is_active=True,
    )
    viewer = User(
        email="test_viewer@marketmind.local",
        full_name="Test Viewer",
        hashed_password=hash_password("ViewerPass!123"),
        role="viewer",
        is_active=True,
    )
    db_session.add_all([admin, analyst, viewer])
    db_session.commit()
    for u in (admin, analyst, viewer):
        db_session.refresh(u)
    return {"admin": admin, "analyst": analyst, "viewer": viewer}


@pytest.fixture(scope="function")
def client(db_session, test_users, db_engine, monkeypatch):
    from fastapi.testclient import TestClient
    import app.main as main_mod
    from app.main import app

    # Never touch the production DATABASE_URL during TestClient startup.
    monkeypatch.setattr(main_mod, "engine", db_engine)
    monkeypatch.setattr(main_mod.settings, "seed_demo_data", False)

    def _override_get_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = _override_get_db
    with TestClient(app) as tc:
        yield tc
    app.dependency_overrides.clear()


@pytest.fixture
def admin_headers(test_users):
    token = create_access_token(str(test_users["admin"].id), "admin")
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def analyst_headers(test_users):
    token = create_access_token(str(test_users["analyst"].id), "analyst")
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def viewer_headers(test_users):
    token = create_access_token(str(test_users["viewer"].id), "viewer")
    return {"Authorization": f"Bearer {token}"}
