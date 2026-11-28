"""Entités v2/v3/v4 : Sols/Eau, Bibliothèque, Notifications, Visites, Télé-conseil, Pluviométrie, Tâches et Clips vidéo/audio."""
from __future__ import annotations

import uuid
from datetime import date, datetime, timezone
from decimal import Decimal
from typing import Any, Dict, List, Optional

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    JSON,
    Numeric,
    String,
    Text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base

JSONType = JSON().with_variant(JSONB, "postgresql")


def _uuid_str() -> str:
    return str(uuid.uuid4())


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class SoilMeasurement(Base):
    """Mesure sol provenant d'une source réelle (jamais inventée depuis une photo ordinaire — Section 22)."""

    __tablename__ = "soil_measurements"
    __table_args__ = (
        CheckConstraint(
            "source_type IN ('laboratoire','agent_qualifie','observation_declaree','capteur')",
            name="ck_soil_source_type",
        ),
        CheckConstraint("ph_value IS NULL OR (ph_value >= 0 AND ph_value <= 14)", name="ck_soil_ph_range"),
        Index("ix_soil_plot_date", "plot_id", "measured_at"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    plot_id: Mapped[str] = mapped_column(String(36), ForeignKey("plots.id", ondelete="CASCADE"), nullable=False)
    measured_at: Mapped[date] = mapped_column(Date, nullable=False)
    source_type: Mapped[str] = mapped_column(String(24), nullable=False)
    method_note: Mapped[str] = mapped_column(String(200), nullable=False)
    depth_cm: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    ph_value: Mapped[Optional[Decimal]] = mapped_column(Numeric(4, 2), nullable=True)
    texture: Mapped[Optional[str]] = mapped_column(String(60), nullable=True)
    organic_matter_pct: Mapped[Optional[Decimal]] = mapped_column(Numeric(5, 2), nullable=True)
    conductivity_ds_m: Mapped[Optional[Decimal]] = mapped_column(Numeric(6, 3), nullable=True)
    nutrients_json: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSONType, nullable=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_by: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)


class IrrigationLog(Base):
    """Suivi réel de l'eau et de l'irrigation sur une parcelle (Section 22)."""

    __tablename__ = "irrigation_logs"
    __table_args__ = (
        CheckConstraint(
            "method IN ('arrosoir','gravitaire','goutte_a_goutte','motopompe','pluie_observee','autre')",
            name="ck_irrigation_method",
        ),
        Index("ix_irrigation_plot_date", "plot_id", "logged_at"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    plot_id: Mapped[str] = mapped_column(String(36), ForeignKey("plots.id", ondelete="CASCADE"), nullable=False)
    campaign_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("campaigns.id", ondelete="SET NULL"), nullable=True)
    logged_at: Mapped[date] = mapped_column(Date, nullable=False)
    water_source: Mapped[str] = mapped_column(String(100), nullable=False)
    method: Mapped[str] = mapped_column(String(24), nullable=False)
    volume_value: Mapped[Optional[Decimal]] = mapped_column(Numeric(12, 2), nullable=True)
    volume_unit: Mapped[Optional[str]] = mapped_column(String(24), nullable=True)
    duration_minutes: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    soil_moisture_obs: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_by: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)


class KnowledgeArticle(Base):
    """Bibliothèque de connaissances et fiches culturales sourcées avec workflow éditorial (Sections 21, 67, 69)."""

    __tablename__ = "knowledge_articles"
    __table_args__ = (
        CheckConstraint("status IN ('draft','in_review','published','retracted')", name="ck_knowledge_status"),
        Index("ix_knowledge_country_status", "country_code", "status"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    country_code: Mapped[str] = mapped_column(String(2), ForeignKey("country_config.code"), nullable=False, default="TD")
    zone_agroecologique: Mapped[str] = mapped_column(String(80), nullable=False)
    crop_name: Mapped[str] = mapped_column(String(100), nullable=False)
    local_names: Mapped[List[str]] = mapped_column(JSONType, nullable=False, default=list)
    stage: Mapped[str] = mapped_column(String(60), nullable=False, default="general")
    topic: Mapped[str] = mapped_column(String(80), nullable=False)
    title: Mapped[str] = mapped_column(String(180), nullable=False)
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    content_markdown: Mapped[str] = mapped_column(Text, nullable=False)
    alert_signs: Mapped[List[str]] = mapped_column(JSONType, nullable=False, default=list)
    sources: Mapped[str] = mapped_column(Text, nullable=False)
    organization: Mapped[str] = mapped_column(String(150), nullable=False)
    author_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    validator_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("users.id"), nullable=True)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="draft")
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    validated_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    next_review_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    retraction_reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow, onupdate=_utcnow)


