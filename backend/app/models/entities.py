"""Modèles SQLAlchemy 2 — Les 21 tables du modèle de données AGROSMART AI (Section 29)."""
from __future__ import annotations

import uuid
from datetime import date, datetime, timezone
from decimal import Decimal
from typing import Any, Dict, List, Optional

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    JSON,
    Numeric,
    SmallInteger,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

JSONType = JSON().with_variant(JSONB, "postgresql")


def _uuid_str() -> str:
    return str(uuid.uuid4())


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class CountryConfig(Base):
    __tablename__ = "country_config"

    code: Mapped[str] = mapped_column(String(2), primary_key=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    timezone: Mapped[str] = mapped_column(String(64), nullable=False)
    default_lang: Mapped[str] = mapped_column(String(10), nullable=False, default="fr")
    allowed_units: Mapped[List[str]] = mapped_column(JSONType, nullable=False)
    regions: Mapped[List[str]] = mapped_column(JSONType, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    validated_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)


class User(Base):
    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint("phone IS NOT NULL OR email IS NOT NULL", name="ck_users_contact_required"),
        CheckConstraint(
            "role IN ('producteur','agent','agronome','coop_admin','admin')",
            name="ck_users_valid_role",
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    country_code: Mapped[str] = mapped_column(String(2), ForeignKey("country_config.code"), nullable=False, default="TD")
    full_name: Mapped[str] = mapped_column(String(150), nullable=False)
    phone: Mapped[Optional[str]] = mapped_column(String(32), unique=True, nullable=True, index=True)
    email: Mapped[Optional[str]] = mapped_column(String(255), unique=True, nullable=True, index=True)
    password_hash: Mapped[str] = mapped_column(Text, nullable=False)
    role: Mapped[str] = mapped_column(String(20), nullable=False, default="producteur")
    organization: Mapped[Optional[str]] = mapped_column(String(150), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    failed_login_attempts: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=0)
    locked_until: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    preferred_lang: Mapped[str] = mapped_column(String(10), nullable=False, default="fr")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow, onupdate=_utcnow)
    deleted_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)


class UserSession(Base):
    __tablename__ = "user_sessions"
    __table_args__ = (Index("ix_user_sessions_user_revoked", "user_id", "revoked_at"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    refresh_token_hash: Mapped[str] = mapped_column(String(128), unique=True, nullable=False)
    device_label: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    revoked_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)


class ConsentRecord(Base):
    __tablename__ = "consent_records"
    __table_args__ = (
        CheckConstraint(
            "consent_type IN ('terms_privacy','photo_storage','gps_location','coop_sharing','expert_review')",
            name="ck_consents_valid_type",
        ),
        Index("ix_consents_user_type", "user_id", "consent_type"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    consent_type: Mapped[str] = mapped_column(String(32), nullable=False)
    policy_version: Mapped[str] = mapped_column(String(32), nullable=False, default="2026-11-v1")
    granted: Mapped[bool] = mapped_column(Boolean, nullable=False)
    granted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)
    revoked_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    metadata_json: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSONType, nullable=True)


class Cooperative(Base):
    __tablename__ = "cooperatives"
    __table_args__ = (Index("ix_coops_country_region", "country_code", "region"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    country_code: Mapped[str] = mapped_column(String(2), ForeignKey("country_config.code"), nullable=False, default="TD")
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    region: Mapped[str] = mapped_column(String(100), nullable=False)
    created_by: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)


class CoopMembership(Base):
    __tablename__ = "coop_memberships"
    __table_args__ = (
        UniqueConstraint("cooperative_id", "user_id", name="uq_coop_membership_user"),
        CheckConstraint("status IN ('invited','active','revoked')", name="ck_coop_membership_status"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    cooperative_id: Mapped[str] = mapped_column(String(36), ForeignKey("cooperatives.id", ondelete="CASCADE"), nullable=False)
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    member_role: Mapped[str] = mapped_column(String(20), nullable=False, default="member")
    share_aggregates: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    share_plots: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="active")
    joined_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)
    revoked_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)


class Farm(Base):
    __tablename__ = "farms"
    __table_args__ = (Index("ix_farms_owner_archived", "owner_user_id", "archived_at"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    owner_user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    country_code: Mapped[str] = mapped_column(String(2), ForeignKey("country_config.code"), nullable=False, default="TD")
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    region: Mapped[str] = mapped_column(String(100), nullable=False)
    locality: Mapped[Optional[str]] = mapped_column(String(150), nullable=True)
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    archived_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow, onupdate=_utcnow)

    plots: Mapped[List["Plot"]] = relationship("Plot", back_populates="farm")


class AgentMandate(Base):
    __tablename__ = "agent_mandates"
    __table_args__ = (
        CheckConstraint("status IN ('active','revoked')", name="ck_agent_mandate_status"),
        Index("ix_mandates_agent_status", "agent_user_id", "status"),
        Index("ix_mandates_farm_status", "farm_id", "status"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    agent_user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    farm_id: Mapped[str] = mapped_column(String(36), ForeignKey("farms.id", ondelete="CASCADE"), nullable=False)
    cooperative_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("cooperatives.id"), nullable=True)
    granted_by: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    can_write: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="active")
    starts_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)
    revoked_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)


