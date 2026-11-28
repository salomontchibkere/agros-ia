"""Service météo sourcée avec cache BDD, fuseau Africa/Ndjamena et état indisponible honnête (Section 19)."""
from __future__ import annotations

from datetime import timedelta, timezone
from typing import Any, Callable, Dict, Optional

import httpx
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import utcnow
from app.models.entities import WeatherCache

# Catalogue étendu de localités agricoles Tchad (bassins maïs, arachide, sorgho, mil et maraîchage — coordonnées chef-lieu)
CHAD_LOCALITIES: Dict[str, Dict[str, Any]] = {
    "TD-NDJ": {"name": "N'Djamena (Chari-Baguirmi)", "lat": 12.1348, "lon": 15.0557},
    "TD-MND": {"name": "Moundou (Logone Occidental)", "lat": 8.5667, "lon": 16.0833},
    "TD-SRH": {"name": "Sarh (Moyen-Chari)", "lat": 9.1429, "lon": 18.3923},
    "TD-DOB": {"name": "Doba (Logone Oriental)", "lat": 8.6500, "lon": 16.8500},
    "TD-PAL": {"name": "Pala (Mayo-Kebbi Ouest)", "lat": 9.3642, "lon": 14.9046},
    "TD-BNG": {"name": "Bongor (Mayo-Kebbi Est)", "lat": 10.2806, "lon": 15.3722},
    "TD-KMR": {"name": "Koumra (Mandoul)", "lat": 8.9126, "lon": 17.5539},
    "TD-ABE": {"name": "Abéché (Ouaddaï)", "lat": 13.8292, "lon": 20.8324},
    "TD-BOL": {"name": "Bol (Lac)", "lat": 13.4586, "lon": 14.7147},
    "TD-MGO": {"name": "Mongo (Guéra)", "lat": 12.1844, "lon": 18.6930},
}


def _default_open_meteo_fetcher(lat: float, lon: float) -> Dict[str, Any]:
    url = "https://api.open-meteo.com/v1/forecast"
    params = {
        "latitude": lat,
        "longitude": lon,
        "daily": "temperature_2m_max,temperature_2m_min,precipitation_sum,precipitation_probability_max,wind_speed_10m_max,relative_humidity_2m_mean",
        "timezone": "Africa/Ndjamena",
        "forecast_days": 5,
    }
    with httpx.Client(timeout=8.0) as client:
        resp = client.get(url, params=params)
        resp.raise_for_status()
        return resp.json()