class Notification(Base):
    """Centre de notifications traçables in-app (Section 20)."""

    __tablename__ = "notifications"
    __table_args__ = (
        CheckConstraint(
            "kind IN ('rappel_campagne','visite_terrain','revue_agronome','teleconseil','alerte_meteo','systeme')",
            name="ck_notif_kind",
        ),
        Index("ix_notif_user_read", "user_id", "is_read"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    kind: Mapped[str] = mapped_column(String(24), nullable=False)
    title: Mapped[str] = mapped_column(String(160), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    source_label: Mapped[str] = mapped_column(String(120), nullable=False)
    zone_label: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    is_read: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)


class NotificationPreference(Base):
    """Préférences de notifications contrôlées par l'utilisateur (Section 20)."""

    __tablename__ = "notification_preferences"

    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    allow_campaign_reminders: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    allow_visit_alerts: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    allow_review_alerts: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    allow_weather_alerts: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    quiet_hours_start: Mapped[Optional[str]] = mapped_column(String(5), nullable=True, default="21:00")
    quiet_hours_end: Mapped[Optional[str]] = mapped_column(String(5), nullable=True, default="06:30")
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow, onupdate=_utcnow)


class FieldVisit(Base):
    """Planification et suivi des visites terrain en présentiel ou à distance (Section 25)."""

    __tablename__ = "field_visits"
    __table_args__ = (
        CheckConstraint("visit_mode IN ('presentiel','distance')", name="ck_visit_mode"),
        CheckConstraint("status IN ('planned','completed','cancelled')", name="ck_visit_status"),
        Index("ix_visits_farm_date", "farm_id", "scheduled_date"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    farm_id: Mapped[str] = mapped_column(String(36), ForeignKey("farms.id", ondelete="CASCADE"), nullable=False)
    plot_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("plots.id", ondelete="SET NULL"), nullable=True)
    agent_user_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("users.id"), nullable=True)
    scheduled_date: Mapped[date] = mapped_column(Date, nullable=False)
    visit_mode: Mapped[str] = mapped_column(String(16), nullable=False, default="presentiel")
    purpose: Mapped[str] = mapped_column(String(200), nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="planned")
    report_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_by: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow, onupdate=_utcnow)


class ObservationMessage(Base):
    """Fil de télé-conseil structuré (à distance ou suivi présentiel) rattaché à une observation."""

    __tablename__ = "observation_messages"
    __table_args__ = (
        CheckConstraint("channel_mode IN ('distance','presentiel')", name="ck_obs_msg_channel"),
        CheckConstraint(
            "message_type IN ('question','precision','suivi','demande_visite_terrain')",
            name="ck_obs_msg_type",
        ),
        Index("ix_obs_msg_obs_time", "observation_id", "created_at"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    observation_id: Mapped[str] = mapped_column(String(36), ForeignKey("observations.id", ondelete="CASCADE"), nullable=False)
    author_user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    author_role: Mapped[str] = mapped_column(String(20), nullable=False)
    channel_mode: Mapped[str] = mapped_column(String(16), nullable=False, default="distance")
    message_type: Mapped[str] = mapped_column(String(24), nullable=False, default="precision")
    body: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)


class RainfallLog(Base):
    """Relevé pluviométrique réel au champ (pluviomètre en mm ou observation) — strictement séparé de la pluie prévue."""

    __tablename__ = "rainfall_logs"
    __table_args__ = (
        CheckConstraint(
            "measurement_source IN ('pluviometre_parcelle','station_locale','observation_sans_pluviometre')",
            name="ck_rain_source",
        ),
        CheckConstraint("rainfall_mm IS NULL OR (rainfall_mm >= 0 AND rainfall_mm <= 500)", name="ck_rain_mm_range"),
        CheckConstraint(
            "intensity_label IN ('aucune','faible','moderee','forte','tres_forte')",
            name="ck_rain_intensity",
        ),
        Index("ix_rainfall_plot_date", "plot_id", "recorded_date"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    plot_id: Mapped[str] = mapped_column(String(36), ForeignKey("plots.id", ondelete="CASCADE"), nullable=False)
    recorded_date: Mapped[date] = mapped_column(Date, nullable=False)
    measurement_source: Mapped[str] = mapped_column(String(36), nullable=False)
    rainfall_mm: Mapped[Optional[Decimal]] = mapped_column(Numeric(6, 1), nullable=True)
    intensity_label: Mapped[str] = mapped_column(String(16), nullable=False, default="moderee")
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_by: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)


class FarmTask(Base):
    """Gestionnaire de tâches agricoles (semis, désherbage, irrigation, visite, récolte) avec échéance et statut."""

    __tablename__ = "farm_tasks"
    __table_args__ = (
        CheckConstraint("priority IN ('low','medium','high')", name="ck_task_priority"),
        CheckConstraint("status IN ('todo','in_progress','done','cancelled')", name="ck_task_status"),
        Index("ix_farm_tasks_farm_due", "farm_id", "due_date"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    farm_id: Mapped[str] = mapped_column(String(36), ForeignKey("farms.id", ondelete="CASCADE"), nullable=False)
    plot_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("plots.id", ondelete="SET NULL"), nullable=True)
    title: Mapped[str] = mapped_column(String(180), nullable=False)
    category: Mapped[str] = mapped_column(String(40), nullable=False, default="entretien")
    assigned_to_name: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    due_date: Mapped[date] = mapped_column(Date, nullable=False)
    priority: Mapped[str] = mapped_column(String(16), nullable=False, default="medium")
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="todo")
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_by: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow, onupdate=_utcnow)


class ObservationClip(Base):
    """Clip vidéo court ou note vocale terrain rattaché à une observation (avec consentement et URL signée)."""

    __tablename__ = "observation_clips"
    __table_args__ = (
        CheckConstraint("media_kind IN ('video','audio')", name="ck_clip_kind"),
        CheckConstraint(
            "mime_type IN ('video/mp4','video/webm','audio/webm','audio/ogg','audio/mpeg','audio/wav')",
            name="ck_clip_mime",
        ),
        CheckConstraint("size_bytes > 0 AND size_bytes <= 10485760", name="ck_clip_size"),
        Index("ix_obs_clips_obs", "observation_id", "created_at"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    observation_id: Mapped[str] = mapped_column(String(36), ForeignKey("observations.id", ondelete="CASCADE"), nullable=False)
    uploaded_by: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    media_kind: Mapped[str] = mapped_column(String(12), nullable=False)
    object_key: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    mime_type: Mapped[str] = mapped_column(String(32), nullable=False)
    size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    duration_seconds: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    consent_record_id: Mapped[str] = mapped_column(String(36), ForeignKey("consent_records.id"), nullable=False)
    deleted_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)
