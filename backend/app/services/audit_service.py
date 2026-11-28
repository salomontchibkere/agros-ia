"""Service de journalisation d'audit append-only (Sections 10, 33, 35)."""
from __future__ import annotations

from typing import Optional

from sqlalchemy.orm import Session

from app.models.entities import AuditLog


def record_audit(
    db: Session,
    *,
    actor_user_id: Optional[str],
    actor_role: Optional[str],
    action: str,
    resource_type: str,
    resource_id: Optional[str] = None,
    justification: Optional[str] = None,
    ip_hash: Optional[str] = None,
    outcome: str = "success",
) -> AuditLog:
    entry = AuditLog(
        actor_user_id=actor_user_id,
        actor_role=actor_role,
        action=action,
        resource_type=resource_type,
        resource_id=resource_id,
        justification=justification,
        ip_hash=ip_hash,
        outcome=outcome,
    )
    db.add(entry)
    return entry

