"""Tests EXG-SYNC-01 & Annexe 6 : Protocole complet hors ligne, idempotence UUID et conflits 409 sans écrasement."""
from __future__ import annotations

import uuid

from tests.conftest import create_user_and_headers


def test_offline_sync_annexe6_idempotency_and_conflict_no_silent_overwrite(client, db_session):
    _uid, hdr = create_user_and_headers(client, db_session, full_name="Producteur Sync", email="sync@td.test")

    # 1. Création initiale en ligne (exploitation + parcelle + campagne)
    farm = client.post("/api/v1/farms", json={"name": "Ferme Sync", "region": "Guéra"}, headers=hdr).json()
    plot = client.post(
        f"/api/v1/farms/{farm['id']}/plots",
        json={"name": "Parcelle Berbere", "area_value": 2.0, "area_unit": "ha"},
        headers=hdr,
    ).json()
    camp = client.post(
        f"/api/v1/plots/{plot['id']}/campaigns",
        json={"crop_name": "Sorgho Berbere", "start_date_precision": "approximate", "start_date_label": "Septembre"},
        headers=hdr,
    ).json()

    # 2. Enregistrement hors ligne de 2 événements + 1 observation (simulés par /sync/push)
    op_evt_1 = str(uuid.uuid4())
    op_evt_2 = str(uuid.uuid4())
    op_obs_1 = str(uuid.uuid4())
    batch = {
        "operations": [
            {
                "client_operation_id": op_evt_1,
                "entity_type": "event",
                "action": "create",
                "parent_id": camp["id"],
                "payload": {"event_type": "semis", "event_date": "2026-09-18", "notes": "Hors ligne 1"},
            },
            {
                "client_operation_id": op_evt_2,
                "entity_type": "event",
                "action": "create",
                "parent_id": camp["id"],
                "payload": {"event_type": "desherbage", "event_date": "2026-10-05", "notes": "Hors ligne 2"},
            },
            {
                "client_operation_id": op_obs_1,
                "entity_type": "observation",
                "action": "create",
                "parent_id": camp["id"],
                "payload": {"observed_at": "2026-10-12", "plant_part": "feuille", "symptoms": ["taches"], "description": "Constat hors ligne"},
            },
        ]
    }
    push_1 = client.post("/api/v1/sync/push", json=batch, headers=hdr)
    assert push_1.status_code == 200
    assert all(r["status"] == "applied" for r in push_1.json()["results"])

    # 3. Rejeu réseau du MÊME lot (simulant coupure avant accusé de réception) -> status="duplicate", ZÉRO doublon !
    push_replay = client.post("/api/v1/sync/push", json=batch, headers=hdr)
    assert push_replay.status_code == 200
    assert all(r["status"] == "duplicate" for r in push_replay.json()["results"])
    events_in_db = client.get(f"/api/v1/campaigns/{camp['id']}/events", headers=hdr).json()
    assert len(events_in_db) == 2

    # 4. Simulation conflit de modification concurrente (serveur passe à version=2 ; client hors ligne pousse base_version=1)
    srv_upd = client.patch(
        f"/api/v1/plots/{plot['id']}",
        json={"base_version": 1, "area_value": 2.4, "area_unit": "ha", "area_change_reason": "Modification serveur"},
        headers=hdr,
    )
    assert srv_upd.status_code == 200
    assert srv_upd.json()["version"] == 2

    conflict_op_id = str(uuid.uuid4())
    conflict_push = client.post(
        "/api/v1/sync/push",
        json={
            "operations": [
                {
                    "client_operation_id": conflict_op_id,
                    "entity_type": "plot",
                    "action": "update",
                    "entity_id": plot["id"],
                    "base_version": 1,
                    "payload": {"area_value": 1.8, "area_unit": "ha"},
                }
            ]
        },
        headers=hdr,
    )
    assert conflict_push.status_code == 200
    res = conflict_push.json()["results"][0]
    assert res["status"] == "conflict"
    assert res["http_status"] == 409
    assert res["server_version"] == 2
    assert res["server_state"]["area_value"] == "2.400"

    # Vérifie que la donnée serveur (2.4 ha) n'a PAS été écrasée silencieusement
    pull = client.get("/api/v1/sync/pull", headers=hdr).json()
    pulled_plot = next(p for p in pull["plots"] if p["id"] == plot["id"])
    assert pulled_plot["area_value"] == "2.400"
    assert pulled_plot["version"] == 2

