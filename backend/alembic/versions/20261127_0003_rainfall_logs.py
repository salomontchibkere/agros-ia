"""Migration v2.1 : Relevés pluviométriques réels de parcelle (Section 19).

Revision ID: 20261127_0003
Revises: 20261127_0002
Create Date: 2026-11-27
"""
from __future__ import annotations

from alembic import op

from app.core.database import Base
from app.models import v2_entities  # noqa: F401

revision = "20261127_0003"
down_revision = "20261127_0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    tbl = Base.metadata.tables["rainfall_logs"]
    Base.metadata.create_all(bind=bind, tables=[tbl])


def downgrade() -> None:
    bind = op.get_bind()
    tbl = Base.metadata.tables["rainfall_logs"]
    Base.metadata.drop_all(bind=bind, tables=[tbl])

