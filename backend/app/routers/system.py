"""Endpoints système : santé et configuration pays Tchad (Sections 04 & 28)."""
from __future__ import annotations

from typing import Any, Dict

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.models.entities import CountryConfig

router = APIRouter(tags=["system"])


def ensure_default_country(db: Session) -> CountryConfig:
    td = db.get(CountryConfig, "TD")
    if not td:
        td = CountryConfig(
            code="TD",
            name="Tchad",
            timezone="Africa/Ndjamena",
            default_lang="fr",
            allowed_units=["ha", "m2", "are"],
            regions=[
                "N'Djamena",
                "Chari-Baguirmi",
                "Hadjer-Lamis",
                "Lac",
                "Kanem",
                "Guéra",
                "Ouaddaï",
                "Logone Occidental",
                "Logone Oriental",
                "Moyen-Chari",
                "Mandoul",
                "Tandjilé",
                "Mayo-Kebbi Est",
                "Mayo-Kebbi Ouest",
                "Salamat",
                "Batha",
                "Autre (Tchad)",
            ],
            is_active=True,
        )
        db.add(td)
        db.commit()
        db.refresh(td)
    return td


@router.get("/health")
def health_check(db: Session = Depends(get_db)) -> Dict[str, Any]:
    settings = get_settings()
    try:
        db.execute(text("SELECT 1"))
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Base de données indisponible.",
        )
    return {
        "status": "ok",
        "database": "ok",
        "default_country_code": settings.default_country_code,
        "default_timezone": settings.default_timezone,
        "ai_preanalysis_enabled": settings.ai_preanalysis_enabled,
    }


@router.get("/ready")
def readiness_check(db: Session = Depends(get_db)) -> Dict[str, Any]:
    """Sonde readiness production : vérifie BDD, pays TD actif et stockage média accessible."""
    settings = get_settings()
    try:
        db.execute(text("SELECT 1"))
        td = db.get(CountryConfig, "TD")
        if not td or not td.is_active:
            raise RuntimeError("Configuration pays TD inactive.")
        media_root = settings.media_root_path
        media_root.mkdir(parents=True, exist_ok=True)
        probe = media_root / ".ready_probe"
        probe.write_text("ok", encoding="utf-8")
        probe.unlink(missing_ok=True)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Service non prêt : {type(exc).__name__}",
        )
    return {"status": "ready", "database": "ok", "media_storage": "ok", "country_td": "active"}


@router.get("/config/countries/{country_code}")
def get_country_config(country_code: str, db: Session = Depends(get_db)) -> Dict[str, Any]:
    ensure_default_country(db)
    code = country_code.upper()
    cfg = db.get(CountryConfig, code)
    if not cfg or not cfg.is_active:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Le pays '{code}' n'est pas encore activé (extension soumise à validation locale préalable).",
        )
    return {
        "code": cfg.code,
        "name": cfg.name,
        "timezone": cfg.timezone,
        "default_lang": cfg.default_lang,
        "allowed_units": cfg.allowed_units,
        "regions": cfg.regions,
        "is_active": cfg.is_active,
        "ai_preanalysis_enabled": get_settings().ai_preanalysis_enabled,
    }

