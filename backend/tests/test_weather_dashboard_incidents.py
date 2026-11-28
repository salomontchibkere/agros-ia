"""Tests EXG-MET-01, EXG-DASH-01 & EXG-SEC-01 : Météo sourcée/périmée/indisponible, export CSV isolé et signalement."""
from __future__ import annotations

from datetime import timedelta

from app.core.security import utcnow
from app.models.entities import WeatherCache
from app.services.weather_service import get_weather_for_locality
from tests.conftest import create_user_and_headers


def test_weather_provenance_stale_and_unavailable_never_invents_values(db_session):
    def fake_ok(_lat: float, _lon: float):
        return {
            "daily": {
                "time": ["2026-11-26", "2026-11-27"],
                "temperature_2m_max": [36.5, 37.0],
                "temperature_2m_min": [21.0, 20.5],
                "precipitation_sum": [0.0, 0.2],
                "precipitation_probability_max": [5, 10],
            }
        }

    def fake_fail(_lat: float, _lon: float):
        raise RuntimeError("Réseau indisponible")

    # 1. Sans cache et fournisseur HS -> état unavailable, ZÉRO valeur inventée
    unavail = get_weather_for_locality(db_session, "TD-MND", fetcher=fake_fail)
    assert unavail["status"] == "unavailable"
    assert unavail["daily_forecast"] == []
    assert unavail["timezone"] == "Africa/Ndjamena (UTC+1)"

    # 2. Appel fournisseur OK -> cache frais avec provenance et résolution
    fresh = get_weather_for_locality(db_session, "TD-NDJ", fetcher=fake_ok)
    assert fresh["status"] == "ok"
    assert fresh["is_stale"] is False
    assert "Open-Meteo" in fresh["source_name"]
    assert len(fresh["daily_forecast"]) == 2

    # 3. Expiration du cache + fournisseur HS -> renvoie stale_cache avec avertissement explicite
    row = db_session.query(WeatherCache).filter(WeatherCache.locality_code == "TD-NDJ").first()
    row.fetched_at = utcnow() - timedelta(hours=8)
    row.expires_at = utcnow() - timedelta(hours=5)
    db_session.commit()

    stale = get_weather_for_locality(db_session, "TD-NDJ", fetcher=fake_fail)
    assert stale["status"] == "stale_cache"
    assert stale["is_stale"] is True
    assert "8.0 h" in stale["stale_warning"] or "cache" in stale["stale_warning"]


def test_dashboard_isolated_csv_export_and_incident_reporting(client, db_session):
    _uid_a, hdr_a = create_user_and_headers(client, db_session, full_name="Prod A", email="expa@td.test")
    _uid_b, hdr_b = create_user_and_headers(client, db_session, full_name="Prod B", email="expb@td.test")

    farm = client.post("/api/v1/farms", json={"name": "Ferme Export", "region": "Logone Occidental"}, headers=hdr_a).json()
    plot = client.post(f"/api/v1/farms/{farm['id']}/plots", json={"name": "Parcelle Mais", "area_value": 1.2, "area_unit": "ha"}, headers=hdr_a).json()
    camp = client.post(f"/api/v1/plots/{plot['id']}/campaigns", json={"crop_name": "Maïs", "start_date_precision": "unknown"}, headers=hdr_a).json()
    client.post(
        f"/api/v1/campaigns/{camp['id']}/events",
        json={"event_type": "recolte", "event_date": "2026-10-20", "quantity": 450, "quantity_unit": "kg"},
        headers=hdr_a,
    )

    dash = client.get("/api/v1/dashboard", headers=hdr_a)
    assert dash.status_code == 200
    assert dash.json()["metrics"]["plots_count"] == 1
    assert dash.json()["metrics"]["events_count"] == 1

    # Export CSV autorisé pour A, strictement interdit (403) pour B
    csv_a = client.get(f"/api/v1/plots/{plot['id']}/export?format=csv", headers=hdr_a)
    assert csv_a.status_code == 200
    assert "Parcelle Mais" in csv_a.text
    assert "450.000" in csv_a.text
    assert client.get(f"/api/v1/plots/{plot['id']}/export?format=csv", headers=hdr_b).status_code == 403

    # Signalement sécurité agronomique (Section 16 & 70)
    inc = client.post(
        "/api/v1/incidents",
        json={
            "category": "agronomic_safety",
            "severity": "high",
            "description": "Un conseil semble inadapté à la culture locale en saison sèche.",
        },
        headers=hdr_a,
    )
    assert inc.status_code == 201
    assert inc.json()["status"] == "open"

