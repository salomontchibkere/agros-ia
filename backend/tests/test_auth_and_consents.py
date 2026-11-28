"""Tests EXG-AUTH-01 & EXG-AUTH-02 : Inscription, consentements granulaires, Argon2id, rotation & révocation."""
from __future__ import annotations

from app.core.security import rate_limiter
from app.models.entities import User


def test_register_defaults_and_non_active_country_rejected(client, db_session):
    # Pays non activé (CM) refusé tant qu'aucune validation locale n'est effectuée
    resp_cm = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Test Cameroun",
            "phone": "+23760000001",
            "password": "Password2026!",
            "country_code": "CM",
            "consents": {"terms_privacy": True},
        },
    )
    assert resp_cm.status_code == 400

    # Inscription Tchad sans consentement CGU refusée
    resp_no_terms = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Moussa Test",
            "phone": "+23561111111",
            "password": "Password2026!",
            "country_code": "TD",
            "consents": {"terms_privacy": False},
        },
    )
    assert resp_no_terms.status_code == 422

    # Inscription Tchad nominale : rôle producteur, options sensibles désactivées par défaut, mot de passe haché Argon2
    resp = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Moussa Tchad",
            "phone": "+23561111111",
            "password": "Password2026!",
            "country_code": "TD",
            "consents": {"terms_privacy": True},
        },
    )
    assert resp.status_code == 201, resp.text
    data = resp.json()
    assert data["user"]["role"] == "producteur"
    assert data["user"]["country_code"] == "TD"

    u = db_session.get(User, data["user"]["id"])
    assert u is not None
    assert u.password_hash.startswith("$argon2id$")
    assert "Password2026!" not in u.password_hash

    me = client.get("/api/v1/me", headers={"Authorization": f"Bearer {data['access_token']}"})
    assert me.status_code == 200
    consents = me.json()["consents"]
    assert consents["terms_privacy"]["granted"] is True
    assert consents["gps_location"]["granted"] is False
    assert consents["photo_storage"]["granted"] is False
    assert consents["coop_sharing"]["granted"] is False


def test_login_rate_limit_refresh_rotation_and_logout_all(client):
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Amina Test",
            "email": "amina@agrosmart.td",
            "password": "Password2026!",
            "country_code": "TD",
            "consents": {"terms_privacy": True},
        },
    )
    assert reg.status_code == 201
    refresh_1 = reg.json()["refresh_token"]

    # Rotation refresh token
    ref = client.post("/api/v1/auth/refresh", json={"refresh_token": refresh_1})
    assert ref.status_code == 200
    access_2 = ref.json()["access_token"]

    # Ancien refresh token révoqué après rotation
    reuse = client.post("/api/v1/auth/refresh", json={"refresh_token": refresh_1})
    assert reuse.status_code == 401

    # Logout all révoque immédiatement l'access token courant
    out = client.post("/api/v1/auth/logout?all=true", headers={"Authorization": f"Bearer {access_2}"})
    assert out.status_code == 204
    blocked = client.get("/api/v1/me", headers={"Authorization": f"Bearer {access_2}"})
    assert blocked.status_code == 401

    # Rate limit après 5 tentatives échouées -> 429
    rate_limiter.reset()
    for _ in range(5):
        bad = client.post("/api/v1/auth/login", json={"identifier": "amina@agrosmart.td", "password": "WrongPassword!"})
        assert bad.status_code == 401
    locked = client.post("/api/v1/auth/login", json={"identifier": "amina@agrosmart.td", "password": "Password2026!"})
    assert locked.status_code == 429

