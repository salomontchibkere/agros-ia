"""Suite de tests de robustesse et durcissement (erreurs uniformes, headers sécurité, readiness, sync complet, masquage logs)."""
from __future__ import annotations

import uuid

from app.core.logging_utils import redact_dict
from tests.conftest import create_user_and_headers


def test_security_headers_readiness_and_uniform_error_envelope(client, db_session):
    # 1. Readiness probe vérifie BDD + pays TD + stockage privé
    r_ready = client.get("/api/v1/ready")
    assert r_ready.status_code == 200
    assert r_ready.json()["status"] == "ready"
    assert r_ready.headers["X-Content-Type-Options"] == "nosniff"
    assert r_ready.headers["X-Frame-Options"] == "DENY"
    assert "Referrer-Policy" in r_ready.headers
    assert r_ready.headers["X-Request-Id"].startswith("req_")

    # 2. Enveloppe d'erreur uniforme 422 (sans stacktrace ni format brut)
    r_val = client.post("/api/v1/auth/login", json={"identifier": "a"})
    assert r_val.status_code == 422
    body = r_val.json()
    assert body["error"]["code"] == "VALIDATION_ERROR"
    assert body["error"]["request_id"].startswith("req_")
    assert len(body["error"]["details"]["fields"]) >= 1
    assert r_val.headers.get("Cache-Control") == "no-store"

    # 3. Masquage strict des secrets & GPS dans les logs JSON
    cleaned = redact_dict({
        "password": "secret",
        "access_token": "jwt123",
        "approx_lat": 12.13,
        "nested": {"refresh_token": "ref999", "safe": "ok"},
    })
    assert cleaned["password"] == "[REDACTED]"
    assert cleaned["access_token"] == "[REDACTED]"
    assert cleaned["approx_lat"] == "[REDACTED]"
    assert cleaned["nested"]["refresh_token"] == "[REDACTED]"
    assert cleaned["nested"]["safe"] == "ok"


def test_sync_offline_full_entities_and_rbac_enforcement(client, db_session):
    _u1, hdr1 = create_user_and_headers(client, db_session, full_name="Robust Prod 1", email="rob1@td.test")
    _u2, hdr2 = create_user_and_headers(client, db_session, full_name="Robust Prod 2", email="rob2@td.test")

    # Création exploitation, parcelle, campagne, pluie, sol et irrigation 100 % via /sync/push
    op_farm = str(uuid.uuid4())
    res_f = client.post(
        "/api/v1/sync/push",
        json={"operations": [{"client_operation_id": op_farm, "entity_type": "farm", "action": "create", "payload": {"name": "Ferme Offline", "region": "Logone Oriental"}}]},
        headers=hdr1,
    ).json()["results"][0]
    assert res_f["status"] == "applied"
    farm_id = res_f["entity_id"]

    # Update farm + conflit version
    op_f_upd = str(uuid.uuid4())
    res_f2 = client.post(
        "/api/v1/sync/push",
        json={"operations": [{"client_operation_id": op_f_upd, "entity_type": "farm", "action": "update", "entity_id": farm_id, "base_version": 1, "payload": {"name": "Ferme Offline v2"}}]},
        headers=hdr1,
    ).json()["results"][0]
    assert res_f2["status"] == "applied"
    assert res_f2["server_version"] == 2

    res_f_conf = client.post(
        "/api/v1/sync/push",
        json={"operations": [{"client_operation_id": str(uuid.uuid4()), "entity_type": "farm", "action": "update", "entity_id": farm_id, "base_version": 1, "payload": {"name": "Conflit"}}]},
        headers=hdr1,
    ).json()["results"][0]
    assert res_f_conf["status"] == "conflict"
    assert res_f_conf["http_status"] == 409

    # Création parcelle offline
    res_p = client.post(
        "/api/v1/sync/push",
        json={"operations": [{"client_operation_id": str(uuid.uuid4()), "entity_type": "plot", "action": "create", "parent_id": farm_id, "payload": {"name": "Parcelle Arachide", "area_value": 1.5, "area_unit": "ha"}}]},
        headers=hdr1,
    ).json()["results"][0]
    assert res_p["status"] == "applied"
    plot_id = res_p["entity_id"]

    # Lot offline combiné : pluie + sol + irrigation + campagne
    op_rain = str(uuid.uuid4())
    batch = [
        {"client_operation_id": op_rain, "entity_type": "rainfall", "action": "create", "parent_id": plot_id, "payload": {"recorded_date": "2026-07-15", "rainfall_mm": 24.0, "intensity_label": "moderee"}},
        {"client_operation_id": str(uuid.uuid4()), "entity_type": "soil", "action": "create", "parent_id": plot_id, "payload": {"measured_at": "2026-07-01", "source_type": "observation_declaree", "method_note": "Observation champ", "texture": "Sableux"}},
        {"client_operation_id": str(uuid.uuid4()), "entity_type": "irrigation", "action": "create", "parent_id": plot_id, "payload": {"logged_at": "2026-07-16", "water_source": "Pluie", "method": "pluie_observee"}},
        {"client_operation_id": str(uuid.uuid4()), "entity_type": "campaign", "action": "create", "parent_id": plot_id, "payload": {"crop_name": "Arachide", "start_date_precision": "approximate", "start_date_label": "Début juillet"}},
    ]
    res_batch = client.post("/api/v1/sync/push", json={"operations": batch}, headers=hdr1).json()["results"]
    assert all(r["status"] == "applied" for r in res_batch)

    # Rejeu d'un client_operation_id déjà utilisé par u1 depuis le compte u2 -> bloqué 403 !
    hijack = client.post(
        "/api/v1/sync/push",
        json={"operations": [{"client_operation_id": op_rain, "entity_type": "rainfall", "action": "create", "parent_id": plot_id, "payload": {"recorded_date": "2026-07-15", "rainfall_mm": 10.0}}]},
        headers=hdr2,
    ).json()["results"][0]
    assert hijack["status"] == "error"
    assert hijack["http_status"] == 403

    # Tentative de poussée offline de u2 sur la parcelle de u1 -> bloquée 403 !
    idor_sync = client.post(
        "/api/v1/sync/push",
        json={"operations": [{"client_operation_id": str(uuid.uuid4()), "entity_type": "rainfall", "action": "create", "parent_id": plot_id, "payload": {"recorded_date": "2026-07-18", "rainfall_mm": 5.0}}]},
        headers=hdr2,
    ).json()["results"][0]
    assert idor_sync["status"] == "error"
    assert idor_sync["http_status"] == 403

