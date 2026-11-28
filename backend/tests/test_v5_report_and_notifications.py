"""Tests v5.0 : Dossier complet imprimable de parcelle (isolé RBAC), notification auto sur revue agronome et sync hors ligne des tâches."""
from __future__ import annotations

import uuid
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from tests.conftest import create_user_and_headers


def test_plot_report_auto_review_notification_and_offline_task_sync(client: TestClient, db_session: Session) -> None:
    _p1_id, hdr1 = create_user_and_headers(client, db_session, full_name="Producteur 1", email="prod1_v5@td.test", role="producteur")
    _p2_id, hdr2 = create_user_and_headers(client, db_session, full_name="Producteur 2", email="prod2_v5@td.test", role="producteur")
    _agro_id, hdr_agro = create_user_and_headers(client, db_session, full_name="Agronome V5", email="agro_v5@td.test", role="agronome")

    farm = client.post("/api/v1/farms", json={"name": "Ferme Mandoul", "region": "Mandoul"}, headers=hdr1).json()
    plot = client.post(
        f"/api/v1/farms/{farm['id']}/plots",
        json={"name": "Parcelle Arachide Est", "area_value": 2.0, "area_unit": "ha", "location_mode": "none"},
        headers=hdr1,
    ).json()
    camp = client.post(
        f"/api/v1/plots/{plot['id']}/campaigns",
        json={"crop_name": "Arachide", "start_date": "2026-06-20", "start_date_precision": "exact"},
        headers=hdr1,
    ).json()
    obs = client.post(
        f"/api/v1/campaigns/{camp['id']}/observations",
        json={
            "observed_at": "2026-07-15",
            "plant_part": "feuille",
            "symptoms": ["taches_brunes"],
            "description": "Taches sur feuilles basses",
            "extent": "une_zone",
            "evolution": "aggravation",
            "shared_for_review": True,
        },
        headers=hdr1,
    ).json()

    # 1. Agronome publie une revue signée -> notification auto créée pour le producteur
    rev = client.post(
        f"/api/v1/observations/{obs['id']}/reviews",
        json={
            "organization": "Réseau Agronome Tchad",
            "differential_hypotheses": [
                {"category": "maladie", "label": "Piste taches foliaires", "rationale": "Taches rondes sur feuilles basses"},
                {"category": "carence", "label": "Carence secondaire", "rationale": "À confirmer par analyse sol"},
            ],
            "missing_data": "Photo de la face inférieure",
            "uncertainty_level": "moderee",
            "prudent_guidance": "Éviter l'humidité stagnante et programmer un contrôle au champ.",
            "limits_statement": "Avis établi à distance, ne remplace pas une inspection au champ.",
        },
        headers=hdr_agro,
    )
    assert rev.status_code == 201, rev.text

    notifs = client.get("/api/v1/notifications", headers=hdr1).json()
    assert any(n["kind"] == "revue_agronome" for n in notifs)

    # 2. Sync hors ligne d'une tâche agricole + mesure sol complète (MO + NPK)
    op_task = str(uuid.uuid4())
    op_soil = str(uuid.uuid4())
    sync_res = client.post(
        "/api/v1/sync/push",
        json={
            "operations": [
                {
                    "client_operation_id": op_task,
                    "entity_type": "task",
                    "action": "create",
                    "parent_id": farm["id"],
                    "payload": {
                        "title": "Sarclage arachide",
                        "due_date": "2026-07-20",
                        "priority": "high",
                    },
                },
                {
                    "client_operation_id": op_soil,
                    "entity_type": "soil",
                    "action": "create",
                    "parent_id": plot["id"],
                    "payload": {
                        "measured_at": "2026-07-14",
                        "source_type": "laboratoire",
                        "method_note": "Labo Sol Tchad",
                        "ph_value": 6.4,
                        "organic_matter_pct": 1.8,
                        "nutrients_json": {"N": 35, "P": 18, "K": 110},
                        "texture": "Sablo-limoneux",
                    },
                },
            ]
        },
        headers=hdr1,
    )
    assert sync_res.status_code == 200, sync_res.text
    assert all(r["status"] == "applied" for r in sync_res.json()["results"])

    # 3. Rapport complet imprimable de parcelle accessible au propriétaire, interdit (403) à un autre producteur
    r_forbidden = client.get(f"/api/v1/plots/{plot['id']}/report", headers=hdr2)
    assert r_forbidden.status_code == 403

    r_ok = client.get(f"/api/v1/plots/{plot['id']}/report", headers=hdr1)
    assert r_ok.status_code == 200, r_ok.text
    rep = r_ok.json()
    assert rep["plot"]["name"] == "Parcelle Arachide Est"
    assert len(rep["agronomist_reviews"]) == 1
    assert len(rep["soil_measurements"]) == 1
    assert rep["soil_measurements"][0]["organic_matter_pct"] == "1.80"
    assert rep["soil_measurements"][0]["nutrients_json"]["N"] == 35

    # 4. Guides de prévention publics accessibles sans compte (mode découverte libre)
    r_pub = client.get("/api/v1/public/prevention/guides?crop=mais")
    assert r_pub.status_code == 200
    assert len(r_pub.json()["items"]) == 1

