"""Migration v4.0 : Clips vidéo courts et notes vocales terrain sur observations (observation_clips).

Revision ID: 20261127_0005
Revises: 20261127_0004
Create Date: 2026-11-27
"""
from __future__ import annotations

from alembic import op

from app.core.database import Base
from app.models import entities, v2_entities  # noqa: F401

revision = "20261127_0005"
down_revision = "20261127_0004"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    tbl = Base.metadata.tables["observation_clips"]
    Base.metadata.create_all(bind=bind, tables=[tbl])


def downgrade() -> None:
    bind = op.get_bind()
    tbl = Base.metadata.tables["observation_clips"]
    Base.metadata.drop_all(bind=bind, tables=[tbl])
