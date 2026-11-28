"""Schémas Pydantic v2/v3/v4 : Sols/Eau, Bibliothèque, Visites, Télé-conseil, Pluviométrie, Polygones, Tâches et Clips."""
from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field


# --- Sols & Irrigation (Section 22) ---

class SoilMeasurementCreate(BaseModel):
    measured_at: date
    source_type: Literal["laboratoire", "agent_qualifie", "observation_declaree", "capteur"]
    method_note: str = Field(min_length=3, max_length=200)
    depth_cm: Optional[int] = Field(default=None, ge=0, le=300)
    ph_value: Optional[Decimal] = Field(default=None, ge=0, le=14)
    texture: Optional[str] = Field(default=None, max_length=60)
    organic_matter_pct: Optional[Decimal] = Field(default=None, ge=0, le=100)
    conductivity_ds_m: Optional[Decimal] = Field(default=None, ge=0, le=100)
    nutrients_json: Optional[Dict[str, Any]] = None
    notes: Optional[str] = Field(default=None, max_length=1500)


class SoilMeasurementOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    plot_id: str
    measured_at: date
    source_type: str
    method_note: str
    depth_cm: Optional[int]
    ph_value: Optional[Decimal]
    texture: Optional[str]
    organic_matter_pct: Optional[Decimal]
    conductivity_ds_m: Optional[Decimal]
    nutrients_json: Optional[Dict[str, Any]]
    notes: Optional[str]
    created_by: str
    created_at: datetime


class IrrigationLogCreate(BaseModel):
    campaign_id: Optional[str] = None
    logged_at: date
    water_source: str = Field(min_length=2, max_length=100)
    method: Literal["arrosoir", "gravitaire", "goutte_a_goutte", "motopompe", "pluie_observee", "autre"]
    volume_value: Optional[Decimal] = Field(default=None, ge=0)
    volume_unit: Optional[str] = Field(default=None, max_length=24)
    duration_minutes: Optional[int] = Field(default=None, ge=0, le=1440)
    soil_moisture_obs: Optional[str] = Field(default=None, max_length=80)
    notes: Optional[str] = Field(default=None, max_length=1500)


class IrrigationLogOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    plot_id: str
    campaign_id: Optional[str]
    logged_at: date
    water_source: str
    method: str
    volume_value: Optional[Decimal]
    volume_unit: Optional[str]
    duration_minutes: Optional[int]
    soil_moisture_obs: Optional[str]
    notes: Optional[str]
    created_by: str
    created_at: datetime


# --- Bibliothèque de connaissances validées (Sections 21, 67, 69) ---

class KnowledgeArticleCreate(BaseModel):
    zone_agroecologique: str = Field(min_length=2, max_length=80)
    crop_name: str = Field(min_length=2, max_length=100)
    local_names: List[str] = Field(default_factory=list, max_length=10)
    stage: str = Field(default="general", max_length=60)
    topic: str = Field(min_length=2, max_length=80)
    title: str = Field(min_length=4, max_length=180)
    summary: str = Field(min_length=10, max_length=1000)
    content_markdown: str = Field(min_length=20, max_length=10000)
    alert_signs: List[str] = Field(default_factory=list, max_length=15)
    sources: str = Field(min_length=5, max_length=1000)
    organization: str = Field(min_length=2, max_length=150)
    next_review_date: Optional[date] = None


class KnowledgeRetractRequest(BaseModel):
    reason: str = Field(min_length=5, max_length=500)


class KnowledgeArticleOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    country_code: str
    zone_agroecologique: str
    crop_name: str
    local_names: List[str]
    stage: str
    topic: str
    title: str
    summary: str
    content_markdown: str
    alert_signs: List[str]
    sources: str
    organization: str
    author_id: str
    validator_id: Optional[str]
    status: str
    version: int
    validated_at: Optional[datetime]
    next_review_date: Optional[date]
    retraction_reason: Optional[str]
    created_at: datetime


# --- Notifications & Préférences (Section 20) ---

class NotificationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    kind: str
    title: str
    message: str
    source_label: str
    zone_label: Optional[str]
    is_read: bool
    created_at: datetime


