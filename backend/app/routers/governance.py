"""Endpoints Coopératives, Mandats agents, Signalements, Tableau de bord, Exports isolés et Admin audité (Sections 10, 25, 26, 70)."""
from __future__ import annotations

import csv
import io
from typing import Any, Dict, List

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.rbac import assert_farm_access, assert_plot_access, get_current_user, require_roles
from app.core.security import hash_ip, utcnow
from app.models.entities import (
    AgentMandate,
    AgronomistReview,
    AuditLog,
    Campaign,
    CoopMembership,
    Cooperative,
    Farm,
    IncidentReport,
    Observation,
    Plot,
    PlotAreaHistory,
    PlotEvent,
    User,
)
from app.models.v2_entities import IrrigationLog, KnowledgeArticle, RainfallLog, SoilMeasurement
from app.schemas.api_schemas import (
    AdminRoleChangeRequest,
    AgentMandateCreate,
    CoopMemberAddRequest,
    CooperativeCreate,
    IncidentCreate,
)
from app.services.audit_service import record_audit

router = APIRouter(tags=["governance"])


# --- Coopératives & Mandats agents ---

@router.post("/cooperatives", status_code=status.HTTP_201_CREATED)
def create_cooperative(
    payload: CooperativeCreate,
    user: User = Depends(require_roles("coop_admin", "admin")),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    coop = Cooperative(
        country_code=user.country_code,
        name=payload.name.strip(),
        region=payload.region.strip(),
        created_by=user.id,
    )
    db.add(coop)
    db.flush()
    db.add(
        CoopMembership(
            cooperative_id=coop.id,
            user_id=user.id,
            member_role="coop_admin",
            share_aggregates=True,
            share_plots=False,
            status="active",
        )
    )
    db.commit()
    return {"id": coop.id, "name": coop.name, "region": coop.region}


@router.post("/cooperatives/{coop_id}/members", status_code=status.HTTP_201_CREATED)
def add_coop_member(
    coop_id: str,
    payload: CoopMemberAddRequest,
    user: User = Depends(require_roles("coop_admin", "admin")),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    coop = db.get(Cooperative, coop_id)
    if not coop:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Coopérative introuvable.")
    if user.role == "coop_admin":
        is_admin = (
            db.query(CoopMembership)
            .filter(
                CoopMembership.cooperative_id == coop_id,
                CoopMembership.user_id == user.id,
                CoopMembership.member_role == "coop_admin",
                CoopMembership.status == "active",
            )
            .first()
        )
        if not is_admin:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Non administrateur de cette coopérative.")

    target = db.get(User, payload.user_id)
    if not target:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Utilisateur cible introuvable.")

    existing = (
        db.query(CoopMembership)
        .filter(CoopMembership.cooperative_id == coop_id, CoopMembership.user_id == payload.user_id)
        .first()
    )
    if existing:
        existing.status = "active"
        existing.revoked_at = None
        existing.member_role = payload.member_role
        existing.share_aggregates = payload.share_aggregates
        existing.share_plots = payload.share_plots
        mem = existing
    else:
        mem = CoopMembership(
            cooperative_id=coop_id,
            user_id=payload.user_id,
            member_role=payload.member_role,
            share_aggregates=payload.share_aggregates,
            share_plots=payload.share_plots,
            status="active",
        )
        db.add(mem)
    db.commit()
    return {"id": mem.id, "cooperative_id": coop_id, "user_id": payload.user_id, "status": mem.status}


@router.post("/cooperatives/{coop_id}/members/{member_user_id}/revoke")
def revoke_coop_member(
    coop_id: str,
    member_user_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    # Un producteur peut quitter lui-même sa coopérative à tout moment, ou un coop_admin peut le retirer.
    is_self = user.id == member_user_id
    is_coop_admin = (
        db.query(CoopMembership)
        .filter(
            CoopMembership.cooperative_id == coop_id,
            CoopMembership.user_id == user.id,
            CoopMembership.member_role == "coop_admin",
            CoopMembership.status == "active",
        )
        .first()
        is not None
    )
    if not (is_self or is_coop_admin or user.role == "admin"):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Action non autorisée.")

    mem = (
        db.query(CoopMembership)
        .filter(CoopMembership.cooperative_id == coop_id, CoopMembership.user_id == member_user_id)
        .first()
    )
    if not mem:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Adhésion introuvable.")

    now = utcnow()
    mem.status = "revoked"
    mem.revoked_at = now
    mem.share_plots = False
    mem.share_aggregates = False

    # Révocation immédiate de tous les mandats agents liés à cette coopérative pour ce membre
    user_farm_ids = [f.id for f in db.query(Farm).filter(Farm.owner_user_id == member_user_id).all()]
    revoked_mandates = 0
    if user_farm_ids:
        revoked_mandates = (
            db.query(AgentMandate)
            .filter(
                AgentMandate.cooperative_id == coop_id,
                AgentMandate.farm_id.in_(user_farm_ids),
                AgentMandate.status == "active",
            )
            .update({"status": "revoked", "revoked_at": now}, synchronize_session=False)
        )

    record_audit(
        db,
        actor_user_id=user.id,
        actor_role=user.role,
        action="coop_member_revoked",
        resource_type="coop_membership",
        resource_id=f"{coop_id}:{member_user_id}",
        justification=f"revoked_mandates={revoked_mandates}",
    )
    db.commit()
    return {"status": "revoked", "revoked_mandates": revoked_mandates}


@router.post("/mandates", status_code=status.HTTP_201_CREATED)
def create_agent_mandate(
    payload: AgentMandateCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    farm = assert_farm_access(db, user, payload.farm_id, require_write=False)
    if farm.owner_user_id != user.id and user.role not in ("coop_admin", "admin"):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Seul le propriétaire ou sa coopérative autorisée peut mandater un agent.")
    agent = db.get(User, payload.agent_user_id)
    if not agent or agent.role != "agent":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="L'utilisateur ciblé doit disposer du rôle 'agent'.")

    mandate = AgentMandate(
        agent_user_id=agent.id,
        farm_id=farm.id,
        cooperative_id=payload.cooperative_id,
        granted_by=user.id,
        can_write=payload.can_write,
        status="active",
    )
    db.add(mandate)
    record_audit(
        db,
        actor_user_id=user.id,
        actor_role=user.role,
        action="agent_mandate_granted",
        resource_type="agent_mandate",
        resource_id=farm.id,
        justification=f"agent={agent.id}",
    )
    db.commit()
    db.refresh(mandate)
    return {"id": mandate.id, "agent_user_id": mandate.agent_user_id, "farm_id": mandate.farm_id, "status": mandate.status}


@router.post("/mandates/{mandate_id}/revoke")
def revoke_agent_mandate(
    mandate_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Dict[str, str]:
    mandate = db.get(AgentMandate, mandate_id)
    if not mandate:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Mandat introuvable.")
    farm = db.get(Farm, mandate.farm_id)
    if not farm or (farm.owner_user_id != user.id and user.role not in ("coop_admin", "admin")):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Action non autorisée.")
    mandate.status = "revoked"
    mandate.revoked_at = utcnow()
    db.commit()
    return {"status": "revoked"}


# --- Signalements d'incidents (Sections 16 & 70) ---

@router.post("/incidents", status_code=status.HTTP_201_CREATED)
def report_incident(
    payload: IncidentCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    inc = IncidentReport(
        reporter_user_id=user.id,
        category=payload.category,
        severity=payload.severity,
        target_entity_type=payload.target_entity_type,
        target_entity_id=payload.target_entity_id,
        description=payload.description.strip(),
        status="open",
    )
    db.add(inc)
    record_audit(
        db,
        actor_user_id=user.id,
        actor_role=user.role,
        action="incident_reported",
        resource_type="incident",
        resource_id=payload.category,
        justification=f"severity={payload.severity}",
    )
    db.commit()
    db.refresh(inc)
    return {"id": inc.id, "status": inc.status, "category": inc.category, "severity": inc.severity}


@router.get("/incidents")
def list_incidents(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> List[Dict[str, Any]]:
    q = db.query(IncidentReport)
    if user.role != "admin":
        q = q.filter(IncidentReport.reporter_user_id == user.id)
    rows = q.order_by(IncidentReport.created_at.desc()).all()
    return [
        {
            "id": r.id,
            "category": r.category,
            "severity": r.severity,
            "description": r.description,
            "status": r.status,
            "created_at": r.created_at.isoformat(),
        }
        for r in rows
    ]


# --- Tableau de bord sobre & Export individuel isolé (Section 26) ---

@router.get("/dashboard")
def get_dashboard(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    if user.role == "agronome":
        shared_total = db.query(Observation).filter(Observation.shared_for_review.is_(True)).count()
        return {
            "role": user.role,
            "period_note": "Cumul actif à date (UTC+1)",
            "metrics": {"observations_shared_for_review": shared_total},
            "missing_data_note": "Inclut uniquement les observations explicitement soumises avec consentement.",
        }
    if user.role == "admin":
        open_incidents = db.query(IncidentReport).filter(IncidentReport.status == "open").count()
        users_total = db.query(User).filter(User.deleted_at.is_(None), User.is_active.is_(True)).count()
        producers_count = db.query(User).filter(User.deleted_at.is_(None), User.role == "producteur").count()
        agronomists_count = db.query(User).filter(User.deleted_at.is_(None), User.role == "agronome").count()
        agents_count = db.query(User).filter(User.deleted_at.is_(None), User.role == "agent").count()
        coops_count = db.query(Cooperative).count()
        knowledge_published = db.query(KnowledgeArticle).filter(KnowledgeArticle.status == "published").count()
        audit_total = db.query(AuditLog).count()
        return {
            "role": user.role,
            "period_note": "Console Administration & Supervision Technique (Tchad • UTC+1)",
            "metrics": {
                "active_accounts": users_total,
                "producers_count": producers_count,
                "agents_count": agents_count,
                "agronomists_count": agronomists_count,
                "cooperatives_count": coops_count,
                "knowledge_published_count": knowledge_published,
                "open_incidents": open_incidents,
                "audit_events_count": audit_total,
            },
            "missing_data_note": "Indicateurs techniques et gouvernance uniquement (aucun accès libre aux parcelles privées des producteurs).",
        }

    farm_q = db.query(Farm).filter(Farm.archived_at.is_(None))
    if user.role == "producteur":
        farm_q = farm_q.filter(Farm.owner_user_id == user.id)
    elif user.role == "agent":
        mandate_ids = [
            m.farm_id
            for m in db.query(AgentMandate)
            .filter(AgentMandate.agent_user_id == user.id, AgentMandate.status == "active", AgentMandate.revoked_at.is_(None))
            .all()
        ]
        farm_q = farm_q.filter((Farm.owner_user_id == user.id) | (Farm.id.in_(mandate_ids or ["__none__"])))
    else:
        return {"role": user.role, "metrics": {}, "missing_data_note": "Agrégats coopératifs soumis au consentement des membres."}

    farms = farm_q.all()
    farm_ids = [f.id for f in farms] or ["__none__"]
    plots = db.query(Plot).filter(Plot.farm_id.in_(farm_ids), Plot.archived_at.is_(None)).all()
    plot_ids = [p.id for p in plots] or ["__none__"]
    active_campaigns = db.query(Campaign).filter(Campaign.plot_id.in_(plot_ids), Campaign.status == "active").all()
    all_camp_ids = [c.id for c in db.query(Campaign).filter(Campaign.plot_id.in_(plot_ids)).all()] or ["__none__"]
    obs_count = db.query(Observation).filter(Observation.campaign_id.in_(all_camp_ids)).count()
    evt_count = db.query(PlotEvent).filter(PlotEvent.campaign_id.in_(all_camp_ids), PlotEvent.is_cancelled.is_(False)).count()
    plots_without_gps = sum(1 for p in plots if p.location_mode == "none")

    return {
        "role": user.role,
        "period_note": "Toutes campagnes actives accessibles à votre compte",
        "metrics": {
            "farms_count": len(farms),
            "plots_count": len(plots),
            "active_campaigns_count": len(active_campaigns),
            "events_count": evt_count,
            "observations_count": obs_count,
            "plots_without_gps_count": plots_without_gps,
        },
        "missing_data_note": "Les indicateurs reflètent uniquement les saisies synchronisées sur le serveur.",
    }


@router.get("/plots/{plot_id}/export")
def export_plot_csv(
    plot_id: str,
    export_format: str = Query(default="csv", alias="format"),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    if export_format != "csv":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Seul le format 'csv' est supporté en MVP v1.")
    plot = assert_plot_access(db, user, plot_id, require_write=False)
    campaigns = db.query(Campaign).filter(Campaign.plot_id == plot.id).all()
    camp_map = {c.id: c for c in campaigns}
    events = (
        db.query(PlotEvent)
        .filter(PlotEvent.campaign_id.in_(list(camp_map.keys()) or ["__none__"]))
        .order_by(PlotEvent.event_date.asc())
        .all()
    )

    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["parcelle", "surface", "unite", "culture", "date_evenement", "type", "quantite", "unite_qte", "statut", "notes"])
    for e in events:
        c = camp_map[e.campaign_id]
        writer.writerow([
            plot.name,
            str(plot.area_value),
            plot.area_unit,
            c.crop_name,
            e.event_date.isoformat(),
            e.event_type,
            str(e.quantity) if e.quantity is not None else "",
            e.quantity_unit or "",
            "annule" if e.is_cancelled else "actif",
            e.notes or "",
        ])

    return Response(
        content=buf.getvalue(),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="carnet_{plot.code}.csv"'},
    )


@router.get("/plots/{plot_id}/report")
def get_plot_agronomic_report(
    plot_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    """Dossier complet imprimable / exportable d'une parcelle (strictement isolé RBAC, zéro donnée inventée)."""
    from datetime import timedelta

    plot = assert_plot_access(db, user, plot_id, require_write=False)
    farm = db.get(Farm, plot.farm_id)
    campaigns = db.query(Campaign).filter(Campaign.plot_id == plot.id).order_by(Campaign.created_at.desc()).all()
    camp_ids = [c.id for c in campaigns] or ["__none__"]
    events = (
        db.query(PlotEvent)
        .filter(PlotEvent.campaign_id.in_(camp_ids))
        .order_by(PlotEvent.event_date.desc())
        .all()
    )
    observations = (
        db.query(Observation)
        .filter(Observation.campaign_id.in_(camp_ids))
        .order_by(Observation.observed_at.desc())
        .all()
    )
    obs_ids = [o.id for o in observations] or ["__none__"]
    reviews = (
        db.query(AgronomistReview)
        .filter(AgronomistReview.observation_id.in_(obs_ids), AgronomistReview.review_status == "published")
        .order_by(AgronomistReview.created_at.desc())
        .all()
    )
    soils = (
        db.query(SoilMeasurement)
        .filter(SoilMeasurement.plot_id == plot.id)
        .order_by(SoilMeasurement.measured_at.desc())
        .limit(10)
        .all()
    )
    irrigations = (
        db.query(IrrigationLog)
        .filter(IrrigationLog.plot_id == plot.id)
        .order_by(IrrigationLog.logged_at.desc())
        .limit(15)
        .all()
    )
    rainfalls = (
        db.query(RainfallLog)
        .filter(RainfallLog.plot_id == plot.id)
        .order_by(RainfallLog.recorded_date.desc())
        .all()
    )
    area_history = (
        db.query(PlotAreaHistory)
        .filter(PlotAreaHistory.plot_id == plot.id)
        .order_by(PlotAreaHistory.changed_at.desc())
        .limit(10)
        .all()
    )

    today = utcnow().date()
    measured_rain = [r for r in rainfalls if r.rainfall_mm is not None]
    rain_7d = round(sum(float(r.rainfall_mm) for r in measured_rain if r.recorded_date >= today - timedelta(days=7)), 1)
    rain_30d = round(sum(float(r.rainfall_mm) for r in measured_rain if r.recorded_date >= today - timedelta(days=30)), 1)
    rain_total = round(sum(float(r.rainfall_mm) for r in measured_rain), 1)
    camp_names = {c.id: c.crop_name for c in campaigns}

    return {
        "generated_at_utc": utcnow().isoformat(),
        "country_code": "TD",
        "timezone": "Africa/Ndjamena",
        "safety_disclaimer": "Dossier basé exclusivement sur les saisies réelles de l'exploitation et les revues signées d'agronomes. Ne constitue pas une prescription chimique automatique.",
        "farm": {
            "id": farm.id if farm else plot.farm_id,
            "name": farm.name if farm else "—",
            "region": farm.region if farm else "—",
            "locality": farm.locality if farm else None,
        },
        "plot": {
            "id": plot.id,
            "name": plot.name,
            "code": plot.code,
            "area_value": str(plot.area_value),
            "area_unit": plot.area_unit,
            "location_mode": plot.location_mode,
            "has_polygon": bool(plot.boundary_geojson),
            "version": plot.version,
        },
        "area_history": [
            {
                "old": f"{h.old_area_value} {h.old_area_unit}",
                "new": f"{h.new_area_value} {h.new_area_unit}",
                "reason": h.reason,
                "changed_at": h.changed_at.isoformat(),
            }
            for h in area_history
        ],
        "campaigns": [
            {
                "id": c.id,
                "crop_name": c.crop_name,
                "variety": c.variety,
                "status": c.status,
                "start_date": c.start_date.isoformat() if c.start_date else c.start_date_label,
            }
            for c in campaigns
        ],
        "events": [
            {
                "date": e.event_date.isoformat(),
                "crop": camp_names.get(e.campaign_id, "—"),
                "type": e.event_type,
                "quantity": f"{e.quantity} {e.quantity_unit or ''}".strip() if e.quantity is not None else None,
                "is_cancelled": e.is_cancelled,
                "notes": e.notes,
            }
            for e in events[:50]
        ],
        "rainfall_summary": {
            "records_count": len(rainfalls),
            "cumulative_7d_mm": rain_7d,
            "cumulative_30d_mm": rain_30d,
            "cumulative_total_mm": rain_total,
        },
        "soil_measurements": [
            {
                "measured_at": s.measured_at.isoformat(),
                "source_type": s.source_type,
                "method_note": s.method_note,
                "ph_value": str(s.ph_value) if s.ph_value is not None else None,
                "organic_matter_pct": str(s.organic_matter_pct) if s.organic_matter_pct is not None else None,
                "texture": s.texture,
                "nutrients_json": s.nutrients_json,
            }
            for s in soils
        ],
        "irrigations_count": len(irrigations),
        "observations": [
            {
                "id": o.id,
                "observed_at": o.observed_at.isoformat(),
                "crop": camp_names.get(o.campaign_id, "—"),
                "plant_part": o.plant_part,
                "symptoms": o.symptoms,
                "extent": o.extent,
                "evolution": o.evolution,
                "description": o.description,
            }
            for o in observations[:30]
        ],
        "agronomist_reviews": [
            {
                "observation_id": r.observation_id,
                "organization": r.organization,
                "uncertainty_level": r.uncertainty_level,
                "prudent_guidance": r.prudent_guidance,
                "limits_statement": r.limits_statement,
                "created_at": r.created_at.isoformat(),
            }
            for r in reviews
        ],
    }


# --- Administration technique auditée (Section 10 & Annexe 5) ---

@router.get("/admin/users")
def admin_list_users(
    limit: int = Query(default=100, ge=1, le=500),
    _admin: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
) -> List[Dict[str, Any]]:
    rows = db.query(User).filter(User.deleted_at.is_(None)).order_by(User.created_at.desc()).limit(limit).all()
    return [
        {
            "id": u.id,
            "full_name": u.full_name,
            "email": u.email,
            "phone": u.phone,
            "role": u.role,
            "organization": u.organization,
            "country_code": u.country_code,
            "is_active": u.is_active,
            "created_at": u.created_at.isoformat(),
        }
        for u in rows
    ]


@router.patch("/admin/users/{target_user_id}/status")
def admin_toggle_user_status(
    target_user_id: str,
    is_active: bool = Query(...),
    justification: str = Query(default="Action administration technique", min_length=4, max_length=255),
    request: Request = None,  # type: ignore[assignment]
    admin_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    if target_user_id == admin_user.id and not is_active:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Impossible de désactiver votre propre compte admin.")
    target = db.get(User, target_user_id)
    if not target:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Utilisateur introuvable.")
    target.is_active = is_active
    target.updated_at = utcnow()
    record_audit(
        db,
        actor_user_id=admin_user.id,
        actor_role=admin_user.role,
        action="admin_user_status_changed",
        resource_type="user",
        resource_id=target.id,
        justification=f"is_active={is_active} | {justification}",
        ip_hash=hash_ip(request.client.host if (request and request.client) else None),
    )
    db.commit()
    return {"user_id": target.id, "is_active": target.is_active, "audited": True}


@router.patch("/admin/incidents/{incident_id}")
def admin_update_incident_status(
    incident_id: str,
    new_status: str = Query(..., pattern="^(open|triaged|resolved|closed)$"),
    admin_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    inc = db.get(IncidentReport, incident_id)
    if not inc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Incident introuvable.")
    old_status = inc.status
    inc.status = new_status
    record_audit(
        db,
        actor_user_id=admin_user.id,
        actor_role=admin_user.role,
        action="admin_incident_updated",
        resource_type="incident",
        resource_id=inc.id,
        justification=f"{old_status}->{new_status}",
    )
    db.commit()
    return {"id": inc.id, "status": inc.status, "audited": True}


@router.post("/admin/users/{target_user_id}/role")
def admin_change_user_role(
    target_user_id: str,
    payload: AdminRoleChangeRequest,
    request: Request,
    admin_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    target = db.get(User, target_user_id)
    if not target:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Utilisateur introuvable.")
    old_role = target.role
    target.role = payload.role
    target.updated_at = utcnow()
    record_audit(
        db,
        actor_user_id=admin_user.id,
        actor_role=admin_user.role,
        action="admin_role_changed",
        resource_type="user",
        resource_id=target.id,
        justification=f"{old_role}->{payload.role} | {payload.justification}",
        ip_hash=hash_ip(request.client.host if request.client else None),
    )
    db.commit()
    return {"user_id": target.id, "old_role": old_role, "new_role": target.role, "audited": True}


@router.get("/admin/audit-logs")
def read_audit_logs(
    limit: int = Query(default=50, ge=1, le=200),
    _admin: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
) -> List[Dict[str, Any]]:
    rows = db.query(AuditLog).order_by(AuditLog.id.desc()).limit(limit).all()
    return [
        {
            "id": r.id,
            "actor_user_id": r.actor_user_id,
            "actor_role": r.actor_role,
            "action": r.action,
            "resource_type": r.resource_type,
            "resource_id": r.resource_id,
            "justification": r.justification,
            "outcome": r.outcome,
            "created_at": r.created_at.isoformat(),
        }
        for r in rows
    ]

