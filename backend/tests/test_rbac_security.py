"""Tests EXG-RBAC-01, EXG-RBAC-02 & SCN-06 : Contrôles d'accès API directs tous rôles et révocation immédiate."""
from __future__ import annotations

from tests.conftest import create_user_and_headers


def test_rbac_isolation_mandates_coop_revocation_and_admin_limits(client, db_session):
    prod_a_id, hdr_a = create_user_and_headers(client, db_session, full_name="Prod A", email="proda@td.test", role="producteur")
    _prod_b_id, hdr_b = create_user_and_headers(client, db_session, full_name="Prod B", email="prodb@td.test", role="producteur")
    agent_id, hdr_agent = create_user_and_headers(client, db_session, full_name="Agent 1", email="agent1@td.test", role="agent")
    _agro_id, hdr_agro = create_user_and_headers(client, db_session, full_name="Agro 1", email="agro1@td.test", role="agronome")
    _coop_id_u, hdr_coop = create_user_and_headers(client, db_session, full_name="Coop Admin", email="coop@td.test", role="coop_admin")
    _admin_id, hdr_admin = create_user_and_headers(client, db_session, full_name="Admin Tech", email="admin@td.test", role="admin")

    # Producteur A crée une exploitation + parcelle + campagne + observation privée
    f_resp = client.post("/api/v1/farms", json={"name": "Ferme A", "region": "Chari-Baguirmi"}, headers=hdr_a)
    assert f_resp.status_code == 201
    farm_a_id = f_resp.json()["id"]

    p_resp = client.post(f"/api/v1/farms/{farm_a_id}/plots", json={"name": "Parcelle A1", "area_value": 1.0, "area_unit": "ha"}, headers=hdr_a)
    assert p_resp.status_code == 201
    plot_a_id = p_resp.json()["id"]

    c_resp = client.post(
        f"/api/v1/plots/{plot_a_id}/campaigns",
        json={"crop_name": "Sorgho", "start_date_precision": "approximate", "start_date_label": "Mi-juin"},
        headers=hdr_a,
    )
    assert c_resp.status_code == 201
    camp_a_id = c_resp.json()["id"]

    obs_priv = client.post(
        f"/api/v1/campaigns/{camp_a_id}/observations",
        json={"observed_at": "2026-07-10", "plant_part": "feuille", "symptoms": ["taches"], "shared_for_review": False},
        headers=hdr_a,
    )
    assert obs_priv.status_code == 201
    obs_priv_id = obs_priv.json()["id"]

    # 1. Producteur B ne peut accéder directement par API à l'exploitation/parcelle de A
    assert client.get(f"/api/v1/farms/{farm_a_id}", headers=hdr_b).status_code == 403
    assert client.get(f"/api/v1/farms/{farm_a_id}/plots", headers=hdr_b).status_code == 403
    assert client.get(f"/api/v1/observations/{obs_priv_id}", headers=hdr_b).status_code == 403

    # 2. SCN-06 : Agent sans mandat reçoit 403
    assert client.get(f"/api/v1/farms/{farm_a_id}", headers=hdr_agent).status_code == 403

    # 3. Annexe 5 : Admin technique n'a PAS d'accès libre aux données privées
    assert client.get(f"/api/v1/farms/{farm_a_id}", headers=hdr_admin).status_code == 403
    assert client.get(f"/api/v1/observations/{obs_priv_id}", headers=hdr_admin).status_code == 403

    # 4. Agronome ne peut PAS lire une observation privée non soumise
    assert client.get(f"/api/v1/observations/{obs_priv_id}", headers=hdr_agro).status_code == 403

    # 5. Coopérative + mandat agent : accès accordé, puis retrait membre révoque immédiatement l'agent !
    coop = client.post("/api/v1/cooperatives", json={"name": "Coop Chari", "region": "Chari-Baguirmi"}, headers=hdr_coop)
    assert coop.status_code == 201
    coop_id = coop.json()["id"]

    add_mem = client.post(
        f"/api/v1/cooperatives/{coop_id}/members",
        json={"user_id": prod_a_id, "member_role": "member", "share_aggregates": True, "share_plots": True},
        headers=hdr_coop,
    )
    assert add_mem.status_code == 201

    mandate = client.post(
        "/api/v1/mandates",
        json={"agent_user_id": agent_id, "farm_id": farm_a_id, "cooperative_id": coop_id, "can_write": True},
        headers=hdr_a,
    )
    assert mandate.status_code == 201

    # L'agent mandaté accède désormais à Ferme A et peut ajouter une note agent séparée
    assert client.get(f"/api/v1/farms/{farm_a_id}", headers=hdr_agent).status_code == 200
    note_resp = client.patch(
        f"/api/v1/observations/{obs_priv_id}",
        json={"base_version": 1, "agent_note": "Visite terrain confirmant présence de taches sur bordure."},
        headers=hdr_agent,
    )
    assert note_resp.status_code == 200
    assert note_resp.json()["agent_note"] is not None

    # Le producteur A quitte la coopérative -> révocation IMMÉDIATE des accès coop et agent
    rev = client.post(f"/api/v1/cooperatives/{coop_id}/members/{prod_a_id}/revoke", headers=hdr_a)
    assert rev.status_code == 200
    assert rev.json()["revoked_mandates"] == 1
    assert client.get(f"/api/v1/farms/{farm_a_id}", headers=hdr_agent).status_code == 403
    assert client.get(f"/api/v1/farms/{farm_a_id}", headers=hdr_coop).status_code == 403

    # 6. Action admin sensible : motif obligatoire + entrée audit immuable
    bad_admin = client.post(
        f"/api/v1/admin/users/{prod_a_id}/role",
        json={"role": "agent", "justification": "   "},
        headers=hdr_admin,
    )
    assert bad_admin.status_code == 422

    ok_admin = client.post(
        f"/api/v1/admin/users/{prod_a_id}/role",
        json={"role": "agent", "justification": "Validation officielle suite formation pilote"},
        headers=hdr_admin,
    )
    assert ok_admin.status_code == 200
    logs = client.get("/api/v1/admin/audit-logs", headers=hdr_admin).json()
    assert any(l["action"] == "admin_role_changed" and l["resource_id"] == prod_a_id for l in logs)

