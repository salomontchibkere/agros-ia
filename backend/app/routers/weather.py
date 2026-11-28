"""Endpoints Météo sourcée avec cache et transparence totale (Section 19)."""
from __future__ import annotations

from typing import Any, Dict, List

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.rbac import get_current_user
from app.models.entities import User
from app.services.weather_service import CHAD_LOCALITIES, get_weather_for_locality

router = APIRouter(tags=["weather"])


@router.get("/weather/localities")
def list_weather_localities(_user: User = Depends(get_current_user)) -> List[Dict[str, str]]:
    return [{"code": k, "name": v["name"]} for k, v in CHAD_LOCALITIES.items()]


@router.get("/weather")
def read_weather(
    locality_code: str = Query(default="TD-NDJ"),
    _user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    res = get_weather_for_locality(db, locality_code)
    if res.get("status") == "unknown_locality":
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=res)
    return res


@router.get("/public/weather")
def read_public_weather(
    locality_code: str = Query(default="TD-NDJ"),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    """Prévisions météo régionales publiques (chefs-lieux Tchad uniquement, aucune donnée privée)."""
    res = get_weather_for_locality(db, locality_code)
    if res.get("status") == "unknown_locality":
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=res)
    return res

