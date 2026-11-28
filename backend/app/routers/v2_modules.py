"""Routers v2.0 : Sols/Eau/Irrigation, Bibliothèque validée, Alertes/Visites, Télé-conseil, Carte privée & Pré-analyse prudente."""
from __future__ import annotations

from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, Response, UploadFile, status
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.rbac import (
    assert_farm_access,
    assert_observation_access,
    assert_plot_access,
    get_current_user,
    has_active_consent,
    require_roles,
)
from app.core.security import utcnow
from app.models.entities import (
    AgentMandate,
    Campaign,
    CoopMembership,
    Farm,
    MediaAsset,
    Observation,
    Plot,
    PlotAreaHistory,
    User,
)
from app.models.v2_entities import (
    FarmTask,
    FieldVisit,
    IrrigationLog,
    KnowledgeArticle,
    Notification,
    NotificationPreference,
    ObservationClip,
    ObservationMessage,
    RainfallLog,
    SoilMeasurement,
)
from app.schemas.v2_schemas import (
    FarmTaskCreate,
    FarmTaskOut,
    FarmTaskUpdate,
    FieldVisitCreate,
    FieldVisitOut,
    FieldVisitUpdate,
    IrrigationLogCreate,
    IrrigationLogOut,
    KnowledgeArticleCreate,
    KnowledgeArticleOut,
    KnowledgeRetractRequest,
    NotificationOut,
    NotificationPrefUpdate,
    ObservationClipOut,
    ObservationMessageCreate,
    ObservationMessageOut,
    PlotPolygonAuditRequest,
    RainfallLogCreate,
    RainfallLogOut,
    SoilMeasurementCreate,
    SoilMeasurementOut,
)
from app.services.ai_port import run_experimental_quality_and_abstention
from app.services.audit_service import record_audit
from app.services.media_service import (
    build_signed_clip_url,
    check_signed_media_params,
    delete_private_clip,
    read_private_media,
    store_private_clip,
    validate_media_clip,
)
from app.services.media_service import read_private_media
from app.services.prevention_service import get_prevention_guides

router = APIRouter(tags=["v2_field_and_remote"])


def _notify_user(
    db: Session,
    *,
    user_id: str,
    kind: str,
    title: str,
    message: str,
    source_label: str,
    zone_label: Optional[str] = None,
) -> None:
    pref = db.get(NotificationPreference, user_id)
    if pref:
        if kind == "visite_terrain" and not pref.allow_visit_alerts:
            return
        if kind in ("revue_agronome", "teleconseil") and not pref.allow_review_alerts:
            return
        if kind == "rappel_campagne" and not pref.allow_campaign_reminders:
            return
    db.add(
        Notification(
            user_id=user_id,
            kind=kind,
            title=title,
            message=message,
            source_label=source_label,
            zone_label=zone_label,
        )
    )


# ==============================================================================
# 1. SOLS, EAU & IRRIGATION (Section 22 — Mesures réelles uniquement)
# ==============================================================================

