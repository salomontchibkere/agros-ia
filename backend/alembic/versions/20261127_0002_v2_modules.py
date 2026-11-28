"""Migration v2.0 : Sols/Eau, Bibliothèque validée, Notifications, Visites et Télé-conseil.

Revision ID: 20261127_0002
Revises: 20261126_0001
Create Date: 2026-11-27
"""
from __future__ import annotations

from alembic import op

from app.core.database import Base
from app.models import v2_entities  # noqa: F401

revision = "20261127_0002"
down_revision = "20261126_0001"
branch_labels = None
depends_on = None

V2_TABLES = [
    "soil_measurements",
    "irrigation_logs",
    "knowledge_articles",
    "notifications",
    "notification_preferences",
    "field_visits",
    "observation_messages",
]


def upgrade() -> None:
    bind = op.get_bind()
    tables = [Base.metadata.tables[name] for name in V2_TABLES if name in Base.metadata.tables]
    Base.metadata.create_all(bind=bind, tables=tables)


def downgrade() -> None:
    bind = op.get_bind()
    tables = [Base.metadata.tables[name] for name in reversed(V2_TABLES) if name in Base.metadata.tables]
    Base.metadata.drop_all(bind=bind, tables=tables)

