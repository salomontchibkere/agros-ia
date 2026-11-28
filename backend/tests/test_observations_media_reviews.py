"""Tests EXG-OBS-01, EXG-OBS-02, EXG-SEC-01 : Constat != Diagnostic, strip EXIF GPS, rejet faux MIME, URL signée, revue agronome."""
from __future__ import annotations

import io
from PIL import Image

from tests.conftest import create_user_and_headers


def _make_jpeg_with_exif_gps() -> bytes:
    img = Image.new("RGB", (400, 300), color=(40, 120, 45))
    exif = img.getexif()
    # Tag 271 (Make) et 34853 (GPSInfo) simulés dans EXIF
    exif[271] = "TestPhoneTchad"
    exif[272] = "ModelX"
    buf = io.BytesIO()
    img.save(buf, format="JPEG", exif=exif.tobytes())
    return buf.getvalue()


def test_observation_media_exif_stripping_and_agronomist_review(client, db_session, test_env):
    _pid, hdr_p = create_user_and_headers(
        client, db_session, full_name="Maraicher 1", email="mar1@td.test", role="producteur", photo_consent=False
    )
    _aid, hdr_agro = create_user_and_headers(
        client, db_session, full_name="Dr Agronome", email="agro@td.test", role="agronome"
    )

    farm = client.post("/api/v1/farms", json={"name": "Ferme Maraichage", "region": "N'Djamena"}, headers=hdr_p).json()
    plot = client.post(f"/api/v1/farms/{farm['id']}/plots", json={"name": "Planche 1", "area_value": 200, "area_unit": "m2"}, headers=hdr_p).json()
    camp = client.post(f"/api/v1/plots/{plot['id']}/campaigns", json={"crop_name": "Tomate", "start_date_precision": "unknown"}, headers=hdr_p).json()

    # Constat sans obligation de maladie + IA désactivée en MVP v1
    obs_resp = client.post(
        f"/api/v1/campaigns/{camp['id']}/observations",
        json={
            "observed_at": "2026-11-20",
            "plant_part": "feuille",
            "symptoms": ["jaunissement", "enroulement"],
            "description": "Feuilles jaunies sur quelques plants",
            "extent": "quelques_plants",
            "evolution": "aggravation",
            "shared_for_review": True,
        },
        headers=hdr_p,
    )
    assert obs_resp.status_code == 201
    obs = obs_resp.json()
    assert obs["provenance"] == "CONSTAT_UTILISATEUR"
    assert obs["ai_preanalysis"]["enabled"] is False
    assert "ne constitue pas un diagnostic" in obs["safety_notice"]

    # Upload refusé tant que consentement photo_storage non donné
    raw_jpg = _make_jpeg_with_exif_gps()
    no_consent = client.post(
        f"/api/v1/observations/{obs['id']}/media",
        files={"file": ("leaf.jpg", raw_jpg, "image/jpeg")},
        headers=hdr_p,
    )
    assert no_consent.status_code == 403

    # Activation consentement photo_storage
    assert client.post("/api/v1/me/consents", json={"consent_type": "photo_storage", "granted": True}, headers=hdr_p).status_code == 201

    # Fichier malveillant déguisé en .jpg rejeté (415)
    malicious = client.post(
        f"/api/v1/observations/{obs['id']}/media",
        files={"file": ("exploit.jpg", b"#!/bin/sh\necho hacked", "image/jpeg")},
        headers=hdr_p,
    )
    assert malicious.status_code == 415

    # Upload JPEG valide avec EXIF -> accepté, EXIF 100 % supprimé !
    ok_media = client.post(
        f"/api/v1/observations/{obs['id']}/media",
        files={"file": ("leaf.jpg", raw_jpg, "image/jpeg")},
        headers=hdr_p,
    )
    assert ok_media.status_code == 201, ok_media.text
    media_id = ok_media.json()["id"]
    assert ok_media.json()["exif_stripped"] is True

    # URL signée temporaire fonctionne ; signature altérée refusée (403)
    signed = client.get(f"/api/v1/media/{media_id}/signed-url", headers=hdr_p)
    assert signed.status_code == 200
    dl_url = signed.json()["url"]
    dl_resp = client.get(dl_url)
    assert dl_resp.status_code == 200

    # Vérifie que l'image téléchargée ne contient AUCUN tag EXIF
    with Image.open(io.BytesIO(dl_resp.content)) as clean_img:
        assert len(clean_img.getexif()) == 0

    tampered = client.get(dl_url + "bad")
    assert tampered.status_code == 403

    # Agronome voit l'observation dans sa file et publie une revue signée séparée
    queue = client.get("/api/v1/reviews/queue", headers=hdr_agro).json()
    assert any(o["id"] == obs["id"] for o in queue)

    rev = client.post(
        f"/api/v1/observations/{obs['id']}/reviews",
        json={
            "organization": "Conseil Agronomique Tchad (Test)",
            "differential_hypotheses": [
                {"category": "stress_hydrique", "label": "Stress hydrique localisé", "rationale": "Enroulement foliaire fréquent en chaleur"},
                {"category": "ravageur", "label": "Piqueurs-suceurs possibles", "rationale": "À vérifier sous la face inférieure des feuilles"},
            ],
            "missing_data": "Fréquence d'arrosage et photo du dessous des feuilles manquantes.",
            "uncertainty_level": "elevee",
            "prudent_guidance": "Vérifier humidité du sol et observer sous les feuilles tôt le matin avant toute intervention.",
            "limits_statement": "Avis basé uniquement sur photo et déclaration ; ne remplace pas une visite au champ.",
        },
        headers=hdr_agro,
    )
    assert rev.status_code == 201

    detail = client.get(f"/api/v1/observations/{obs['id']}", headers=hdr_p).json()
    assert len(detail["agronomist_reviews"]) == 1
    assert detail["provenance"] == "CONSTAT_UTILISATEUR"

    # Suppression média supprime original + miniature du stockage privé
    del_resp = client.delete(f"/api/v1/media/{media_id}", headers=hdr_p)
    assert del_resp.status_code == 204
    assert list((test_env["media_dir"] / "originals").glob("*")) == []
    assert list((test_env["media_dir"] / "thumbs").glob("*")) == []

