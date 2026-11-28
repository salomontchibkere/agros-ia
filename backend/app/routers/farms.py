"""Endpoints Exploitations, Parcelles (GPS facultatif + historique surface) et Campagnes (Sections 11 & 12)."""
from __future__ import annotations

import uuid
from typing import List

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.rbac import (
    assert_campaign_access,
    assert_farm_access,
    assert_plot_access,
    get_current_user,
    has_active_consent,
)
from app.core.security import utcnow
from app.models.entities import (
    AgentMandate,
    Campaign,
    CoopMembership,
    Farm,
    Plot,
    PlotAreaHistory,
    User,
)
from app.schemas.api_schemas import (
    CampaignCloseRequest,
    CampaignCreate,
    CampaignOut,
    FarmCreate,
    FarmOut,
    FarmUpdate,
    PlotAreaHistoryOut,
    PlotCreate,
    PlotOut,
    PlotUpdate,
)

router = APIRouter(tags=["farms_plots_campaigns"])


@router.get("/farms", response_model=List[FarmOut])
def list_farms(
    include_archived: bool = Query(default=False),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> List[FarmOut]:
    q = db.query(Farm)
    if not include_archived:
        q = q.filter(Farm.archived_at.is_(None))

    if user.role == "producteur":
        q = q.filter(Farm.owner_user_id == user.id)
    elif user.role == "agent":
        mandate_farm_ids = [
            m.farm_id
            for m in db.query(AgentMandate)
            .filter(
                AgentMandate.agent_user_id == user.id,
                AgentMandate.status == "active",
                AgentMandate.revoked_at.is_(None),
            )
            .all()
        ]
        q = q.filter((Farm.owner_user_id == user.id) | (Farm.id.in_(mandate_farm_ids or ["__none__"])))
    elif user.role == "coop_admin":
        admin_coops = [
            m.cooperative_id
            for m in db.query(CoopMembership)
            .filter(
                CoopMembership.user_id == user.id,
                CoopMembership.member_role == "coop_admin",
                CoopMembership.status == "active",
            )
            .all()
        ]
        shared_owners = [
            m.user_id
            for m in db.query(CoopMembership)
            .filter(
                CoopMembership.cooperative_id.in_(admin_coops or ["__none__"]),
                CoopMembership.status == "active",
                CoopMembership.share_plots.is_(True),
            )
            .all()
        ]
        q = q.filter(Farm.owner_user_id.in_(shared_owners or ["__none__"]))
    else:
        return []

    return [FarmOut.model_validate(f) for f in q.order_by(Farm.created_at.desc()).all()]


@router.post("/farms", response_model=FarmOut, status_code=status.HTTP_201_CREATED)
def create_farm(
    payload: FarmCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> FarmOut:
    if user.role not in ("producteur", "agent"):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Rôle non autorisé à créer une exploitation.")
    owner_id = user.id
    if payload.owner_user_id and payload.owner_user_id != user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Création pour un tiers requiert un mandat explicite validé.",
        )

    farm = Farm(
        owner_user_id=owner_id,
        country_code=user.country_code,
        name=payload.name.strip(),
        region=payload.region.strip(),
        locality=payload.locality.strip() if payload.locality else None,
    )
    db.add(farm)
    db.commit()
    db.refresh(farm)
    return FarmOut.model_validate(farm)


@router.get("/farms/{farm_id}", response_model=FarmOut)
def get_farm(farm_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> FarmOut:
    farm = assert_farm_access(db, user, farm_id, require_write=False)
    return FarmOut.model_validate(farm)


@router.patch("/farms/{farm_id}", response_model=FarmOut)
def update_farm(
    farm_id: str,
    payload: FarmUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> FarmOut:
    farm = assert_farm_access(db, user, farm_id, require_write=True)
    if payload.base_version != farm.version:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"code": "CONFLICT_VERSION", "server_version": farm.version, "message": "Exploitation modifiée ailleurs."},
        )
    if payload.name is not None:
        farm.name = payload.name.strip()
    if payload.region is not None:
        farm.region = payload.region.strip()
    if payload.locality is not None:
        farm.locality = payload.locality.strip()
    if payload.archived is not None:
        farm.archived_at = utcnow() if payload.archived else None
    farm.version += 1
    farm.updated_at = utcnow()
    db.commit()
    db.refresh(farm)
    return FarmOut.model_validate(farm)


@router.get("/farms/{farm_id}/plots", response_model=List[PlotOut])
def list_plots(
    farm_id: str,
    include_archived: bool = Query(default=False),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> List[PlotOut]:
    assert_farm_access(db, user, farm_id, require_write=False)
    q = db.query(Plot).filter(Plot.farm_id == farm_id)
    if not include_archived:
        q = q.filter(Plot.archived_at.is_(None))
    return [PlotOut.model_validate(p) for p in q.order_by(Plot.created_at.desc()).all()]


@router.post("/farms/{farm_id}/plots", response_model=PlotOut, status_code=status.HTTP_201_CREATED)
def create_plot(
    farm_id: str,
    payload: PlotCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PlotOut:
    farm = assert_farm_access(db, user, farm_id, require_write=True)

    # GPS strictement facultatif ; bloqué si le consentement gps_location n'est pas actif.
    if payload.location_mode in ("approx_point", "gps") or payload.approx_lat is not None or payload.approx_lon is not None:
        if not has_active_consent(db, farm.owner_user_id, "gps_location"):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Consentement 'gps_location' requis pour enregistrer des coordonnées GPS. Vous pouvez créer la parcelle sans GPS.",
            )

    code = (payload.code or f"P-{uuid.uuid4().hex[:6].upper()}").strip()
    existing_code = db.query(Plot).filter(Plot.farm_id == farm.id, Plot.code == code).first()
    if existing_code:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Ce code parcelle existe déjà dans l'exploitation.")

    plot = Plot(
        farm_id=farm.id,
        name=payload.name.strip(),
        code=code,
        area_value=payload.area_value,
        area_unit=payload.area_unit,
        local_unit_note=payload.local_unit_note,
        location_mode=payload.location_mode,
        locality_note=payload.locality_note,
        approx_lat=payload.approx_lat if payload.location_mode in ("approx_point", "gps") else None,
        approx_lon=payload.approx_lon if payload.location_mode in ("approx_point", "gps") else None,
        gps_precision_m=payload.gps_precision_m if payload.location_mode == "gps" else None,
    )
    db.add(plot)
    db.commit()
    db.refresh(plot)
    return PlotOut.model_validate(plot)


@router.patch("/plots/{plot_id}", response_model=PlotOut)
def update_plot(
    plot_id: str,
    payload: PlotUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PlotOut:
    plot = assert_plot_access(db, user, plot_id, require_write=True)
    if payload.base_version != plot.version:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "code": "CONFLICT_VERSION",
                "server_version": plot.version,
                "server_area_value": str(plot.area_value),
                "message": "Parcelle modifiée ailleurs. Aucun écrasement silencieux effectué.",
            },
        )

    if payload.name is not None:
        plot.name = payload.name.strip()

    new_val = payload.area_value if payload.area_value is not None else plot.area_value
    new_unit = payload.area_unit if payload.area_unit is not None else plot.area_unit
    if new_val != plot.area_value or new_unit != plot.area_unit:
        db.add(
            PlotAreaHistory(
                plot_id=plot.id,
                old_area_value=plot.area_value,
                old_area_unit=plot.area_unit,
                new_area_value=new_val,
                new_area_unit=new_unit,
                changed_by=user.id,
                reason=payload.area_change_reason,
            )
        )
        plot.area_value = new_val
        plot.area_unit = new_unit

    if payload.location_mode is not None:
        farm = db.get(Farm, plot.farm_id)
        if payload.location_mode in ("approx_point", "gps") and farm and not has_active_consent(db, farm.owner_user_id, "gps_location"):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Consentement GPS requis.")
        plot.location_mode = payload.location_mode
        if payload.location_mode in ("none", "manual_locality"):
            plot.approx_lat = None
            plot.approx_lon = None
            plot.gps_precision_m = None

    if payload.locality_note is not None:
        plot.locality_note = payload.locality_note
    if payload.local_unit_note is not None:
        plot.local_unit_note = payload.local_unit_note
    if payload.archived is not None:
        plot.archived_at = utcnow() if payload.archived else None

    plot.version += 1
    plot.updated_at = utcnow()
    db.commit()
    db.refresh(plot)
    return PlotOut.model_validate(plot)


@router.get("/plots/{plot_id}/area-history", response_model=List[PlotAreaHistoryOut])
def get_plot_area_history(
    plot_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> List[PlotAreaHistoryOut]:
    assert_plot_access(db, user, plot_id, require_write=False)
    rows = (
        db.query(PlotAreaHistory)
        .filter(PlotAreaHistory.plot_id == plot_id)
        .order_by(PlotAreaHistory.changed_at.desc())
        .all()
    )
    return [PlotAreaHistoryOut.model_validate(r) for r in rows]


@router.get("/plots/{plot_id}/campaigns", response_model=List[CampaignOut])
def list_campaigns(
    plot_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> List[CampaignOut]:
    assert_plot_access(db, user, plot_id, require_write=False)
    rows = (
        db.query(Campaign)
        .filter(Campaign.plot_id == plot_id)
        .order_by(Campaign.created_at.desc())
        .all()
    )
    return [CampaignOut.model_validate(c) for c in rows]


@router.post("/plots/{plot_id}/campaigns", response_model=CampaignOut, status_code=status.HTTP_201_CREATED)
def create_campaign(
    plot_id: str,
    payload: CampaignCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CampaignOut:
    assert_plot_access(db, user, plot_id, require_write=True)
    camp = Campaign(
        plot_id=plot_id,
        crop_name=payload.crop_name.strip(),
        variety=payload.variety.strip() if payload.variety else None,
        start_date=payload.start_date,
        start_date_precision=payload.start_date_precision,
        start_date_label=payload.start_date_label,
        created_by=user.id,
    )
    db.add(camp)
    db.commit()
    db.refresh(camp)
    return CampaignOut.model_validate(camp)


@router.post("/campaigns/{campaign_id}/close", response_model=CampaignOut)
def close_campaign(
    campaign_id: str,
    payload: CampaignCloseRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CampaignOut:
    camp = assert_campaign_access(db, user, campaign_id, require_write=True)
    if payload.base_version != camp.version:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"code": "CONFLICT_VERSION", "server_version": camp.version},
        )
    camp.status = "closed"
    camp.end_date = payload.end_date or utcnow().date()
    camp.version += 1
    camp.updated_at = utcnow()
    db.commit()
    db.refresh(camp)
    return CampaignOut.model_validate(camp)