@router.get("/plots/{plot_id}/soil-measurements", response_model=List[SoilMeasurementOut])
def list_soil_measurements(
    plot_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> List[SoilMeasurementOut]:
    assert_plot_access(db, user, plot_id, require_write=False)
    rows = (
        db.query(SoilMeasurement)
        .filter(SoilMeasurement.plot_id == plot_id)
        .order_by(SoilMeasurement.measured_at.desc(), SoilMeasurement.created_at.desc())
        .all()
    )
    return [SoilMeasurementOut.model_validate(r) for r in rows]


@router.post("/plots/{plot_id}/soil-measurements", response_model=SoilMeasurementOut, status_code=status.HTTP_201_CREATED)
def create_soil_measurement(
    plot_id: str,
    payload: SoilMeasurementCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> SoilMeasurementOut:
    assert_plot_access(db, user, plot_id, require_write=True)
    rec = SoilMeasurement(
        plot_id=plot_id,
        measured_at=payload.measured_at,
        source_type=payload.source_type,
        method_note=payload.method_note.strip(),
        depth_cm=payload.depth_cm,
        ph_value=payload.ph_value,
        texture=payload.texture.strip() if payload.texture else None,
        organic_matter_pct=payload.organic_matter_pct,
        conductivity_ds_m=payload.conductivity_ds_m,
        nutrients_json=payload.nutrients_json,
        notes=payload.notes,
        created_by=user.id,
    )
    db.add(rec)
    db.commit()
    db.refresh(rec)
    return SoilMeasurementOut.model_validate(rec)


@router.get("/plots/{plot_id}/irrigation-logs", response_model=List[IrrigationLogOut])
def list_irrigation_logs(
    plot_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> List[IrrigationLogOut]:
    assert_plot_access(db, user, plot_id, require_write=False)
    rows = (
        db.query(IrrigationLog)
        .filter(IrrigationLog.plot_id == plot_id)
        .order_by(IrrigationLog.logged_at.desc(), IrrigationLog.created_at.desc())
        .all()
    )
    return [IrrigationLogOut.model_validate(r) for r in rows]


@router.post("/plots/{plot_id}/irrigation-logs", response_model=IrrigationLogOut, status_code=status.HTTP_201_CREATED)
def create_irrigation_log(
    plot_id: str,
    payload: IrrigationLogCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> IrrigationLogOut:
    assert_plot_access(db, user, plot_id, require_write=True)
    rec = IrrigationLog(
        plot_id=plot_id,
        campaign_id=payload.campaign_id,
        logged_at=payload.logged_at,
        water_source=payload.water_source.strip(),
        method=payload.method,
        volume_value=payload.volume_value,
        volume_unit=payload.volume_unit,
        duration_minutes=payload.duration_minutes,
        soil_moisture_obs=payload.soil_moisture_obs,
        notes=payload.notes,
        created_by=user.id,
    )
    db.add(rec)
    db.commit()
    db.refresh(rec)
    return IrrigationLogOut.model_validate(rec)


# ==============================================================================
# 2. BIBLIOTHÈQUE DE CONNAISSANCES & FICHES CULTURALES VALIDÉES (Sections 21, 67, 69)
# ==============================================================================

@router.get("/knowledge", response_model=List[KnowledgeArticleOut])
def list_knowledge_articles(
    crop_name: Optional[str] = Query(default=None),
    zone: Optional[str] = Query(default=None),
    q: Optional[str] = Query(default=None),
    include_drafts: bool = Query(default=False),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> List[KnowledgeArticleOut]:
    query = db.query(KnowledgeArticle).filter(KnowledgeArticle.country_code == user.country_code)

    # Règle Section 21 & 69 : producteurs/agents/coop ne voient JAMAIS un brouillon ni une fiche retirée.
    if include_drafts and user.role in ("agronome", "admin"):
        pass
    else:
        query = query.filter(KnowledgeArticle.status == "published")

    if crop_name:
        query = query.filter(KnowledgeArticle.crop_name.ilike(f"%{crop_name.strip()}%"))
    if zone:
        query = query.filter(KnowledgeArticle.zone_agroecologique.ilike(f"%{zone.strip()}%"))
    if q:
        term = f"%{q.strip()}%"
        query = query.filter(
            or_(
                KnowledgeArticle.title.ilike(term),
                KnowledgeArticle.summary.ilike(term),
                KnowledgeArticle.crop_name.ilike(term),
                KnowledgeArticle.topic.ilike(term),
            )
        )

    rows = query.order_by(KnowledgeArticle.updated_at.desc()).all()
    return [KnowledgeArticleOut.model_validate(r) for r in rows]


@router.post("/knowledge", response_model=KnowledgeArticleOut, status_code=status.HTTP_201_CREATED)
def create_knowledge_draft(
    payload: KnowledgeArticleCreate,
    user: User = Depends(require_roles("agronome", "admin")),
    db: Session = Depends(get_db),
) -> KnowledgeArticleOut:
    art = KnowledgeArticle(
        country_code=user.country_code,
        zone_agroecologique=payload.zone_agroecologique.strip(),
        crop_name=payload.crop_name.strip(),
        local_names=payload.local_names,
        stage=payload.stage.strip(),
        topic=payload.topic.strip(),
        title=payload.title.strip(),
        summary=payload.summary.strip(),
        content_markdown=payload.content_markdown.strip(),
        alert_signs=payload.alert_signs,
        sources=payload.sources.strip(),
        organization=payload.organization.strip(),
        author_id=user.id,
        status="draft",
        next_review_date=payload.next_review_date,
    )
    db.add(art)
    db.commit()
    db.refresh(art)
    return KnowledgeArticleOut.model_validate(art)


@router.post("/knowledge/{article_id}/publish", response_model=KnowledgeArticleOut)
def publish_knowledge_article(
    article_id: str,
    agronome: User = Depends(require_roles("agronome")),
    db: Session = Depends(get_db),
) -> KnowledgeArticleOut:
    art = db.get(KnowledgeArticle, article_id)
    if not art:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Fiche introuvable.")
    if not art.sources.strip() or not art.organization.strip():
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Sources et organisme obligatoires avant publication.")
    art.status = "published"
    art.validator_id = agronome.id
    art.validated_at = utcnow()
    art.updated_at = utcnow()
    record_audit(
        db,
        actor_user_id=agronome.id,
        actor_role=agronome.role,
        action="knowledge_published",
        resource_type="knowledge_article",
        resource_id=art.id,
        justification=f"sources={art.sources[:80]}",
    )
    db.commit()
    db.refresh(art)
    return KnowledgeArticleOut.model_validate(art)


@router.post("/knowledge/{article_id}/retract", response_model=KnowledgeArticleOut)
def retract_knowledge_article(
    article_id: str,
    payload: KnowledgeRetractRequest,
    user: User = Depends(require_roles("agronome", "admin")),
    db: Session = Depends(get_db),
) -> KnowledgeArticleOut:
    art = db.get(KnowledgeArticle, article_id)
    if not art:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Fiche introuvable.")
    art.status = "retracted"
    art.retraction_reason = payload.reason.strip()
    art.updated_at = utcnow()
    record_audit(
        db,
        actor_user_id=user.id,
        actor_role=user.role,
        action="knowledge_retracted",
        resource_type="knowledge_article",
        resource_id=art.id,
        justification=payload.reason.strip(),
    )
    db.commit()
    db.refresh(art)
    return KnowledgeArticleOut.model_validate(art)


# ==============================================================================
# 3. ALERTES, PRÉFÉRENCES & PLANIFICATION VISITES PRÉSENTIEL/DISTANCE (Sections 20 & 25)
# ==============================================================================

@router.get("/notifications", response_model=List[NotificationOut])
def list_notifications(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> List[NotificationOut]:
    rows = (
        db.query(Notification)
        .filter(Notification.user_id == user.id)
        .order_by(Notification.created_at.desc())
        .limit(50)
        .all()
    )
    return [NotificationOut.model_validate(r) for r in rows]


@router.post("/notifications/{notif_id}/read", response_model=NotificationOut)
def mark_notification_read(
    notif_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> NotificationOut:
    n = db.get(Notification, notif_id)
    if not n or n.user_id != user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Notification introuvable.")
    n.is_read = True
    db.commit()
    db.refresh(n)
    return NotificationOut.model_validate(n)


@router.get("/me/notification-preferences")
def get_notification_preferences(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    pref = db.get(NotificationPreference, user.id)
    if not pref:
        return {
            "allow_campaign_reminders": True,
            "allow_visit_alerts": True,
            "allow_review_alerts": True,
            "allow_weather_alerts": True,
            "quiet_hours_start": "21:00",
            "quiet_hours_end": "06:30",
        }
    return {
        "allow_campaign_reminders": pref.allow_campaign_reminders,
        "allow_visit_alerts": pref.allow_visit_alerts,
        "allow_review_alerts": pref.allow_review_alerts,
        "allow_weather_alerts": pref.allow_weather_alerts,
        "quiet_hours_start": pref.quiet_hours_start,
        "quiet_hours_end": pref.quiet_hours_end,
    }


@router.put("/me/notification-preferences")
def update_notification_preferences(
    payload: NotificationPrefUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    pref = db.get(NotificationPreference, user.id)
    if not pref:
        pref = NotificationPreference(user_id=user.id)
        db.add(pref)
    pref.allow_campaign_reminders = payload.allow_campaign_reminders
    pref.allow_visit_alerts = payload.allow_visit_alerts
    pref.allow_review_alerts = payload.allow_review_alerts
    pref.allow_weather_alerts = payload.allow_weather_alerts
    pref.quiet_hours_start = payload.quiet_hours_start
    pref.quiet_hours_end = payload.quiet_hours_end
    pref.updated_at = utcnow()
    db.commit()
    return payload.model_dump()


@router.get("/visits", response_model=List[FieldVisitOut])
def list_visits(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> List[FieldVisitOut]:
    if user.role == "producteur":
        farm_ids = [f.id for f in db.query(Farm).filter(Farm.owner_user_id == user.id).all()]
        q = db.query(FieldVisit).filter(FieldVisit.farm_id.in_(farm_ids or ["__none__"]))
    elif user.role == "agent":
        mandate_farm_ids = [
            m.farm_id
            for m in db.query(AgentMandate)
            .filter(AgentMandate.agent_user_id == user.id, AgentMandate.status == "active", AgentMandate.revoked_at.is_(None))
            .all()
        ]
        q = db.query(FieldVisit).filter(
            (FieldVisit.agent_user_id == user.id) | (FieldVisit.farm_id.in_(mandate_farm_ids or ["__none__"]))
        )
    elif user.role == "agronome":
        q = db.query(FieldVisit).filter(FieldVisit.created_by == user.id)
    else:
        return []
    return [FieldVisitOut.model_validate(v) for v in q.order_by(FieldVisit.scheduled_date.desc()).all()]


@router.post("/visits", response_model=FieldVisitOut, status_code=status.HTTP_201_CREATED)
def create_visit(
    payload: FieldVisitCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> FieldVisitOut:
    farm = assert_farm_access(db, user, payload.farm_id, require_write=True)
    if payload.plot_id:
        assert_plot_access(db, user, payload.plot_id, require_write=False)
    visit = FieldVisit(
        farm_id=farm.id,
        plot_id=payload.plot_id,
        agent_user_id=payload.agent_user_id or (user.id if user.role == "agent" else None),
        scheduled_date=payload.scheduled_date,
        visit_mode=payload.visit_mode,
        purpose=payload.purpose.strip(),
        status="planned",
        created_by=user.id,
    )
    db.add(visit)
    if farm.owner_user_id != user.id:
        _notify_user(
            db,
            user_id=farm.owner_user_id,
            kind="visite_terrain",
            title=f"Visite ({payload.visit_mode}) planifiée le {payload.scheduled_date.isoformat()}",
            message=payload.purpose.strip(),
            source_label=f"Planifiée par {user.full_name} ({user.role})",
            zone_label=farm.region,
        )
    db.commit()
    db.refresh(visit)
    return FieldVisitOut.model_validate(visit)


@router.patch("/visits/{visit_id}", response_model=FieldVisitOut)
def update_visit(
    visit_id: str,
    payload: FieldVisitUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> FieldVisitOut:
    visit = db.get(FieldVisit, visit_id)
    if not visit:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Visite introuvable.")
    assert_farm_access(db, user, visit.farm_id, require_write=True)
    if payload.status is not None:
        visit.status = payload.status
    if payload.report_notes is not None:
        visit.report_notes = payload.report_notes
    if payload.scheduled_date is not None:
        visit.scheduled_date = payload.scheduled_date
    visit.updated_at = utcnow()
    db.commit()
    db.refresh(visit)
    return FieldVisitOut.model_validate(visit)


# ==============================================================================
# 4. TÉLÉ-CONSEIL STRUCTURÉ À DISTANCE (Producteur <-> Agent <-> Agronome)
# ==============================================================================

@router.get("/observations/{obs_id}/messages", response_model=List[ObservationMessageOut])
def list_observation_messages(
    obs_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> List[ObservationMessageOut]:
    assert_observation_access(db, user, obs_id, require_write=False)
    rows = (
        db.query(ObservationMessage)
        .filter(ObservationMessage.observation_id == obs_id)
        .order_by(ObservationMessage.created_at.asc())
        .all()
    )
    return [ObservationMessageOut.model_validate(r) for r in rows]


@router.post("/observations/{obs_id}/messages", response_model=ObservationMessageOut, status_code=status.HTTP_201_CREATED)
def post_observation_message(
    obs_id: str,
    payload: ObservationMessageCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ObservationMessageOut:
    obs = assert_observation_access(db, user, obs_id, require_write=False)
    if user.role == "agronome" and not obs.shared_for_review:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Observation non soumise au télé-conseil.")
    if user.role not in ("producteur", "agent", "agronome"):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Rôle non autorisé dans ce fil.")

    msg = ObservationMessage(
        observation_id=obs.id,
        author_user_id=user.id,
        author_role=user.role,
        channel_mode=payload.channel_mode,
        message_type=payload.message_type,
        body=payload.body.strip(),
    )
    db.add(msg)

    # Notifie l'auteur de l'observation si c'est un agent ou un agronome qui répond à distance
    if obs.created_by != user.id:
        _notify_user(
            db,
            user_id=obs.created_by,
            kind="teleconseil",
            title=f"Nouveau message ({user.role}) sur votre observation",
            message=payload.body.strip()[:220],
            source_label=f"{user.full_name} ({user.role})",
        )

    db.commit()
    db.refresh(msg)
    return ObservationMessageOut.model_validate(msg)


# ==============================================================================
# 5. CARTOGRAPHIE & SIG PRIVÉ (Section 23 — Jamais de carte publique)
# ==============================================================================

@router.get("/map/plots")
def list_private_map_plots(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    if user.role == "producteur":
        farms = db.query(Farm).filter(Farm.owner_user_id == user.id, Farm.archived_at.is_(None)).all()
        can_see_exact = True
    elif user.role == "agent":
        mandate_ids = [
            m.farm_id
            for m in db.query(AgentMandate)
            .filter(AgentMandate.agent_user_id == user.id, AgentMandate.status == "active", AgentMandate.revoked_at.is_(None))
            .all()
        ]
        farms = (
            db.query(Farm)
            .filter(Farm.archived_at.is_(None), (Farm.owner_user_id == user.id) | (Farm.id.in_(mandate_ids or ["__none__"])))
            .all()
        )
        can_see_exact = True
    elif user.role == "coop_admin":
        admin_coops = [
            m.cooperative_id
            for m in db.query(CoopMembership)
            .filter(CoopMembership.user_id == user.id, CoopMembership.member_role == "coop_admin", CoopMembership.status == "active")
            .all()
        ]
        shared_owners = [
            m.user_id
            for m in db.query(CoopMembership)
            .filter(CoopMembership.cooperative_id.in_(admin_coops or ["__none__"]), CoopMembership.status == "active", CoopMembership.share_plots.is_(True))
            .all()
        ]
        farms = db.query(Farm).filter(Farm.owner_user_id.in_(shared_owners or ["__none__"]), Farm.archived_at.is_(None)).all()
        # Règle Section 23 : masquer les coordonnées GPS précises aux comptes coopératifs agrégés
        can_see_exact = False
    else:
        farms = []
        can_see_exact = False

    farm_map = {f.id: f for f in farms}
    plots = db.query(Plot).filter(Plot.farm_id.in_(list(farm_map.keys()) or ["__none__"]), Plot.archived_at.is_(None)).all()
    items = []
    for p in plots:
        f = farm_map[p.farm_id]
        items.append(
            {
                "plot_id": p.id,
                "plot_name": p.name,
                "farm_name": f.name,
                "region": f.region,
                "area_value": str(p.area_value),
                "area_unit": p.area_unit,
                "location_mode": p.location_mode if can_see_exact else "masked_region_only",
                "approx_lat": float(p.approx_lat) if (can_see_exact and p.approx_lat is not None) else None,
                "approx_lon": float(p.approx_lon) if (can_see_exact and p.approx_lon is not None) else None,
                "boundary_geojson": p.boundary_geojson if can_see_exact else None,
                "version": p.version,
            }
        )
    return {
        "privacy_notice": "Carte strictement privée (accès RBAC). Aucune parcelle n'est exposée publiquement.",
        "exact_coordinates_visible": can_see_exact,
        "items": items,
    }


# ==============================================================================
# 6. PRÉ-ANALYSE VISUELLE IA EXPÉRIMENTALE PRUDENTE (Sections 15–18 & Annexe 3)
# ==============================================================================

@router.post("/observations/{obs_id}/preanalysis")
def run_observation_preanalysis(
    obs_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    obs = assert_observation_access(db, user, obs_id, require_write=False)
    camp = db.get(Campaign, obs.campaign_id)
    asset = (
        db.query(MediaAsset)
        .filter(MediaAsset.observation_id == obs.id, MediaAsset.deleted_at.is_(None))
        .order_by(MediaAsset.created_at.desc())
        .first()
    )
    clips = (
        db.query(ObservationClip)
        .filter(ObservationClip.observation_id == obs.id, ObservationClip.deleted_at.is_(None))
        .all()
    )
    video_count = sum(1 for c in clips if c.media_kind == "video")
    audio_count = sum(1 for c in clips if c.media_kind == "audio")
    img_bytes = read_private_media(asset.object_key) if asset else None
    return run_experimental_quality_and_abstention(
        obs.id,
        image_bytes=img_bytes,
        symptoms=obs.symptoms or [],
        crop_name=camp.crop_name if camp else None,
        video_clips_count=video_count,
        audio_clips_count=audio_count,
    )


# ==============================================================================
# 6b. CLIPS VIDÉO COURTS & NOTES AUDIO TERRAIN (v4.0 — Consentement + URL signée)
# ==============================================================================

@router.get("/observations/{obs_id}/clips", response_model=List[ObservationClipOut])
def list_observation_clips(
    obs_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> List[ObservationClipOut]:
    assert_observation_access(db, user, obs_id, require_write=False)
    rows = (
        db.query(ObservationClip)
        .filter(ObservationClip.observation_id == obs_id, ObservationClip.deleted_at.is_(None))
        .order_by(ObservationClip.created_at.asc())
        .all()
    )
    return [ObservationClipOut.model_validate(r) for r in rows]


@router.post("/observations/{obs_id}/clips", response_model=ObservationClipOut, status_code=status.HTTP_201_CREATED)
async def upload_observation_clip(
    obs_id: str,
    file: UploadFile = File(...),
    duration_seconds: Optional[int] = Form(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ObservationClipOut:
    obs = assert_observation_access(db, user, obs_id, require_write=True)
    consent = has_active_consent(db, user.id, "photo_storage")
    if not consent:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Consentement 'photo_storage' requis avant d'enregistrer une vidéo ou une note vocale.",
        )
    raw_bytes = await file.read()
    media_kind, canonical_mime, ext = validate_media_clip(raw_bytes, file.content_type or "")
    object_key = store_private_clip(raw_bytes, ext)

    clip = ObservationClip(
        observation_id=obs.id,
        uploaded_by=user.id,
        media_kind=media_kind,
        object_key=object_key,
        mime_type=canonical_mime,
        size_bytes=len(raw_bytes),
        duration_seconds=duration_seconds if (duration_seconds is not None and duration_seconds >= 0) else None,
        consent_record_id=consent.id,
    )
    db.add(clip)
    db.commit()
    db.refresh(clip)
    return ObservationClipOut.model_validate(clip)


@router.get("/clips/{clip_id}/signed-url")
def get_signed_clip_url(
    clip_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    clip = db.get(ObservationClip, clip_id)
    if not clip or clip.deleted_at is not None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Clip introuvable.")
    assert_observation_access(db, user, clip.observation_id, require_write=False)
    url, ttl = build_signed_clip_url(clip.id, user.id)
    return {"url": url, "expires_in_seconds": ttl, "media_kind": clip.media_kind, "mime_type": clip.mime_type}


@router.get("/clips/{clip_id}/download")
def download_signed_clip(
    clip_id: str,
    uid: str = Query(...),
    exp: int = Query(...),
    sig: str = Query(...),
    db: Session = Depends(get_db),
) -> Response:
    check_signed_media_params(clip_id, "clip", uid, exp, sig)
    clip = db.get(ObservationClip, clip_id)
    if not clip or clip.deleted_at is not None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Clip introuvable.")
    content = read_private_media(clip.object_key)
    return Response(content=content, media_type=clip.mime_type, headers={"Cache-Control": "private, max-age=60"})


@router.delete("/clips/{clip_id}", status_code=status.HTTP_204_NO_CONTENT, response_class=Response)
def delete_observation_clip(
    clip_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    clip = db.get(ObservationClip, clip_id)
    if not clip or clip.deleted_at is not None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Clip introuvable.")
    assert_observation_access(db, user, clip.observation_id, require_write=True)
    delete_private_clip(clip.object_key)
    clip.deleted_at = utcnow()
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# ==============================================================================
# 7. PLUVIOMÉTRIE RÉELLE MESURÉE AU CHAMP & GUIDES DE PRÉVENTION (Maïs, Arachide, etc.)
# ==============================================================================

@router.get("/plots/{plot_id}/rainfall-logs", response_model=List[RainfallLogOut])
def list_rainfall_logs(
    plot_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> List[RainfallLogOut]:
    assert_plot_access(db, user, plot_id, require_write=False)
    rows = (
        db.query(RainfallLog)
        .filter(RainfallLog.plot_id == plot_id)
        .order_by(RainfallLog.recorded_date.desc(), RainfallLog.created_at.desc())
        .all()
    )
    return [RainfallLogOut.model_validate(r) for r in rows]


@router.post("/plots/{plot_id}/rainfall-logs", response_model=RainfallLogOut, status_code=status.HTTP_201_CREATED)
def create_rainfall_log(
    plot_id: str,
    payload: RainfallLogCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> RainfallLogOut:
    assert_plot_access(db, user, plot_id, require_write=True)
    rec = RainfallLog(
        plot_id=plot_id,
        recorded_date=payload.recorded_date,
        measurement_source=payload.measurement_source,
        rainfall_mm=payload.rainfall_mm,
        intensity_label=payload.intensity_label,
        notes=payload.notes,
        created_by=user.id,
    )
    db.add(rec)
    db.commit()
    db.refresh(rec)
    return RainfallLogOut.model_validate(rec)


@router.get("/plots/{plot_id}/rainfall-summary")
def get_rainfall_summary(
    plot_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    """Calcule les cumuls pluviométriques réels (7j, 30j, total) uniquement sur les relevés enregistrés (sans rien inventer)."""
    from datetime import timedelta

    assert_plot_access(db, user, plot_id, require_write=False)
    today = utcnow().date()
    d7 = today - timedelta(days=7)
    d30 = today - timedelta(days=30)

    rows = (
        db.query(RainfallLog)
        .filter(RainfallLog.plot_id == plot_id)
        .order_by(RainfallLog.recorded_date.desc())
        .all()
    )
    measured_rows = [r for r in rows if r.rainfall_mm is not None]
    sum_7d = round(sum(float(r.rainfall_mm) for r in measured_rows if r.recorded_date >= d7), 1)
    sum_30d = round(sum(float(r.rainfall_mm) for r in measured_rows if r.recorded_date >= d30), 1)
    sum_all = round(sum(float(r.rainfall_mm) for r in measured_rows), 1)
    last_rain = next((r for r in rows if (r.rainfall_mm or 0) > 0 or r.intensity_label != "aucune"), None)
    days_since_rain = (today - last_rain.recorded_date).days if last_rain else None

    vigilance_note = (
        "Aucun relevé de pluie enregistré sur cette parcelle pour le moment. "
        "Notez vos mesures au pluviomètre (en mm) ou vos observations pour suivre le cumul réel."
    )
    if last_rain:
        if days_since_rain is not None and days_since_rain >= 10:
            vigilance_note = (
                f"Vigilance hydrique : {days_since_rain} jours depuis le dernier relevé de pluie saisi. "
                "Vérifier l'humidité du sol au champ (particulièrement sensible en floraison du maïs ou formation des gousses d'arachide)."
            )
        elif sum_7d >= 80:
            vigilance_note = (
                f"Cumul élevé mesuré sur 7 jours ({sum_7d} mm) : surveiller le drainage de la parcelle "
                "et éviter tout travail du sol en conditions détrempées."
            )
        else:
            vigilance_note = (
                f"Dernier relevé le {last_rain.recorded_date.isoformat()} — Cumul mesuré 7j : {sum_7d} mm, 30j : {sum_30d} mm."
            )

    return {
        "plot_id": plot_id,
        "data_kind": "pluie_mesuree_parcelle",
        "records_count": len(rows),
        "measured_mm_records_count": len(measured_rows),
        "cumulative_7d_mm": sum_7d,
        "cumulative_30d_mm": sum_30d,
        "cumulative_total_mm": sum_all,
        "last_rain_date": last_rain.recorded_date.isoformat() if last_rain else None,
        "days_since_last_rain": days_since_rain,
        "vigilance_note": vigilance_note,
        "separation_notice": "Ces valeurs reflètent uniquement vos relevés mesurés/observés au champ, distincts des prévisions météo régionales.",
    }


@router.get("/prevention/guides")
def list_prevention_guides(
    crop: Optional[str] = Query(default=None),
    _user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    guides = get_prevention_guides(crop)
    return {
        "country_code": "TD",
        "safety_policy": "Orientation préventive et conduite prudente uniquement — aucune prescription automatique de pesticide ou de dosage.",
        "items": guides,
    }


@router.get("/public/prevention/guides")
def list_public_prevention_guides(
    crop: Optional[str] = Query(default=None),
) -> Dict[str, Any]:
    """Guides pédagogiques publics de prévention culturale (aucune donnée personnelle ni privée)."""
    guides = get_prevention_guides(crop)
    return {
        "country_code": "TD",
        "safety_policy": "Orientation préventive et conduite prudente uniquement — aucune prescription automatique de pesticide ou de dosage.",
        "items": guides,
    }


# ==============================================================================
# 8. AUDIT DE SUPERFICIE PAR POLYGONE SUR CARTE (Area Audit — Section 11 & 23)
# ==============================================================================

def _geodesic_polygon_area_m2(points: List[Dict[str, float]]) -> float:
    """Calcule la superficie sphérique (en m²) d'un polygone GPS (formule de Chamberlain/Duquette)."""
    import math

    if len(points) < 3:
        return 0.0
    radius = 6_378_137.0
    total = 0.0
    n = len(points)
    for i in range(n):
        p1 = points[i]
        p2 = points[(i + 1) % n]
        lon1, lat1 = math.radians(p1["lon"]), math.radians(p1["lat"])
        lon2, lat2 = math.radians(p2["lon"]), math.radians(p2["lat"])
        total += (lon2 - lon1) * (2.0 + math.sin(lat1) + math.sin(lat2))
    return abs(total * radius * radius / 2.0)


@router.put("/plots/{plot_id}/polygon-audit")
def save_plot_polygon_audit(
    plot_id: str,
    payload: PlotPolygonAuditRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    from decimal import Decimal, ROUND_HALF_UP

    plot = assert_plot_access(db, user, plot_id, require_write=True)
    farm = db.get(Farm, plot.farm_id)
    if not farm or not has_active_consent(db, farm.owner_user_id, "gps_location"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Consentement 'gps_location' requis pour enregistrer un polygone GPS sur la parcelle.",
        )
    if payload.base_version != plot.version:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"code": "CONFLICT_VERSION", "server_version": plot.version, "message": "Parcelle modifiée ailleurs."},
        )

    pts = [{"lat": p.lat, "lon": p.lon} for p in payload.points]
    area_m2 = round(_geodesic_polygon_area_m2(pts), 2)
    if area_m2 <= 0:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Polygone dégénéré (superficie nulle).")

    area_ha = (Decimal(str(area_m2)) / Decimal("10000")).quantize(Decimal("0.001"), rounding=ROUND_HALF_UP)
    if area_ha <= 0:
        area_ha = Decimal("0.001")

    # Centroïde approximatif pour affichage sur la carte privée
    avg_lat = round(sum(p["lat"] for p in pts) / len(pts), 4)
    avg_lon = round(sum(p["lon"] for p in pts) / len(pts), 4)

    db.add(
        PlotAreaHistory(
            plot_id=plot.id,
            old_area_value=plot.area_value,
            old_area_unit=plot.area_unit,
            new_area_value=area_ha,
            new_area_unit="ha",
            changed_by=user.id,
            reason=payload.reason or "Audit superficie par polygone",
        )
    )
    plot.area_value = area_ha
    plot.area_unit = "ha"
    plot.location_mode = "gps"
    plot.approx_lat = Decimal(str(avg_lat))
    plot.approx_lon = Decimal(str(avg_lon))
    plot.boundary_geojson = {"type": "Polygon", "points": pts, "area_m2": area_m2}
    plot.version += 1
    plot.updated_at = utcnow()
    db.commit()
    db.refresh(plot)
    return {
        "plot_id": plot.id,
        "version": plot.version,
        "area_m2": area_m2,
        "area_ha": float(area_ha),
        "centroid": {"lat": avg_lat, "lon": avg_lon},
        "points_count": len(pts),
    }


# ==============================================================================
# 9. GESTIONNAIRE DE TÂCHES AGRICOLES (Dashboard Pro)
# ==============================================================================

@router.get("/tasks", response_model=List[FarmTaskOut])
def list_farm_tasks(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> List[FarmTaskOut]:
    if user.role == "producteur":
        farm_ids = [f.id for f in db.query(Farm).filter(Farm.owner_user_id == user.id).all()]
    elif user.role == "agent":
        mandate_ids = [
            m.farm_id
            for m in db.query(AgentMandate)
            .filter(AgentMandate.agent_user_id == user.id, AgentMandate.status == "active", AgentMandate.revoked_at.is_(None))
            .all()
        ]
        own_ids = [f.id for f in db.query(Farm).filter(Farm.owner_user_id == user.id).all()]
        farm_ids = list(set(mandate_ids + own_ids))
    else:
        return []

    rows = (
        db.query(FarmTask)
        .filter(FarmTask.farm_id.in_(farm_ids or ["__none__"]))
        .order_by(FarmTask.due_date.asc(), FarmTask.created_at.desc())
        .all()
    )
    return [FarmTaskOut.model_validate(r) for r in rows]


@router.post("/tasks", response_model=FarmTaskOut, status_code=status.HTTP_201_CREATED)
def create_farm_task(
    payload: FarmTaskCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> FarmTaskOut:
    assert_farm_access(db, user, payload.farm_id, require_write=True)
    if payload.plot_id:
        assert_plot_access(db, user, payload.plot_id, require_write=False)
    task = FarmTask(
        farm_id=payload.farm_id,
        plot_id=payload.plot_id,
        title=payload.title.strip(),
        category=payload.category.strip(),
        assigned_to_name=payload.assigned_to_name.strip() if payload.assigned_to_name else user.full_name,
        due_date=payload.due_date,
        priority=payload.priority,
        status="todo",
        notes=payload.notes,
        created_by=user.id,
    )
    db.add(task)
    db.commit()
    db.refresh(task)
    return FarmTaskOut.model_validate(task)


@router.patch("/tasks/{task_id}", response_model=FarmTaskOut)
def update_farm_task(
    task_id: str,
    payload: FarmTaskUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> FarmTaskOut:
    task = db.get(FarmTask, task_id)
    if not task:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tâche introuvable.")
    assert_farm_access(db, user, task.farm_id, require_write=True)
    if payload.status is not None:
        task.status = payload.status
    if payload.priority is not None:
        task.priority = payload.priority
    if payload.assigned_to_name is not None:
        task.assigned_to_name = payload.assigned_to_name.strip()
    if payload.due_date is not None:
        task.due_date = payload.due_date
    if payload.notes is not None:
        task.notes = payload.notes
    task.updated_at = utcnow()
    db.commit()
    db.refresh(task)
    return FarmTaskOut.model_validate(task)

