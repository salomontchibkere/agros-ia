"""Migration initiale AGROSMART AI MVP v1 (21 tables).

Revision ID: 20261126_0001
Revises:
Create Date: 2026-11-26
"""
from __future__ import annotations

from alembic import op

from app.core.database import Base
from app.models import entities  # noqa: F401

revision = "20261126_0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    Base.metadata.create_all(bind=bind)


def downgrade() -> None:
    bind = op.get_bind()
    Base.metadata.drop_all(bind=bind)

