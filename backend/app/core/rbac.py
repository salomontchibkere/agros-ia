"""Contrôle d'accès RBAC strict côté serveur & vérification de mandats/consentements (Section 10 & Annexe 5)."""
from __future__ import annotations

from typing import Optional

import jwt
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import decode_access_token, hash_ip, utcnow
from app.models.entities import (
    AgentMandate,
    Campaign,
    ConsentRecord,
    CoopMembership,
    Farm,
    Observation,
    Plot,
    User,
    UserSession,
)
from app.services.audit_service import record_audit

bearer_scheme = HTTPBearer(auto_error=False)


def get_current_user(
    request: Request,
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    if not credentials or credentials.scheme.lower() != "bearer":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentification requise.")
    try:
        payload = decode_access_token(credentials.credentials)
    except jwt.PyJWTError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Jeton invalide ou expiré.")

    user_id = payload.get("sub")
    session_id = payload.get("sid")
    if not user_id or not session_id:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Jeton malformé.")

    session = db.get(UserSession, session_id)
    if not session or session.user_id != user_id or session.revoked_at is not None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Session révoquée ou invalide.")
    expires_at = session.expires_at
    if expires_at.tzinfo is None:
        from datetime import timezone
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    if expires_at < utcnow():
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Session expirée.")

    user = db.get(User, user_id)
    if not user or not user.is_active or user.deleted_at is not None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Compte inactif.")

    request.state.user_id = user.id
    request.state.user_role = user.role
    request.state.session_id = session.id
    return user


def require_roles(*allowed_roles: str):
    def _dep(request: Request, user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> User:
        if user.role not in allowed_roles:
            record_audit(
                db,
                actor_user_id=user.id,
                actor_role=user.role,
                action="rbac_denied",
                resource_type="endpoint",
                resource_id=request.url.path,
                outcome="denied",
                ip_hash=hash_ip(request.client.host if request.client else None),
            )
            db.commit()
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Permission insuffisante pour cette action.")
        return user

    return _dep


def has_active_consent(db: Session, user_id: str, consent_type: str) -> Optional[ConsentRecord]:
    return (
        db.query(ConsentRecord)
        .filter(
            ConsentRecord.user_id == user_id,
            ConsentRecord.consent_type == consent_type,
            ConsentRecord.granted.is_(True),
            ConsentRecord.revoked_at.is_(None),
        )
        .order_by(ConsentRecord.granted_at.desc())
        .first()
    )


def has_active_agent_mandate(db: Session, agent_user_id: str, farm_id: str, require_write: bool = False) -> bool:
    q = db.query(AgentMandate).filter(
        AgentMandate.agent_user_id == agent_user_id,
        AgentMandate.farm_id == farm_id,
        AgentMandate.status == "active",
        AgentMandate.revoked_at.is_(None),
    )
    if require_write:
        q = q.filter(AgentMandate.can_write.is_(True))
    return q.first() is not None


def can_access_farm(db: Session, user: User, farm: Farm, require_write: bool = False) -> bool:
    if user.role == "producteur":
        return farm.owner_user_id == user.id
    if user.role == "agent":
        if farm.owner_user_id == user.id:
            return True
        return has_active_agent_mandate(db, user.id, farm.id, require_write=require_write)
    if user.role == "coop_admin" and not require_write:
        # Un responsable coopérative ne voit une exploitation que si le propriétaire est membre actif
        # d'une de ses coopératives AVEC share_plots=True.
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
        if not admin_coops:
            return False
        shared = (
            db.query(CoopMembership)
            .filter(
                CoopMembership.cooperative_id.in_(admin_coops),
                CoopMembership.user_id == farm.owner_user_id,
                CoopMembership.status == "active",
                CoopMembership.share_plots.is_(True),
            )
            .first()
        )
        return shared is not None
    # Note Annexe 5 : le rôle admin technique n'a PAS accès libre aux exploitations privées.
    return False


def assert_farm_access(db: Session, user: User, farm_id: str, require_write: bool = False) -> Farm:
    farm = db.get(Farm, farm_id)
    if not farm:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Exploitation introuvable.")
    if not can_access_farm(db, user, farm, require_write=require_write):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Accès non autorisé à cette exploitation.")
    return farm


def assert_plot_access(db: Session, user: User, plot_id: str, require_write: bool = False) -> Plot:
    plot = db.get(Plot, plot_id)
    if not plot:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Parcelle introuvable.")
    farm = db.get(Farm, plot.farm_id)
    if not farm or not can_access_farm(db, user, farm, require_write=require_write):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Accès non autorisé à cette parcelle.")
    return plot


def assert_campaign_access(
    db: Session, user: User, campaign_id: str, require_write: bool = False, allow_agronomist_if_shared: bool = False
) -> Campaign:
    campaign = db.get(Campaign, campaign_id)
    if not campaign:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Campagne introuvable.")
    plot = db.get(Plot, campaign.plot_id)
    farm = db.get(Farm, plot.farm_id) if plot else None
    if farm and can_access_farm(db, user, farm, require_write=require_write):
        return campaign
    if allow_agronomist_if_shared and not require_write and user.role == "agronome":
        shared_obs = (
            db.query(Observation)
            .filter(Observation.campaign_id == campaign.id, Observation.shared_for_review.is_(True))
            .first()
        )
        if shared_obs is not None:
            return campaign
    raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Accès non autorisé à cette campagne.")


def assert_observation_access(
    db: Session, user: User, observation_id: str, require_write: bool = False
) -> Observation:
    obs = db.get(Observation, observation_id)
    if not obs:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Observation introuvable.")
    if user.role == "agronome" and not require_write:
        if obs.shared_for_review:
            return obs
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Observation privée non soumise pour revue.")
    assert_campaign_access(db, user, obs.campaign_id, require_write=require_write)
    return obs

