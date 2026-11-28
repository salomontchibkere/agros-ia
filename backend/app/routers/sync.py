"""Endpoints de synchronisation hors ligne /sync/push & /sync/pull (Section 24 & Annexe 6)."""
from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.rbac import get_current_user, require_roles
from app.models.entities import AgentMandate, Campaign, Farm, Observation, Plot, PlotEvent, User
from app.schemas.api_schemas import SyncPushRequest, SyncPushResponse
from app.services.sync_service import process_sync_batch

router = APIRouter(tags=["sync"])


@router.post("/sync/push", response_model=SyncPushResponse)
def sync_push(
    payload: SyncPushRequest,
    user: User = Depends(require_roles("producteur", "agent")),
    db: Session = Depends(get_db),
) -> SyncPushResponse:
    results = process_sync_batch(db, user, payload.operations)
    return SyncPushResponse(results=results)


@router.get("/sync/pull")
def sync_pull(
    since: Optional[datetime] = Query(default=None),
    user: User = Depends(require_roles("producteur", "agent")),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    farm_q = db.query(Farm)
    if user.role == "producteur":
        farm_q = farm_q.filter(Farm.owner_user_id == user.id)
    else:
        mandate_ids = [
            m.farm_id
            for m in db.query(AgentMandate)
            .filter(AgentMandate.agent_user_id == user.id, AgentMandate.status == "active", AgentMandate.revoked_at.is_(None))
            .all()
        ]
        farm_q = farm_q.filter((Farm.owner_user_id == user.id) | (Farm.id.in_(mandate_ids or ["__none__"])))

    farms = farm_q.all()
    farm_ids = [f.id for f in farms] or ["__none__"]
    plots = db.query(Plot).filter(Plot.farm_id.in_(farm_ids)).all()
    plot_ids = [p.id for p in plots] or ["__none__"]
    campaigns = db.query(Campaign).filter(Campaign.plot_id.in_(plot_ids)).all()
    camp_ids = [c.id for c in campaigns] or ["__none__"]
    events = db.query(PlotEvent).filter(PlotEvent.campaign_id.in_(camp_ids)).all()
    observations = db.query(Observation).filter(Observation.campaign_id.in_(camp_ids)).all()

    def _after(dt: datetime) -> bool:
        if since is None:
            return True
        return dt.replace(tzinfo=None) >= since.replace(tzinfo=None)

    return {
        "farms": [
            {"id": f.id, "name": f.name, "region": f.region, "locality": f.locality, "version": f.version}
            for f in farms if _after(f.updated_at)
        ],
        "plots": [
            {
                "id": p.id,
                "farm_id": p.farm_id,
                "name": p.name,
                "code": p.code,
                "area_value": str(p.area_value),
                "area_unit": p.area_unit,
                "location_mode": p.location_mode,
                "version": p.version,
            }
            for p in plots if _after(p.updated_at)
        ],
        "campaigns": [
            {
                "id": c.id,
                "plot_id": c.plot_id,
                "crop_name": c.crop_name,
                "variety": c.variety,
                "status": c.status,
                "version": c.version,
            }
            for c in campaigns if _after(c.updated_at)
        ],
        "events": [
            {
                "id": e.id,
                "campaign_id": e.campaign_id,
                "event_type": e.event_type,
                "event_date": e.event_date.isoformat(),
                "notes": e.notes,
                "version": e.version,
            }
            for e in events if _after(e.updated_at)
        ],
        "observations": [
            {
                "id": o.id,
                "campaign_id": o.campaign_id,
                "observed_at": o.observed_at.isoformat(),
                "plant_part": o.plant_part,
                "symptoms": o.symptoms,
                "provenance": o.provenance,
                "version": o.version,
            }
            for o in observations if _after(o.updated_at)
        ],
    }

