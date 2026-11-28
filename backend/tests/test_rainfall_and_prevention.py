"""Tests v2.1 : Pluviométrie réelle mesurée au champ (cumuls 7j/30j) et Guides prévention Maïs/Arachide."""
from __future__ import annotations

from datetime import timedelta

from app.core.security import utcnow
from tests.conftest import create_user_and_headers


def test_rainfall_logs_summary_and_mais_arachide_prevention_guides(client, db_session):
    _pid, hdr_p = create_user_and_headers(client, db_session, full_name="Prod Mais", email="mais@td.test", role="producteur")
    _pid2, hdr_p2 = create_user_and_headers(client, db_session, full_name="Autre", email="autre_r@td.test", role="producteur")

    farm = client.post("/api/v1/farms", json={"name": "Ferme Logone", "region": "Logone Occidental"}, headers=hdr_p).json()
    plot = client.post(
        f"/api/v1/farms/{farm['id']}/plots",
        json={"name": "Champ Maïs Sud", "area_value": 2.5, "area_unit": "ha"},
        headers=hdr_p,
    ).json()

    today = utcnow().date()
    r1 = client.post(
        f"/api/v1/plots/{plot['id']}/rainfall-logs",
        json={"recorded_date": (today - timedelta(days=2)).isoformat(), "measurement_source": "pluviometre_parcelle", "rainfall_mm": 18.5, "intensity_label": "moderee"},
        headers=hdr_p,
    )
    assert r1.status_code == 201
    r2 = client.post(
        f"/api/v1/plots/{plot['id']}/rainfall-logs",
        json={"recorded_date": (today - timedelta(days=12)).isoformat(), "measurement_source": "pluviometre_parcelle", "rainfall_mm": 32.0, "intensity_label": "forte"},
        headers=hdr_p,
    )
    assert r2.status_code == 201

    # RBAC strict : autre producteur bloqué
    assert client.get(f"/api/v1/plots/{plot['id']}/rainfall-summary", headers=hdr_p2).status_code == 403

    # Cumuls exacts (7j = 18.5 mm, 30j = 50.5 mm) et séparation explicite pluie mesurée vs prévue
    summ = client.get(f"/api/v1/plots/{plot['id']}/rainfall-summary", headers=hdr_p)
    assert summ.status_code == 200
    data = summ.json()
    assert data["cumulative_7d_mm"] == 18.5
    assert data["cumulative_30d_mm"] == 50.5
    assert data["data_kind"] == "pluie_mesuree_parcelle"

    # Valeur aberrante (> 500 mm) rejetée
    bad = client.post(
        f"/api/v1/plots/{plot['id']}/rainfall-logs",
        json={"recorded_date": today.isoformat(), "measurement_source": "pluviometre_parcelle", "rainfall_mm": 999.0},
        headers=hdr_p,
    )
    assert bad.status_code == 422

    # Guides prévention Maïs & Arachide accessibles et sans prescription chimique
    g_mais = client.get("/api/v1/prevention/guides?crop=mais", headers=hdr_p).json()
    assert len(g_mais["items"]) == 1
    assert g_mais["items"][0]["crop_name"] == "Maïs"
    assert "aucune prescription automatique" in g_mais["safety_policy"].lower()

    g_ara = client.get("/api/v1/prevention/guides?crop=arachide", headers=hdr_p).json()
    assert len(g_ara["items"]) == 1
    assert g_ara["items"][0]["crop_name"] == "Arachide"

    # Nouvelles localités agricoles du Sud Tchad (Moundou, Doba, Pala, Bongor, Koumra) disponibles
    locs = client.get("/api/v1/weather/localities", headers=hdr_p).json()
    codes = {l["code"] for l in locs}
    assert {"TD-NDJ", "TD-MND", "TD-SRH", "TD-DOB", "TD-PAL", "TD-BNG", "TD-KMR"}.issubset(codes)