class Plot(Base):
    __tablename__ = "plots"
    __table_args__ = (
        CheckConstraint("area_value > 0", name="ck_plots_area_positive"),
        CheckConstraint("area_unit IN ('ha','m2','are')", name="ck_plots_area_unit"),
        CheckConstraint("location_mode IN ('none','manual_locality','approx_point','gps')", name="ck_plots_location_mode"),
        UniqueConstraint("farm_id", "code", name="uq_plots_farm_code"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    farm_id: Mapped[str] = mapped_column(String(36), ForeignKey("farms.id", ondelete="CASCADE"), nullable=False)
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    code: Mapped[str] = mapped_column(String(40), nullable=False)
    area_value: Mapped[Decimal] = mapped_column(Numeric(10, 3), nullable=False)
    area_unit: Mapped[str] = mapped_column(String(10), nullable=False, default="ha")
    local_unit_note: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    location_mode: Mapped[str] = mapped_column(String(24), nullable=False, default="none")
    locality_note: Mapped[Optional[str]] = mapped_column(String(150), nullable=True)
    approx_lat: Mapped[Optional[Decimal]] = mapped_column(Numeric(7, 4), nullable=True)
    approx_lon: Mapped[Optional[Decimal]] = mapped_column(Numeric(7, 4), nullable=True)
    gps_precision_m: Mapped[Optional[Decimal]] = mapped_column(Numeric(8, 2), nullable=True)
    boundary_geojson: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSONType, nullable=True)
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    archived_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow, onupdate=_utcnow)

    farm: Mapped["Farm"] = relationship("Farm", back_populates="plots")


class PlotAreaHistory(Base):
    __tablename__ = "plot_area_history"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    plot_id: Mapped[str] = mapped_column(String(36), ForeignKey("plots.id", ondelete="CASCADE"), nullable=False, index=True)
    old_area_value: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 3), nullable=True)
    old_area_unit: Mapped[Optional[str]] = mapped_column(String(10), nullable=True)
    new_area_value: Mapped[Decimal] = mapped_column(Numeric(10, 3), nullable=False)
    new_area_unit: Mapped[str] = mapped_column(String(10), nullable=False)
    changed_by: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    reason: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    changed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)


class Campaign(Base):
    __tablename__ = "campaigns"
    __table_args__ = (
        CheckConstraint("start_date_precision IN ('exact','approximate','unknown')", name="ck_campaigns_date_precision"),
        CheckConstraint("status IN ('active','closed','archived')", name="ck_campaigns_status"),
        Index("ix_campaigns_plot_status", "plot_id", "status"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    plot_id: Mapped[str] = mapped_column(String(36), ForeignKey("plots.id", ondelete="CASCADE"), nullable=False)
    crop_name: Mapped[str] = mapped_column(String(100), nullable=False)
    variety: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    start_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    start_date_precision: Mapped[str] = mapped_column(String(20), nullable=False, default="exact")
    start_date_label: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    end_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="active")
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    created_by: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow, onupdate=_utcnow)


