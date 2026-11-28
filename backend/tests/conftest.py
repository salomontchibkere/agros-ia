"""Fixtures Pytest isolées pour la suite de tests AGROSMART AI MVP v1 (Section 36)."""
from __future__ import annotations

import os
from pathlib import Path
from typing import Dict, Tuple

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session, sessionmaker

# Force mode test sécurisé avant import des settings
os.environ["APP_ENV"] = "test"
os.environ["JWT_SECRET_KEY"] = "test_secret_key_for_agrosmart_ai_mvp_v1_at_least_32_chars"

from app.core.config import get_settings
from app.core.database import Base, get_db
from app.core.security import hash_password, rate_limiter
from app.main import create_app
from app.models.entities import ConsentRecord, User
from app.routers.system import ensure_default_country


@pytest.fixture()
def test_env(tmp_path: Path):
    db_file = tmp_path / "test_agrosmart.db"
    media_dir = tmp_path / "private_media"
    media_dir.mkdir(parents=True, exist_ok=True)

    os.environ["DATABASE_URL"] = f"sqlite+pysqlite:///{db_file}"
    os.environ["MEDIA_LOCAL_DIR"] = str(media_dir)
    get_settings.cache_clear()
    rate_limiter.reset()

    engine = create_engine(
        f"sqlite+pysqlite:///{db_file}",
        future=True,
        connect_args={"check_same_thread": False},
    )

    @event.listens_for(engine, "connect")
    def _pragma_fk(dbapi_connection, _connection_record):
        cur = dbapi_connection.cursor()
        cur.execute("PRAGMA foreign_keys=ON")
        cur.close()

    TestingSessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)
    Base.metadata.create_all(bind=engine)

    with TestingSessionLocal() as db:
        ensure_default_country(db)

    app = create_app()

    def _override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = _override_get_db

    with TestClient(app) as client:
        yield {
            "client": client,
            "session_factory": TestingSessionLocal,
            "media_dir": media_dir,
        }

    Base.metadata.drop_all(bind=engine)
    engine.dispose()
    get_settings.cache_clear()


@pytest.fixture()
def client(test_env) -> TestClient:
    return test_env["client"]


@pytest.fixture()
def db_session(test_env) -> Session:
    db = test_env["session_factory"]()
    try:
        yield db
    finally:
        db.close()


def create_user_and_headers(
    client: TestClient,
    db: Session,
    *,
    full_name: str,
    email: str,
    password: str = "TchadAgro2026!",
    role: str = "producteur",
    photo_consent: bool = False,
    gps_consent: bool = False,
) -> Tuple[str, Dict[str, str]]:
    user = User(
        country_code="TD",
        full_name=full_name,
        email=email,
        password_hash=hash_password(password),
        role=role,
        organization="Org Test" if role in ("agronome", "coop_admin") else None,
    )
    db.add(user)
    db.flush()
    db.add(ConsentRecord(user_id=user.id, consent_type="terms_privacy", granted=True))
    if photo_consent:
        db.add(ConsentRecord(user_id=user.id, consent_type="photo_storage", granted=True))
    if gps_consent:
        db.add(ConsentRecord(user_id=user.id, consent_type="gps_location", granted=True))
    db.commit()

    resp = client.post("/api/v1/auth/login", json={"identifier": email, "password": password})
    assert resp.status_code == 200, resp.text
    token = resp.json()["access_token"]
    return user.id, {"Authorization": f"Bearer {token}"}

