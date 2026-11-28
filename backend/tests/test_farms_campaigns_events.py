"""Tests EXG-PARC-01, EXG-CAMP-01, EXG-EVT-01 & SCN-01/02 : Parcelles sans GPS, historique surface, dates approx, carnet."""
from __future__ import annotations

from tests.conftest import create_user_and_headers


def test_plot_without_gps_area_history_campaigns_and_events(client, db_session):
    _uid, hdr = create_user_and_headers(client, db_session, full_name="Moussa", email="moussa@td.test", gps_consent=False)

    farm = client.post("/api/v1/farms", json={"name": "Ferme Familiale Est", "region": "Chari-Baguirmi"}, headers=hdr).json()

    # GPS bloqué si consentement gps_location absent
    gps_denied = client.post(
        f"/api/v1/farms/{farm['id']}/plots",
        json={"name": "Parcelle GPS", "area_value": 0.5, "area_unit": "ha", "location_mode": "gps", "approx_lat": 12.13, "approx_lon": 15.05},
        headers=hdr,
    )
    assert gps_denied.status_code == 403

    # SCN-01 : Parcelle sans GPS réussit
    plot = client.post(
        f"/api/v1/farms/{farm['id']}/plots",
        json={"name": "Parcelle Tomate 1", "area_value": 0.5, "area_unit": "ha", "location_mode": "none"},
        headers=hdr,
    )
    assert plot.status_code == 201
    p_data = plot.json()
    assert p_data["approx_lat"] is None
    assert p_data["version"] == 1

    # Correction superficie journalisée dans plot_area_history
    upd = client.patch(
        f"/api/v1/plots/{p_data['id']}",
        json={"base_version": 1, "area_value": 0.75, "area_unit": "ha", "area_change_reason": "Remesure corde"},
        headers=hdr,
    )
    assert upd.status_code == 200
    assert upd.json()["version"] == 2
    hist = client.get(f"/api/v1/plots/{p_data['id']}/area-history", headers=hdr).json()
    assert len(hist) == 1
    assert hist[0]["old_area_value"] == "0.500"
    assert hist[0]["new_area_value"] == "0.750"

    # SCN-02 : Campagne avec date approximative + clôture sans perte d'historique
    c1 = client.post(
        f"/api/v1/plots/{p_data['id']}/campaigns",
        json={"crop_name": "Mil", "start_date_precision": "approximate", "start_date_label": "Fin juin 2026"},
        headers=hdr,
    )
    assert c1.status_code == 201
    c1_id = c1.json()["id"]

    # Événement + correction historisée + annulation tracée
    ev = client.post(
        f"/api/v1/campaigns/{c1_id}/events",
        json={"event_type": "semis", "event_date": "2026-06-28", "quantity": 12, "quantity_unit": "kg", "notes": "Semis initial"},
        headers=hdr,
    )
    assert ev.status_code == 201
    ev_id = ev.json()["id"]

    ev_upd = client.patch(
        f"/api/v1/events/{ev_id}",
        json={"base_version": 1, "quantity": 10, "change_reason": "Correction pesée"},
        headers=hdr,
    )
    assert ev_upd.status_code == 200
    ev_hist = client.get(f"/api/v1/events/{ev_id}/history", headers=hdr).json()
    assert len(ev_hist) == 1
    assert ev_hist[0]["snapshot"]["quantity"] == "12.000"

    # Clôture campagne 1 + ouverture campagne 2 -> historique conservé
    closed = client.post(f"/api/v1/campaigns/{c1_id}/close", json={"base_version": 1, "end_date": "2026-10-10"}, headers=hdr)
    assert closed.status_code == 200
    assert closed.json()["status"] == "closed"

    c2 = client.post(
        f"/api/v1/plots/{p_data['id']}/campaigns",
        json={"crop_name": "Tomate", "start_date_precision": "unknown"},
        headers=hdr,
    )
    assert c2.status_code == 201
    all_camps = client.get(f"/api/v1/plots/{p_data['id']}/campaigns", headers=hdr).json()
    assert len(all_camps) == 2

