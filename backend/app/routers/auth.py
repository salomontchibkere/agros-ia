"""Endpoints authentification, sessions, profil et consentements granulaires (Sections 09 & 34)."""
from __future__ import annotations

from datetime import timedelta, timezone
from typing import Any, Dict, List

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response, status
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.core.rbac import get_current_user
from app.core.security import (
    create_access_token,
    generate_refresh_token,
    hash_ip,
    hash_password,
    hash_token,
    rate_limiter,
    utcnow,
    verify_password,
)
from app.models.entities import ConsentRecord, CountryConfig, User, UserSession
from app.routers.system import ensure_default_country
from app.schemas.api_schemas import (
    ConsentOut,
    ConsentUpdateRequest,
    LoginRequest,
    ProfileUpdateRequest,
    RefreshRequest,
    RegisterRequest,
    TokenResponse,
    UserPublic,
)
from app.services.audit_service import record_audit

router = APIRouter(tags=["auth"])


def _issue_session_tokens(db: Session, user: User, device_label: str | None) -> TokenResponse:
    settings = get_settings()
    raw_refresh = generate_refresh_token()
    session = UserSession(
        user_id=user.id,
        refresh_token_hash=hash_token(raw_refresh),
        device_label=device_label,
        expires_at=utcnow() + timedelta(days=settings.refresh_token_expire_days),
    )
    db.add(session)
    db.flush()
    access = create_access_token(user_id=user.id, role=user.role, session_id=session.id)
    return TokenResponse(
        access_token=access,
        refresh_token=raw_refresh,
        expires_in_seconds=settings.access_token_expire_minutes * 60,
        user=UserPublic.model_validate(user),
    )


@router.post("/auth/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, request: Request, db: Session = Depends(get_db)) -> TokenResponse:
    ip = request.client.host if request.client else "unknown"
    allowed, retry_after = rate_limiter.check(f"register:{ip}", max_requests=15, window_seconds=3600)
    if not allowed:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Trop d'inscriptions depuis cette adresse. Réessayez dans {retry_after} secondes.",
        )
    ensure_default_country(db)
    country = db.get(CountryConfig, payload.country_code.upper())
    if not country or not country.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Pays non activé. La plateforme est actuellement ouverte au Tchad (TD).",
        )

    filters = []
    if payload.phone:
        filters.append(User.phone == payload.phone.strip())
    if payload.email:
        filters.append(User.email == payload.email.strip().lower())
    existing = db.query(User).filter(or_(*filters)).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Un compte existe déjà avec ce numéro de téléphone ou ce courriel.",
        )

    # Sécurité : l'auto-inscription attribue toujours le rôle minimal 'producteur'.
    user = User(
        country_code=country.code,
        full_name=payload.full_name.strip(),
        phone=payload.phone.strip() if payload.phone else None,
        email=payload.email.strip().lower() if payload.email else None,
        password_hash=hash_password(payload.password),
        role="producteur",
        preferred_lang=payload.preferred_lang,
    )
    db.add(user)
    db.flush()

    consent_map = {
        "terms_privacy": payload.consents.terms_privacy,
        "photo_storage": payload.consents.photo_storage,
        "gps_location": payload.consents.gps_location,
        "coop_sharing": payload.consents.coop_sharing,
        "expert_review": payload.consents.expert_review,
    }
    for c_type, granted in consent_map.items():
        db.add(
            ConsentRecord(
                user_id=user.id,
                consent_type=c_type,
                policy_version=payload.consents.policy_version,
                granted=granted,
            )
        )

    tokens = _issue_session_tokens(db, user, "inscription")
    record_audit(
        db,
        actor_user_id=user.id,
        actor_role=user.role,
        action="user_registered",
        resource_type="user",
        resource_id=user.id,
        ip_hash=hash_ip(request.client.host if request.client else None),
    )
    db.commit()
    return tokens


@router.post("/auth/login", response_model=TokenResponse)
def login(payload: LoginRequest, request: Request, db: Session = Depends(get_db)) -> TokenResponse:
    ident = payload.identifier.strip()
    ip = request.client.host if request.client else "unknown"
    allowed, retry_after = rate_limiter.check(f"login:{ip}:{ident.lower()}", max_requests=5, window_seconds=900)
    if not allowed:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Trop de tentatives de connexion. Réessayez dans {retry_after} secondes.",
        )

    user = (
        db.query(User)
        .filter(or_(User.phone == ident, User.email == ident.lower()))
        .first()
    )
    if not user or not user.is_active or user.deleted_at is not None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Identifiants invalides.")

    now = utcnow()
    if user.locked_until:
        locked_until = user.locked_until
        if locked_until.tzinfo is None:
            locked_until = locked_until.replace(tzinfo=timezone.utc)
        if locked_until > now:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Compte temporairement verrouillé après plusieurs tentatives échouées.",
            )

    if not verify_password(payload.password, user.password_hash):
        user.failed_login_attempts += 1
        if user.failed_login_attempts >= 5:
            user.locked_until = now + timedelta(minutes=15)
        record_audit(
            db,
            actor_user_id=user.id,
            actor_role=user.role,
            action="login_failed",
            resource_type="user",
            resource_id=user.id,
            ip_hash=hash_ip(ip),
            outcome="failed",
        )
        db.commit()
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Identifiants invalides.")

    user.failed_login_attempts = 0
    user.locked_until = None
    tokens = _issue_session_tokens(db, user, payload.device_label)
    record_audit(
        db,
        actor_user_id=user.id,
        actor_role=user.role,
        action="login_success",
        resource_type="user",
        resource_id=user.id,
        ip_hash=hash_ip(ip),
    )
    db.commit()
    return tokens


