"""Endpoints Carnet d'événements, Observations, Médias privés et Revue Agronome (Sections 13, 14, 16, 32)."""
from __future__ import annotations

from datetime import date
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, File, HTTPException, Query, Response, UploadFile, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.rbac import (
    assert_campaign_access,
    assert_observation_access,
    get_current_user,
    has_active_consent,
    require_roles,
)
from app.core.security import utcnow
from app.models.entities import (
    AgronomistReview,
    Campaign,
    EventHistory,
    Farm,
    MediaAsset,
    Observation,
    ObservationHistory,
    Plot,
    PlotEvent,
    User,
)
from app.models.v2_entities import Notification
from app.schemas.api_schemas import (
    AgronomistReviewCreate,
    AgronomistReviewOut,
    EventCreate,
    EventOut,
    EventUpdate,
    MediaAssetOut,
    ObservationCreate,
    ObservationOut,
    ObservationUpdate,
)
from app.services.ai_port import get_preanalysis_adapter
from app.services.media_service import (
    build_signed_media_url,
    check_signed_media_params,
    delete_private_media,
    read_private_media,
    sanitize_and_compress_image,
    store_private_media,
)

router = APIRouter(tags=["notebook_observations_reviews"])


def _serialize_observation(db: Session, obs: Observation) -> ObservationOut:
    media_rows = (
        db.query(MediaAsset)
        .filter(MediaAsset.observation_id == obs.id, MediaAsset.deleted_at.is_(None))
        .order_by(MediaAsset.created_at.asc())
        .all()
    )
    review_rows = (
        db.query(AgronomistReview)
        .filter(
            AgronomistReview.observation_id == obs.id,
            AgronomistReview.review_status == "published",
        )
        .order_by(AgronomistReview.created_at.desc())
        .all()
    )
    ai_info = get_preanalysis_adapter().evaluate(obs.id)
    out = ObservationOut.model_validate(obs)
    out.media = [MediaAssetOut.model_validate(m) for m in media_rows]
    out.agronomist_reviews = [AgronomistReviewOut.model_validate(r) for r in review_rows]
    out.ai_preanalysis = ai_info
    return out


# --- Carnet d'événements ---