class NotificationPrefUpdate(BaseModel):
    allow_campaign_reminders: bool = True
    allow_visit_alerts: bool = True
    allow_review_alerts: bool = True
    allow_weather_alerts: bool = True
    quiet_hours_start: Optional[str] = Field(default="21:00", max_length=5)
    quiet_hours_end: Optional[str] = Field(default="06:30", max_length=5)


# --- Visites terrain présentiel / distance (Section 25) ---

class FieldVisitCreate(BaseModel):
    farm_id: str
    plot_id: Optional[str] = None
    agent_user_id: Optional[str] = None
    scheduled_date: date
    visit_mode: Literal["presentiel", "distance"] = "presentiel"
    purpose: str = Field(min_length=4, max_length=200)


class FieldVisitUpdate(BaseModel):
    status: Optional[Literal["planned", "completed", "cancelled"]] = None
    report_notes: Optional[str] = Field(default=None, max_length=2000)
    scheduled_date: Optional[date] = None


class FieldVisitOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    farm_id: str
    plot_id: Optional[str]
    agent_user_id: Optional[str]
    scheduled_date: date
    visit_mode: str
    purpose: str
    status: str
    report_notes: Optional[str]
    created_by: str
    created_at: datetime


# --- Télé-conseil structuré à distance ---

class ObservationMessageCreate(BaseModel):
    channel_mode: Literal["distance", "presentiel"] = "distance"
    message_type: Literal["question", "precision", "suivi", "demande_visite_terrain"] = "precision"
    body: str = Field(min_length=3, max_length=2000)


class ObservationMessageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    observation_id: str
    author_user_id: str
    author_role: str
    channel_mode: str
    message_type: str
    body: str
    created_at: datetime


# --- Pluviométrie mesurée au champ (Section 19) ---

class RainfallLogCreate(BaseModel):
    recorded_date: date
    measurement_source: Literal["pluviometre_parcelle", "station_locale", "observation_sans_pluviometre"] = "pluviometre_parcelle"
    rainfall_mm: Optional[Decimal] = Field(default=None, ge=0, le=500)
    intensity_label: Literal["aucune", "faible", "moderee", "forte", "tres_forte"] = "moderee"
    notes: Optional[str] = Field(default=None, max_length=1000)


class RainfallLogOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    plot_id: str
    recorded_date: date
    measurement_source: str
    rainfall_mm: Optional[Decimal]
    intensity_label: str
    notes: Optional[str]
    created_by: str
    created_at: datetime


# --- Audit de superficie par polygone GPS (Section 11 & 23) ---

class PlotPolygonPoint(BaseModel):
    lat: float = Field(ge=-90, le=90)
    lon: float = Field(ge=-180, le=180)


class PlotPolygonAuditRequest(BaseModel):
    base_version: int = Field(ge=1)
    points: List[PlotPolygonPoint] = Field(min_length=3, max_length=200)
    reason: Optional[str] = Field(default="Audit superficie par polygone sur carte", max_length=255)


# --- Gestionnaire de tâches agricoles ---

class FarmTaskCreate(BaseModel):
    farm_id: str
    plot_id: Optional[str] = None
    title: str = Field(min_length=3, max_length=180)
    category: str = Field(default="entretien", max_length=40)
    assigned_to_name: Optional[str] = Field(default=None, max_length=120)
    due_date: date
    priority: Literal["low", "medium", "high"] = "medium"
    notes: Optional[str] = Field(default=None, max_length=1000)


class FarmTaskUpdate(BaseModel):
    status: Optional[Literal["todo", "in_progress", "done", "cancelled"]] = None
    priority: Optional[Literal["low", "medium", "high"]] = None
    assigned_to_name: Optional[str] = Field(default=None, max_length=120)
    due_date: Optional[date] = None
    notes: Optional[str] = Field(default=None, max_length=1000)


class FarmTaskOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    farm_id: str
    plot_id: Optional[str]
    title: str
    category: str
    assigned_to_name: Optional[str]
    due_date: date
    priority: str
    status: str
    notes: Optional[str]
    created_by: str
    created_at: datetime


# --- Clips vidéo & notes audio terrain (v4.0) ---

class ObservationClipOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    observation_id: str
    media_kind: str
    mime_type: str
    size_bytes: int
    duration_seconds: Optional[int]
    created_at: datetime
