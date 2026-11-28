"""Tests v3.0 : Audit de superficie par polygone GPS (Area Audit), confidentialité coop et Gestionnaire de tâches."""
from __future__ import annotations

from tests.conftest import create_user_and_headers


def test_polygon_area_audit_and_farm_tasks(client, db_session):
    prod_id, hdr_p = create_user_and_headers(client, db_session, full_name="Prod V3", email="prodv3@td.test", gps_consent=False)
    _coop_u, hdr_coop = create_user_and_headers(client, db_session, full_name="Coop V3", email="coopv3@td.test", role="coop_admin")

    farm = client.post("/api/v1/farms", json={"name": "Ferme Polygone", "region": "Moyen-Chari"}, headers=hdr_p).json()
    plot = client.post(
        f"/api/v1/farms/{farm['id']}/plots",
        json={"name": "Champ Maïs Audit", "area_value": 1.0, "area_unit": "ha"},
        headers=hdr_p,
    ).json()

    # Carré d'environ 100 m x 100 m (~1 ha) près de Sarh (lat ~9.14, lon ~18.39)
    square_pts = [
        {"lat": 9.1400, "lon": 18.3900},
        {"lat": 9.1400, "lon": 18.39091},
        {"lat": 9.1409, "lon": 18.39091},
        {"lat": 9.1409, "lon": 18.3900},
    ]

    # Refusé si consentement gps_location non accordé
    denied = client.put(
        f"/api/v1/plots/{plot['id']}/polygon-audit",
        json={"base_version": 1, "points": square_pts},
        headers=hdr_p,
    )
    assert denied.status_code == 403

    # Activation consentement GPS -> audit polygone calcule ~1.0 ha et journalise plot_area_history
    assert client.post("/api/v1/me/consents", json={"consent_type": "gps_location", "granted": True}, headers=hdr_p).status_code == 201
    audit = client.put(
        f"/api/v1/plots/{plot['id']}/polygon-audit",
        json={"base_version": 1, "points": square_pts, "reason": "Audit contour GPS terrain"},
        headers=hdr_p,
    )
    assert audit.status_code == 200, audit.text
    a_data = audit.json()
    assert 0.85 <= a_data["area_ha"] <= 1.15
    assert a_data["version"] == 2

    hist = client.get(f"/api/v1/plots/{plot['id']}/area-history", headers=hdr_p).json()
    assert len(hist) == 1

    # Vérifie que coop_admin ne reçoit PAS le polygone GPS exact (Section 23)
    coop = client.post("/api/v1/cooperatives", json={"name": "Coop Sarh", "region": "Moyen-Chari"}, headers=hdr_coop).json()
    client.post(f"/api/v1/cooperatives/{coop['id']}/members", json={"user_id": prod_id, "share_plots": True}, headers=hdr_coop)
    map_coop = client.get("/api/v1/map/plots", headers=hdr_coop).json()
    assert map_coop["items"][0]["boundary_geojson"] is None

    # Gestionnaire de tâches agricoles
    t = client.post(
        "/api/v1/tasks",
        json={"farm_id": farm["id"], "plot_id": plot["id"], "title": "Désherbage maïs rangées Nord", "due_date": "2026-07-10", "priority": "high"},
        headers=hdr_p,
    )
    assert t.status_code == 201
    tid = t.json()["id"]
    upd = client.patch(f"/api/v1/tasks/{tid}", json={"status": "done"}, headers=hdr_p)
    assert upd.status_code == 200
    assert upd.json()["status"] == "done"
    assert len(client.get("/api/v1/tasks", headers=hdr_p).json()) == 1