class PlotEvent(Base):
    __tablename__ = "plot_events"
    __table_args__ = (
        CheckConstraint(
            "event_type IN ('semis','desherbage','irrigation','visite','intervention','intrant','recolte','autre')",
            name="ck_plot_events_type",
        ),
        Index("ix_plot_events_campaign_date", "campaign_id", "event_date"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    campaign_id: Mapped[str] = mapped_column(String(36), ForeignKey("campaigns.id", ondelete="CASCADE"), nullable=False)
    event_type: Mapped[str] = mapped_column(String(24), nullable=False)
    event_date: Mapped[date] = mapped_column(Date, nullable=False)
    date_precision: Mapped[str] = mapped_column(String(20), nullable=False, default="exact")
    quantity: Mapped[Optional[Decimal]] = mapped_column(Numeric(12, 3), nullable=True)
    quantity_unit: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    input_name: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    is_cancelled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    cancel_reason: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    created_by: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow, onupdate=_utcnow)


class EventHistory(Base):
    __tablename__ = "event_history"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    event_id: Mapped[str] = mapped_column(String(36), ForeignKey("plot_events.id", ondelete="CASCADE"), nullable=False, index=True)
    version_before: Mapped[int] = mapped_column(Integer, nullable=False)
    snapshot_json: Mapped[Dict[str, Any]] = mapped_column(JSONType, nullable=False)
    changed_by: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    change_reason: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    changed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)


class Observation(Base):
    __tablename__ = "observations"
    __table_args__ = (
        CheckConstraint(
            "plant_part IN ('feuille','tige','fruit_epi','racine','plante_entiere','sol_eau','autre')",
            name="ck_obs_plant_part",
        ),
        CheckConstraint(
            "extent IN ('quelques_plants','une_zone','majorite_parcelle','inconnue')",
            name="ck_obs_extent",
        ),
        CheckConstraint(
            "evolution IN ('stable','aggravation','amelioration','inconnue')",
            name="ck_obs_evolution",
        ),
        CheckConstraint(
            "provenance IN ('CONSTAT_UTILISATEUR','CONSTAT_AGENT')",
            name="ck_obs_provenance",
        ),
        Index("ix_obs_campaign_date", "campaign_id", "observed_at"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    campaign_id: Mapped[str] = mapped_column(String(36), ForeignKey("campaigns.id", ondelete="CASCADE"), nullable=False)
    observed_at: Mapped[date] = mapped_column(Date, nullable=False)
    plant_part: Mapped[str] = mapped_column(String(24), nullable=False)
    symptoms: Mapped[List[str]] = mapped_column(JSONType, nullable=False, default=list)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    extent: Mapped[str] = mapped_column(String(24), nullable=False, default="inconnue")
    duration_text: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    evolution: Mapped[str] = mapped_column(String(24), nullable=False, default="inconnue")
    provenance: Mapped[str] = mapped_column(String(32), nullable=False, default="CONSTAT_UTILISATEUR")
    shared_for_review: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    agent_note: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    agent_note_by: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("users.id"), nullable=True)
    agent_note_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_by: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow, onupdate=_utcnow)


class ObservationHistory(Base):
    __tablename__ = "observation_history"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    observation_id: Mapped[str] = mapped_column(String(36), ForeignKey("observations.id", ondelete="CASCADE"), nullable=False, index=True)
    version_before: Mapped[int] = mapped_column(Integer, nullable=False)
    snapshot_json: Mapped[Dict[str, Any]] = mapped_column(JSONType, nullable=False)
    changed_by: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    changed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)