def get_weather_for_locality(
    db: Session,
    locality_code: str,
    fetcher: Optional[Callable[[float, float], Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    settings = get_settings()
    code = locality_code.upper()
    if code not in CHAD_LOCALITIES:
        return {
            "status": "unknown_locality",
            "locality_code": code,
            "supported_localities": [
                {"code": k, "name": v["name"]} for k, v in CHAD_LOCALITIES.items()
            ],
            "message": "Localité non configurée pour le Tchad.",
        }

    loc = CHAD_LOCALITIES[code]
    now = utcnow()
    source_name = "Open-Meteo (modèles globaux — licence CC-BY 4.0 non-commercial / plan commercial requis en prod)"
    resolution_note = "Modèle météorologique global interpolé au chef-lieu ; ne constitue pas une mesure exacte à la parcelle."

    cached = (
        db.query(WeatherCache)
        .filter(
            WeatherCache.locality_code == code,
            WeatherCache.data_kind == "forecast",
        )
        .first()
    )

    if cached:
        expires_at = cached.expires_at
        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=timezone.utc)
        if expires_at > now:
            return _format_weather_response(cached, is_stale=False, stale_warning=None)

    fetch_fn = fetcher or _default_open_meteo_fetcher
    try:
        raw = fetch_fn(loc["lat"], loc["lon"])
        daily = raw.get("daily", {})
        days = []
        dates = daily.get("time", [])
        tmax = daily.get("temperature_2m_max", [])
        tmin = daily.get("temperature_2m_min", [])
        precip = daily.get("precipitation_sum", [])
        prob = daily.get("precipitation_probability_max", [])
        wind = daily.get("wind_speed_10m_max", [])
        hum = daily.get("relative_humidity_2m_mean", [])
        for i, d in enumerate(dates):
            t_max = tmax[i] if i < len(tmax) else None
            p_mm = precip[i] if i < len(precip) else None
            w_kmh = wind[i] if i < len(wind) else None
            # Indicateur de vigilance environnementale objectif basé uniquement sur les valeurs prévues
            risk_level = "faible"
            if (t_max is not None and t_max >= 41) or (p_mm is not None and p_mm >= 40) or (w_kmh is not None and w_kmh >= 45):
                risk_level = "eleve"
            elif (t_max is not None and t_max >= 38) or (p_mm is not None and p_mm >= 15) or (w_kmh is not None and w_kmh >= 30):
                risk_level = "modere"
            days.append(
                {
                    "date": d,
                    "temp_max_c": t_max,
                    "temp_min_c": tmin[i] if i < len(tmin) else None,
                    "precipitation_mm_forecast": p_mm,
                    "precipitation_prob_pct": prob[i] if i < len(prob) else None,
                    "wind_max_kmh": w_kmh,
                    "humidity_mean_pct": hum[i] if i < len(hum) else None,
                    "environmental_risk": risk_level,
                }
            )
        payload = {"horizon_days": len(days), "daily_forecast": days}
        expires_at = now + timedelta(hours=settings.weather_cache_ttl_hours)

        if cached:
            cached.payload_json = payload
            cached.fetched_at = now
            cached.expires_at = expires_at
            cached.source_name = source_name
            cached.resolution_note = resolution_note
        else:
            cached = WeatherCache(
                country_code="TD",
                locality_code=code,
                locality_name=loc["name"],
                source_name=source_name,
                data_kind="forecast",
                resolution_note=resolution_note,
                fetched_at=now,
                expires_at=expires_at,
                payload_json=payload,
            )
            db.add(cached)
        db.commit()
        db.refresh(cached)
        return _format_weather_response(cached, is_stale=False, stale_warning=None)
    except Exception:
        # Jamais de valeur inventée si le fournisseur échoue : cache périmé signalé OU état indisponible.
        if cached:
            fetched_at = cached.fetched_at
            if fetched_at.tzinfo is None:
                fetched_at = fetched_at.replace(tzinfo=timezone.utc)
            age_hours = round((now - fetched_at).total_seconds() / 3600.0, 1)
            if age_hours <= settings.weather_stale_max_hours:
                return _format_weather_response(
                    cached,
                    is_stale=True,
                    stale_warning=(
                        f"Données en cache datant de {age_hours} h (fournisseur actuellement indisponible). "
                        "À interpréter avec prudence."
                    ),
                )
        return {
            "status": "unavailable",
            "locality_code": code,
            "locality_name": loc["name"],
            "timezone": "Africa/Ndjamena (UTC+1)",
            "data_kind": "forecast",
            "source_name": source_name,
            "is_stale": True,
            "message": "Prévisions météo actuellement indisponibles. Aucune valeur estimée ou inventée n'est affichée.",
            "daily_forecast": [],
        }


def _format_weather_response(cache: WeatherCache, is_stale: bool, stale_warning: Optional[str]) -> Dict[str, Any]:
    fetched_at = cache.fetched_at
    if fetched_at.tzinfo is None:
        fetched_at = fetched_at.replace(tzinfo=timezone.utc)
    return {
        "status": "stale_cache" if is_stale else "ok",
        "locality_code": cache.locality_code,
        "locality_name": cache.locality_name,
        "timezone": "Africa/Ndjamena (UTC+1)",
        "data_kind": cache.data_kind,
        "source_name": cache.source_name,
        "resolution_note": cache.resolution_note,
        "fetched_at_utc": fetched_at.isoformat(),
        "is_stale": is_stale,
        "stale_warning": stale_warning,
        "horizon_days": cache.payload_json.get("horizon_days", 0),
        "daily_forecast": cache.payload_json.get("daily_forecast", []),
    }