@router.get("/campaigns/{campaign_id}/events", response_model=List[EventOut])
def list_events(
    campaign_id: str,
    event_type: Optional[str] = Query(default=None),
    date_from: Optional[date] = Query(default=None),
    date_to: Optional[date] = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> List[EventOut]:
    assert_campaign_access(db, user, campaign_id, require_write=False, allow_agronomist_if_shared=True)
    q = db.query(PlotEvent).filter(PlotEvent.campaign_id == campaign_id)
    if event_type:
        q = q.filter(PlotEvent.event_type == event_type)
    if date_from:
        q = q.filter(PlotEvent.event_date >= date_from)
    if date_to:
        q = q.filter(PlotEvent.event_date <= date_to)
    rows = q.order_by(PlotEvent.event_date.desc(), PlotEvent.created_at.desc()).all()
    return [EventOut.model_validate(e) for e in rows]


@router.post("/campaigns/{campaign_id}/events", response_model=EventOut, status_code=status.HTTP_201_CREATED)
def create_event(
    campaign_id: str,
    payload: EventCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> EventOut:
    assert_campaign_access(db, user, campaign_id, require_write=True)
    evt = PlotEvent(
        campaign_id=campaign_id,
        event_type=payload.event_type,
        event_date=payload.event_date,
        date_precision=payload.date_precision,
        quantity=payload.quantity,
        quantity_unit=payload.quantity_unit,
        input_name=payload.input_name,
        notes=payload.notes,
        created_by=user.id,
    )
    db.add(evt)
    db.commit()
    db.refresh(evt)
    return EventOut.model_validate(evt)


@router.patch("/events/{event_id}", response_model=EventOut)
def update_event(
    event_id: str,
    payload: EventUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> EventOut:
    evt = db.get(PlotEvent, event_id)
    if not evt:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Événement introuvable.")
    assert_campaign_access(db, user, evt.campaign_id, require_write=True)
    if payload.base_version != evt.version:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"code": "CONFLICT_VERSION", "server_version": evt.version},
        )

    db.add(
        EventHistory(
            event_id=evt.id,
            version_before=evt.version,
            snapshot_json={
                "event_date": evt.event_date.isoformat(),
                "quantity": str(evt.quantity) if evt.quantity is not None else None,
                "quantity_unit": evt.quantity_unit,
                "input_name": evt.input_name,
                "notes": evt.notes,
                "is_cancelled": evt.is_cancelled,
            },
            changed_by=user.id,
            change_reason=payload.change_reason,
        )
    )

    if payload.event_date is not None:
        evt.event_date = payload.event_date
    if payload.quantity is not None:
        evt.quantity = payload.quantity
    if payload.quantity_unit is not None:
        evt.quantity_unit = payload.quantity_unit
    if payload.input_name is not None:
        evt.input_name = payload.input_name
    if payload.notes is not None:
        evt.notes = payload.notes
    if payload.is_cancelled is not None:
        evt.is_cancelled = payload.is_cancelled
        evt.cancel_reason = payload.change_reason
    evt.version += 1
    evt.updated_at = utcnow()
    db.commit()
    db.refresh(evt)
    return EventOut.model_validate(evt)


@router.get("/events/{event_id}/history")
def get_event_history(
    event_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> List[Dict[str, Any]]:
    evt = db.get(PlotEvent, event_id)
    if not evt:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Événement introuvable.")
    assert_campaign_access(db, user, evt.campaign_id, require_write=False)
    rows = (
        db.query(EventHistory)
        .filter(EventHistory.event_id == event_id)
        .order_by(EventHistory.changed_at.desc())
        .all()
    )
    return [
        {
            "id": r.id,
            "version_before": r.version_before,
            "snapshot": r.snapshot_json,
            "changed_by": r.changed_by,
            "change_reason": r.change_reason,
            "changed_at": r.changed_at.isoformat(),
        }
        for r in rows
    ]


# --- Observations (Constat != Diagnostic) ---

@router.get("/campaigns/{campaign_id}/observations", response_model=List[ObservationOut])
def list_observations(
    campaign_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> List[ObservationOut]:
    assert_campaign_access(db, user, campaign_id, require_write=False, allow_agronomist_if_shared=True)
    q = db.query(Observation).filter(Observation.campaign_id == campaign_id)
    if user.role == "agronome":
        q = q.filter(Observation.shared_for_review.is_(True))
    rows = q.order_by(Observation.observed_at.desc(), Observation.created_at.desc()).all()
    return [_serialize_observation(db, o) for o in rows]


@router.post("/campaigns/{campaign_id}/observations", response_model=ObservationOut, status_code=status.HTTP_201_CREATED)
def create_observation(
    campaign_id: str,
    payload: ObservationCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ObservationOut:
    assert_campaign_access(db, user, campaign_id, require_write=True)
    provenance = "CONSTAT_AGENT" if user.role == "agent" else "CONSTAT_UTILISATEUR"
    obs = Observation(
        campaign_id=campaign_id,
        observed_at=payload.observed_at,
        plant_part=payload.plant_part,
        symptoms=payload.symptoms,
        description=payload.description,
        extent=payload.extent,
        duration_text=payload.duration_text,
        evolution=payload.evolution,
        provenance=provenance,
        shared_for_review=payload.shared_for_review,
        created_by=user.id,
    )
    db.add(obs)
    db.commit()
    db.refresh(obs)
    return _serialize_observation(db, obs)


@router.get("/observations/{obs_id}", response_model=ObservationOut)
def get_observation(
    obs_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ObservationOut:
    obs = assert_observation_access(db, user, obs_id, require_write=False)
    return _serialize_observation(db, obs)


@router.patch("/observations/{obs_id}", response_model=ObservationOut)
def update_observation(
    obs_id: str,
    payload: ObservationUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ObservationOut:
    obs = assert_observation_access(db, user, obs_id, require_write=True)
    if payload.base_version != obs.version:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"code": "CONFLICT_VERSION", "server_version": obs.version},
        )
    db.add(
        ObservationHistory(
            observation_id=obs.id,
            version_before=obs.version,
            snapshot_json={
                "symptoms": obs.symptoms,
                "description": obs.description,
                "extent": obs.extent,
                "evolution": obs.evolution,
                "shared_for_review": obs.shared_for_review,
                "agent_note": obs.agent_note,
            },
            changed_by=user.id,
        )
    )
    if payload.symptoms is not None:
        obs.symptoms = payload.symptoms
    if payload.description is not None:
        obs.description = payload.description
    if payload.extent is not None:
        obs.extent = payload.extent
    if payload.duration_text is not None:
        obs.duration_text = payload.duration_text
    if payload.evolution is not None:
        obs.evolution = payload.evolution
    if payload.shared_for_review is not None:
        obs.shared_for_review = payload.shared_for_review
    if payload.agent_note is not None:
        if user.role != "agent":
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Seul un agent peut ajouter une note agent.")
        obs.agent_note = payload.agent_note
        obs.agent_note_by = user.id
        obs.agent_note_at = utcnow()
    obs.version += 1
    obs.updated_at = utcnow()
    db.commit()
    db.refresh(obs)
    return _serialize_observation(db, obs)


# --- Médias privés (Compression + Strip EXIF GPS + URL signée temporaire) ---

@router.post("/observations/{obs_id}/media", response_model=MediaAssetOut, status_code=status.HTTP_201_CREATED)
async def upload_observation_media(
    obs_id: str,
    file: UploadFile = File(...),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MediaAssetOut:
    obs = assert_observation_access(db, user, obs_id, require_write=True)
    consent = has_active_consent(db, user.id, "photo_storage")
    if not consent:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Consentement 'photo_storage' requis avant d'enregistrer une photo.",
        )

    raw_bytes = await file.read()
    clean_bytes, thumb_bytes, mime_type, width, height, ext = sanitize_and_compress_image(raw_bytes)
    object_key, thumb_key = store_private_media(clean_bytes, thumb_bytes, ext)

    asset = MediaAsset(
        observation_id=obs.id,
        uploaded_by=user.id,
        object_key=object_key,
        thumb_key=thumb_key,
        mime_type=mime_type,
        size_bytes=len(clean_bytes),
        width_px=width,
        height_px=height,
        quality_flag="ok",
        exif_stripped=True,
        consent_record_id=consent.id,
    )
    db.add(asset)
    db.commit()
    db.refresh(asset)
    return MediaAssetOut.model_validate(asset)


@router.get("/media/{media_id}/signed-url")
def get_signed_media_url(
    media_id: str,
    variant: str = Query(default="original"),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    asset = db.get(MediaAsset, media_id)
    if not asset or asset.deleted_at is not None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Média introuvable.")
    assert_observation_access(db, user, asset.observation_id, require_write=False)
    url, ttl = build_signed_media_url(asset.id, user.id, variant=variant)
    return {"url": url, "expires_in_seconds": ttl, "exif_stripped": asset.exif_stripped}


@router.get("/media/{media_id}/download")
def download_signed_media(
    media_id: str,
    variant: str = Query(default="original"),
    uid: str = Query(...),
    exp: int = Query(...),
    sig: str = Query(...),
    db: Session = Depends(get_db),
) -> Response:
    check_signed_media_params(media_id, variant, uid, exp, sig)
    asset = db.get(MediaAsset, media_id)
    if not asset or asset.deleted_at is not None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Média introuvable.")
    key = asset.thumb_key if variant == "thumb" else asset.object_key
    content = read_private_media(key)
    return Response(content=content, media_type=asset.mime_type, headers={"Cache-Control": "private, max-age=60"})


@router.delete("/media/{media_id}", status_code=status.HTTP_204_NO_CONTENT, response_class=Response)
def delete_media(
    media_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    asset = db.get(MediaAsset, media_id)
    if not asset or asset.deleted_at is not None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Média introuvable.")
    assert_observation_access(db, user, asset.observation_id, require_write=True)
    delete_private_media(asset.object_key, asset.thumb_key)
    asset.deleted_at = utcnow()
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# --- File de revue & Validation Agronome ---

@router.get("/reviews/queue", response_model=List[ObservationOut])
def agronomist_review_queue(
    user: User = Depends(require_roles("agronome")),
    db: Session = Depends(get_db),
) -> List[ObservationOut]:
    rows = (
        db.query(Observation)
        .filter(Observation.shared_for_review.is_(True))
        .order_by(Observation.created_at.desc())
        .all()
    )
    return [_serialize_observation(db, o) for o in rows]


@router.post(
    "/observations/{obs_id}/reviews",
    response_model=AgronomistReviewOut,
    status_code=status.HTTP_201_CREATED,
)
def create_agronomist_review(
    obs_id: str,
    payload: AgronomistReviewCreate,
    user: User = Depends(require_roles("agronome")),
    db: Session = Depends(get_db),
) -> AgronomistReviewOut:
    obs = assert_observation_access(db, user, obs_id, require_write=False)
    if not obs.shared_for_review:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Cette observation n'a pas été soumise pour revue agronomique.",
        )

    review = AgronomistReview(
        observation_id=obs.id,
        agronomist_user_id=user.id,
        organization=payload.organization.strip(),
        differential_hypotheses=[h.model_dump() for h in payload.differential_hypotheses],
        missing_data=payload.missing_data.strip(),
        uncertainty_level=payload.uncertainty_level,
        prudent_guidance=payload.prudent_guidance.strip(),
        limits_statement=payload.limits_statement.strip(),
        sources=payload.sources.strip() if payload.sources else None,
        review_status="published",
    )
    db.add(review)
    # Notification automatique traçable au propriétaire de l'exploitation
    camp = db.get(Campaign, obs.campaign_id)
    plot = db.get(Plot, camp.plot_id) if camp else None
    farm = db.get(Farm, plot.farm_id) if plot else None
    if farm and farm.owner_user_id != user.id:
        db.add(
            Notification(
                user_id=farm.owner_user_id,
                kind="revue_agronome",
                title=f"Nouvelle revue agronome ({payload.organization.strip()})",
                message=f"Avis publié sur votre observation ({obs.plant_part}) — Incertitude : {payload.uncertainty_level}. Ouvrez Scanner & Télé-conseil pour consulter la conduite prudente.",
                source_label=f"Agronome • {payload.organization.strip()}",
                zone_label=farm.region,
            )
        )
    db.commit()
    db.refresh(review)
    return AgronomistReviewOut.model_validate(review)

