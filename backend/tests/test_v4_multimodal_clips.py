"""Tests v4.0 : clips vidéo/audio terrain (magic bytes, consentement, URL signée) et pré-analyse multimodale prudente."""
from __future__ import annotations

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from tests.conftest import create_user_and_headers


def test_video_audio_clips_and_multimodal_triage(client: TestClient, db_session: Session) -> None:
    _uid, hdr = create_user_and_headers(
        client,
        db_session,
        full_name="Moussa Terrain",
        email="prod_v4@tchad.td",
        role="producteur",
        photo_consent=False,
    )

    # Créer exploitation -> parcelle -> campagne Maïs -> observation
    farm = client.post("/api/v1/farms", json={"name": "Ferme Logone", "region": "Logone Occidental"}, headers=hdr).json()
    plot = client.post(
        f"/api/v1/farms/{farm['id']}/plots",
        json={"name": "Champ Maïs Nord", "area_value": 1.5, "area_unit": "ha", "location_mode": "none"},
        headers=hdr,
    ).json()
    camp = client.post(
        f"/api/v1/plots/{plot['id']}/campaigns",
        json={"crop_name": "Maïs", "start_date": "2026-06-15", "start_date_precision": "exact"},
        headers=hdr,
    ).json()
    obs = client.post(
        f"/api/v1/campaigns/{camp['id']}/observations",
        json={
            "observed_at": "2026-07-10",
            "plant_part": "feuille",
            "symptoms": ["trous_feuilles", "insectes_visibles"],
            "description": "Trous dans le cornet observés tôt le matin",
            "extent": "une_zone",
            "evolution": "aggravation",
            "shared_for_review": True,
        },
        headers=hdr,
    ).json()

    # 1. Refus sans consentement photo_storage
    fake_mp4 = b"\x00\x00\x00\x18ftypmp42\x00\x00\x00\x00mp42isom" + b"\x00" * 64
    r_no_consent = client.post(
        f"/api/v1/observations/{obs['id']}/clips",
        files={"file": ("champ.mp4", fake_mp4, "video/mp4")},
        data={"duration_seconds": "8"},
        headers=hdr,
    )
    assert r_no_consent.status_code == 403

    # Accorder le consentement photo_storage
    assert client.post("/api/v1/me/consents", json={"consent_type": "photo_storage", "granted": True}, headers=hdr).status_code == 201

    # 2. Refus d'un binaire invalide déguisé en .mp4 (magic bytes vérifiés)
    r_bad = client.post(
        f"/api/v1/observations/{obs['id']}/clips",
        files={"file": ("malicious.mp4", b"<html>not a video</html>", "video/mp4")},
        headers=hdr,
    )
    assert r_bad.status_code == 415

    # 3. Upload clip vidéo MP4 valide
    r_vid = client.post(
        f"/api/v1/observations/{obs['id']}/clips",
        files={"file": ("mais_cornet.mp4", fake_mp4, "video/mp4")},
        data={"duration_seconds": "8"},
        headers=hdr,
    )
    assert r_vid.status_code == 201, r_vid.text
    vid_data = r_vid.json()
    assert vid_data["media_kind"] == "video"
    assert vid_data["mime_type"] == "video/mp4"
    assert vid_data["duration_seconds"] == 8

    # 4. Upload note vocale OGG valide
    fake_ogg = b"OggS\x00\x02\x00\x00\x00\x00\x00\x00\x00\x00" + b"\x01" * 40
    r_aud = client.post(
        f"/api/v1/observations/{obs['id']}/clips",
        files={"file": ("note_vocale.ogg", fake_ogg, "audio/ogg")},
        data={"duration_seconds": "5"},
        headers=hdr,
    )
    assert r_aud.status_code == 201, r_aud.text
    assert r_aud.json()["media_kind"] == "audio"

    # 5. Liste et téléchargement par URL signée temporaire
    r_list = client.get(f"/api/v1/observations/{obs['id']}/clips", headers=hdr)
    assert r_list.status_code == 200
    assert len(r_list.json()) == 2

    signed = client.get(f"/api/v1/clips/{vid_data['id']}/signed-url", headers=hdr).json()
    assert signed["media_kind"] == "video"
    dl = client.get(signed["url"])
    assert dl.status_code == 200
    assert dl.content == fake_mp4

    # 6. Pré-analyse multimodale prudente : détecte les clips + pistes Maïs mais s'abstient strictement
    pre = client.post(f"/api/v1/observations/{obs['id']}/preanalysis", headers=hdr).json()
    assert pre["abstention"] is True
    assert pre["calibrated_probability"] is False
    assert pre["multimodal_inputs"]["video_clips_count"] == 1
    assert pre["multimodal_inputs"]["audio_clips_count"] == 1
    cats = [d["category"] for d in pre["differential_checklist"]]
    assert "ravageur_prioritaire_mais" in cats

    # 7. Suppression d'un clip
    r_del = client.delete(f"/api/v1/clips/{vid_data['id']}", headers=hdr)
    assert r_del.status_code == 204
    assert len(client.get(f"/api/v1/observations/{obs['id']}/clips", headers=hdr).json()) == 1
