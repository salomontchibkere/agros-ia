"""Migration v3.0 : Polygones facultatifs sur parcelles (boundary_geojson) et Gestionnaire de tâches (farm_tasks).

Revision ID: 20261127_0004
Revises: 20261127_0003
Create Date: 2026-11-27
"""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op
from sqlalchemy import inspect

from app.core.database import Base
from app.models import entities, v2_entities  # noqa: F401

revision = "20261127_0004"
down_revision = "20261127_0003"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    insp = inspect(bind)
    plot_cols = {c["name"] for c in insp.get_columns("plots")}
    if "boundary_geojson" not in plot_cols:
        op.add_column("plots", sa.Column("boundary_geojson", sa.JSON(), nullable=True))
    tbl = Base.metadata.tables["farm_tasks"]
    Base.metadata.create_all(bind=bind, tables=[tbl])


def downgrade() -> None:
    bind = op.get_bind()
    tbl = Base.metadata.tables["farm_tasks"]
    Base.metadata.drop_all(bind=bind, tables=[tbl])
    insp = inspect(bind)
    plot_cols = {c["name"] for c in insp.get_columns("plots")}
    if "boundary_geojson" in plot_cols:
        with op.batch_alter_table("plots") as batch_op:
            batch_op.drop_column("boundary_geojson")