class MediaAsset(Base):
    __tablename__ = "media_assets"
    __table_args__ = (
        CheckConstraint("mime_type IN ('image/jpeg','image/png','image/webp')", name="ck_media_mime"),
        CheckConstraint("exif_stripped IS TRUE", name="ck_media_exif_stripped"),
        CheckConstraint("size_bytes > 0 AND size_bytes <= 2097152", name="ck_media_size"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    observation_id: Mapped[str] = mapped_column(String(36), ForeignKey("observations.id", ondelete="CASCADE"), nullable=False, index=True)
    uploaded_by: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    object_key: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    thumb_key: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    mime_type: Mapped[str] = mapped_column(String(32), nullable=False)
    size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    width_px: Mapped[int] = mapped_column(Integer, nullable=False)
    height_px: Mapped[int] = mapped_column(Integer, nullable=False)
    quality_flag: Mapped[str] = mapped_column(String(24), nullable=False, default="ok")
    exif_stripped: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    consent_record_id: Mapped[str] = mapped_column(String(36), ForeignKey("consent_records.id"), nullable=False)
    deleted_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)


class AgronomistReview(Base):
    __tablename__ = "agronomist_reviews"
    __table_args__ = (
        CheckConstraint("uncertainty_level IN ('faible','moderee','elevee')", name="ck_review_uncertainty"),
        CheckConstraint("review_status IN ('draft','published','retracted')", name="ck_review_status"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    observation_id: Mapped[str] = mapped_column(String(36), ForeignKey("observations.id", ondelete="CASCADE"), nullable=False, index=True)
    agronomist_user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    organization: Mapped[str] = mapped_column(String(150), nullable=False)
    differential_hypotheses: Mapped[List[Dict[str, str]]] = mapped_column(JSONType, nullable=False)
    missing_data: Mapped[str] = mapped_column(Text, nullable=False)
    uncertainty_level: Mapped[str] = mapped_column(String(16), nullable=False)
    prudent_guidance: Mapped[str] = mapped_column(Text, nullable=False)
    limits_statement: Mapped[str] = mapped_column(Text, nullable=False)
    sources: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    review_status: Mapped[str] = mapped_column(String(16), nullable=False, default="published")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow, onupdate=_utcnow)


class WeatherCache(Base):
    __tablename__ = "weather_cache"
    __table_args__ = (
        UniqueConstraint("locality_code", "source_name", "data_kind", name="uq_weather_locality_source_kind"),
        CheckConstraint("data_kind IN ('forecast','observation','historical_estimate')", name="ck_weather_kind"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    country_code: Mapped[str] = mapped_column(String(2), ForeignKey("country_config.code"), nullable=False, default="TD")
    locality_code: Mapped[str] = mapped_column(String(32), nullable=False)
    locality_name: Mapped[str] = mapped_column(String(120), nullable=False)
    source_name: Mapped[str] = mapped_column(String(80), nullable=False)
    data_kind: Mapped[str] = mapped_column(String(24), nullable=False, default="forecast")
    resolution_note: Mapped[str] = mapped_column(String(255), nullable=False)
    fetched_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    payload_json: Mapped[Dict[str, Any]] = mapped_column(JSONType, nullable=False)


class SyncOperation(Base):
    __tablename__ = "sync_operations"
    __table_args__ = (Index("ix_sync_ops_user_time", "user_id", "processed_at"),)

    client_operation_id: Mapped[str] = mapped_column(String(36), primary_key=True)
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    entity_type: Mapped[str] = mapped_column(String(32), nullable=False)
    entity_id: Mapped[Optional[str]] = mapped_column(String(36), nullable=True)
    action: Mapped[str] = mapped_column(String(16), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False)
    response_status: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    response_body: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSONType, nullable=True)
    processed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)


class IncidentReport(Base):
    __tablename__ = "incident_reports"
    __table_args__ = (
        CheckConstraint("category IN ('agronomic_safety','security','privacy','technical')", name="ck_incident_cat"),
        CheckConstraint("severity IN ('low','medium','high','critical')", name="ck_incident_sev"),
        CheckConstraint("status IN ('open','investigating','resolved','dismissed')", name="ck_incident_status"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    reporter_user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    category: Mapped[str] = mapped_column(String(24), nullable=False)
    severity: Mapped[str] = mapped_column(String(16), nullable=False)
    target_entity_type: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    target_entity_id: Mapped[Optional[str]] = mapped_column(String(36), nullable=True)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="open")
    resolution_note: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    handled_by: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("users.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)
    resolved_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(BigInteger().with_variant(Integer, "sqlite"), primary_key=True, autoincrement=True)
    actor_user_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("users.id"), nullable=True)
    actor_role: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    action: Mapped[str] = mapped_column(String(80), nullable=False)
    resource_type: Mapped[str] = mapped_column(String(40), nullable=False)
    resource_id: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    justification: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    ip_hash: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    outcome: Mapped[str] = mapped_column(String(24), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)