@router.post("/auth/refresh", response_model=TokenResponse)
def refresh_tokens(payload: RefreshRequest, db: Session = Depends(get_db)) -> TokenResponse:
    r_hash = hash_token(payload.refresh_token)
    session = db.query(UserSession).filter(UserSession.refresh_token_hash == r_hash).first()
    if not session or session.revoked_at is not None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Session de rafraîchissement invalide.")
    expires_at = session.expires_at
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    if expires_at < utcnow():
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Session expirée.")

    user = db.get(User, session.user_id)
    if not user or not user.is_active or user.deleted_at is not None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Compte inactif.")

    # Rotation stricte du refresh token
    session.revoked_at = utcnow()
    tokens = _issue_session_tokens(db, user, session.device_label)
    db.commit()
    return tokens


@router.post("/auth/logout", status_code=status.HTTP_204_NO_CONTENT, response_class=Response)
def logout(
    request: Request,
    all_sessions: bool = Query(default=False, alias="all"),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    now = utcnow()
    if all_sessions:
        db.query(UserSession).filter(
            UserSession.user_id == user.id, UserSession.revoked_at.is_(None)
        ).update({"revoked_at": now})
    else:
        sid = getattr(request.state, "session_id", None)
        if sid:
            sess = db.get(UserSession, sid)
            if sess:
                sess.revoked_at = now
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/me")
def get_me(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> Dict[str, Any]:
    consents = (
        db.query(ConsentRecord)
        .filter(ConsentRecord.user_id == user.id, ConsentRecord.revoked_at.is_(None))
        .order_by(ConsentRecord.granted_at.desc())
        .all()
    )
    latest_by_type: Dict[str, ConsentOut] = {}
    for c in consents:
        if c.consent_type not in latest_by_type:
            latest_by_type[c.consent_type] = ConsentOut.model_validate(c)
    return {
        "user": UserPublic.model_validate(user).model_dump(),
        "consents": {k: v.model_dump() for k, v in latest_by_type.items()},
    }


@router.patch("/me", response_model=UserPublic)
def update_me(
    payload: ProfileUpdateRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> UserPublic:
    if payload.full_name is not None:
        user.full_name = payload.full_name.strip()
    if payload.preferred_lang is not None:
        user.preferred_lang = payload.preferred_lang
    if payload.organization is not None:
        user.organization = payload.organization.strip()
    user.updated_at = utcnow()
    db.commit()
    db.refresh(user)
    return UserPublic.model_validate(user)


@router.get("/me/consents", response_model=List[ConsentOut])
def list_consents(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> List[ConsentOut]:
    rows = (
        db.query(ConsentRecord)
        .filter(ConsentRecord.user_id == user.id)
        .order_by(ConsentRecord.granted_at.desc())
        .all()
    )
    return [ConsentOut.model_validate(r) for r in rows]


@router.post("/me/consents", response_model=ConsentOut, status_code=status.HTTP_201_CREATED)
def upsert_consent(
    payload: ConsentUpdateRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ConsentOut:
    now = utcnow()
    db.query(ConsentRecord).filter(
        ConsentRecord.user_id == user.id,
        ConsentRecord.consent_type == payload.consent_type,
        ConsentRecord.revoked_at.is_(None),
    ).update({"revoked_at": now})

    rec = ConsentRecord(
        user_id=user.id,
        consent_type=payload.consent_type,
        policy_version=payload.policy_version,
        granted=payload.granted,
        granted_at=now,
        revoked_at=None if payload.granted else now,
    )
    db.add(rec)
    record_audit(
        db,
        actor_user_id=user.id,
        actor_role=user.role,
        action="consent_updated",
        resource_type="consent",
        resource_id=payload.consent_type,
        justification=f"granted={payload.granted}",
    )
    db.commit()
    db.refresh(rec)
    return ConsentOut.model_validate(rec)


@router.delete("/me", status_code=status.HTTP_202_ACCEPTED)
def delete_my_account(
    request: Request,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Dict[str, str]:
    now = utcnow()
    user.is_active = False
    user.deleted_at = now
    db.query(UserSession).filter(UserSession.user_id == user.id, UserSession.revoked_at.is_(None)).update(
        {"revoked_at": now}
    )
    record_audit(
        db,
        actor_user_id=user.id,
        actor_role=user.role,
        action="account_closed",
        resource_type="user",
        resource_id=user.id,
        ip_hash=hash_ip(request.client.host if request.client else None),
    )
    db.commit()
    return {"status": "account_closed", "message": "Compte désactivé et toutes les sessions ont été révoquées."}

