"""Tests v2.0 : Sols/Eau/Irrigation, Bibliothèque éditoriale, Visites, Télé-conseil, Carte privée & Pré-analyse IA prudente."""
from __future__ import annotations

import io
from PIL import Image

from tests.conftest import create_user_and_headers


def _make_solid_dark_jpeg() -> bytes:
    img = Image.new("RGB", (300, 300), color=(5, 5, 5))
    buf = io.BytesIO()
    img.save(buf, format="JPEG")
    return buf.getvalue()


def _make_plant_like_jpeg() -> bytes:
    img = Image.new("RGB", (400, 300), color=(55, 145, 50))
    # Ajoute du contraste réel (nervures/motif) pour passer le contrôle netteté/contraste
    px = img.load()
    for y in range(0, 300, 6):
        for x in range(400):
            px[x, y] = (140, 195, 70)
    buf = io.BytesIO()
    img.save(buf, format="JPEG")
    return buf.getvalue()


def test_soil_water_knowledge_visits_teleconsult_map_and_safe_ai(client, db_session):
    prod_id, hdr_p = create_user_and_headers(client, db_session, full_name="Prod V2", email="prodv2@td.test", role="producteur", photo_consent=True, gps_consent=True)
    _prod2_id, hdr_p2 = create_user_and_headers(client, db_session, full_name="Autre Prod", email="prod2@td.test", role="producteur")
    agent_id, hdr_agent = create_user_and_headers(client, db_session, full_name="Agent V2", email="agentv2@td.test", role="agent")
    _agro_id, hdr_agro = create_user_and_headers(client, db_session, full_name="Agro V2", email="agrov2@td.test", role="agronome")
    _coop_u, hdr_coop = create_user_and_headers(client, db_session, full_name="Coop V2", email="coopv2@td.test", role="coop_admin")

    # Exploitation + parcelle avec GPS consenti + campagne + observation partagée
    farm = client.post("/api/v1/farms", json={"name": "Ferme V2", "region": "Chari-Baguirmi"}, headers=hdr_p).json()
    plot = client.post(
        f"/api/v1/farms/{farm['id']}/plots",
        json={"name": "Parcelle V2", "area_value": 1.0, "area_unit": "ha", "location_mode": "gps", "approx_lat": 12.134, "approx_lon": 15.055},
        headers=hdr_p,
    ).json()
    camp = client.post(f"/api/v1/plots/{plot['id']}/campaigns", json={"crop_name": "Tomate", "start_date_precision": "unknown"}, headers=hdr_p).json()
    obs = client.post(
        f"/api/v1/campaigns/{camp['id']}/observations",
        json={"observed_at": "2026-11-26", "plant_part": "feuille", "symptoms": ["enroulement"], "shared_for_review": True},
        headers=hdr_p,
    ).json()

    # 1. Sols & Irrigation (Section 22) : pH > 14 rejeté ; mesure réelle avec source enregistrée
    bad_ph = client.post(
        f"/api/v1/plots/{plot['id']}/soil-measurements",
        json={"measured_at": "2026-11-20", "source_type": "laboratoire", "method_note": "Labo N'Djamena", "ph_value": 16.5},
        headers=hdr_p,
    )
    assert bad_ph.status_code == 422

    ok_soil = client.post(
        f"/api/v1/plots/{plot['id']}/soil-measurements",
        json={"measured_at": "2026-11-20", "source_type": "laboratoire", "method_note": "pH-mètre eau 1:2.5", "depth_cm": 20, "ph_value": 6.4, "texture": "Sablo-argileux"},
        headers=hdr_p,
    )
    assert ok_soil.status_code == 201
    assert client.get(f"/api/v1/plots/{plot['id']}/soil-measurements", headers=hdr_p2).status_code == 403

    ok_irr = client.post(
        f"/api/v1/plots/{plot['id']}/irrigation-logs",
        json={"logged_at": "2026-11-25", "water_source": "Forage", "method": "goutte_a_goutte", "duration_minutes": 40},
        headers=hdr_p,
    )
    assert ok_irr.status_code == 201

    # 2. Bibliothèque éditoriale (Sections 21, 67, 69) : brouillon invisible au producteur jusqu'à validation agronome
    draft = client.post(
        "/api/v1/knowledge",
        json={
            "zone_agroecologique": "Sahélienne",
            "crop_name": "Mil",
            "topic": "Semis",
            "title": "Fiche Mil test",
            "summary": "Résumé sourcé sur le mil en zone sahélienne.",
            "content_markdown": "Contenu détaillé de test pour la bibliothèque agricole.",
            "sources": "Source FAO / ITRAD (test)",
            "organization": "Org Agronome Test",
        },
        headers=hdr_agro,
    )
    assert draft.status_code == 201
    art_id = draft.json()["id"]
    assert client.get("/api/v1/knowledge", headers=hdr_p).json() == []

    pub = client.post(f"/api/v1/knowledge/{art_id}/publish", headers=hdr_agro)
    assert pub.status_code == 200
    assert len(client.get("/api/v1/knowledge?q=Mil", headers=hdr_p).json()) == 1

    ret = client.post(f"/api/v1/knowledge/{art_id}/retract", json={"reason": "Mise à jour saisonnière nécessaire"}, headers=hdr_agro)
    assert ret.status_code == 200
    assert client.get("/api/v1/knowledge", headers=hdr_p).json() == []

    # 3. Télé-conseil à distance + Notification automatique au producteur
    msg = client.post(
        f"/api/v1/observations/{obs['id']}/messages",
        json={"channel_mode": "distance", "message_type": "question", "body": "Pouvez-vous vérifier l'humidité du sol ?"},
        headers=hdr_agro,
    )
    assert msg.status_code == 201
    assert client.get(f"/api/v1/observations/{obs['id']}/messages", headers=hdr_p2).status_code == 403

    notifs = client.get("/api/v1/notifications", headers=hdr_p).json()
    assert len(notifs) >= 1
    assert client.post(f"/api/v1/notifications/{notifs[0]['id']}/read", headers=hdr_p).json()["is_read"] is True

    # 4. Visite présentielle planifiée par un agent mandaté
    client.post("/api/v1/mandates", json={"agent_user_id": agent_id, "farm_id": farm["id"], "can_write": True}, headers=hdr_p)
    visit = client.post(
        "/api/v1/visits",
        json={"farm_id": farm["id"], "plot_id": plot["id"], "scheduled_date": "2026-12-01", "visit_mode": "presentiel", "purpose": "Inspection feuilles sur place"},
        headers=hdr_agent,
    )
    assert visit.status_code == 201
    assert len(client.get("/api/v1/visits", headers=hdr_p).json()) == 1

    # 5. Cartographie privée (Section 23) : coop_admin ne voit JAMAIS les coordonnées GPS exactes
    coop = client.post("/api/v1/cooperatives", json={"name": "Coop Map", "region": "Chari-Baguirmi"}, headers=hdr_coop).json()
    client.post(f"/api/v1/cooperatives/{coop['id']}/members", json={"user_id": prod_id, "share_plots": True, "share_aggregates": True}, headers=hdr_coop)
    map_prod = client.get("/api/v1/map/plots", headers=hdr_p).json()
    map_coop = client.get("/api/v1/map/plots", headers=hdr_coop).json()
    assert map_prod["exact_coordinates_visible"] is True
    assert map_prod["items"][0]["approx_lat"] is not None
    assert map_coop["exact_coordinates_visible"] is False
    assert map_coop["items"][0]["approx_lat"] is None

    # 6. Pré-analyse IA expérimentale prudente (Sections 15-18) : rejette photo noire, puis s'abstient proprement sur photo nette
    client.post(f"/api/v1/observations/{obs['id']}/media", files={"file": ("dark.jpg", _make_solid_dark_jpeg(), "image/jpeg")}, headers=hdr_p)
    ai_dark = client.post(f"/api/v1/observations/{obs['id']}/preanalysis", headers=hdr_p).json()
    assert ai_dark["decision"] == "REJECT_IMAGE_QUALITY"
    assert ai_dark["abstention"] is True

    client.post(f"/api/v1/observations/{obs['id']}/media", files={"file": ("leaf.jpg", _make_plant_like_jpeg(), "image/jpeg")}, headers=hdr_p)
    ai_ok = client.post(f"/api/v1/observations/{obs['id']}/preanalysis", headers=hdr_p).json()
    assert ai_ok["decision"] == "ABSTAIN_NO_VALIDATED_TCHAD_MODEL"
    assert ai_ok["experimental"] is True
    assert ai_ok["calibrated_probability"] is False
    assert ai_ok["quality_checks"]["passed"] is True

