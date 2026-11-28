"""Schémas Pydantic v2 stricts pour tous les endpoints MVP v1 (Section 28)."""
from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


# --- Auth & Consents ---

class ConsentInput(BaseModel):
    terms_privacy: bool
    photo_storage: bool = False
    gps_location: bool = False
    coop_sharing: bool = False
    expert_review: bool = False
    policy_version: str = Field(default="2026-11-v1", max_length=32)


class RegisterRequest(BaseModel):
    full_name: str = Field(min_length=2, max_length=150)
    phone: Optional[str] = Field(default=None, min_length=6, max_length=32)
    email: Optional[str] = Field(default=None, min_length=5, max_length=255)
    password: str = Field(min_length=8, max_length=128)
    preferred_lang: str = Field(default="fr", max_length=10)
    country_code: str = Field(default="TD", min_length=2, max_length=2)
    consents: ConsentInput

    @model_validator(mode="after")
    def validate_contact_and_terms(self) -> "RegisterRequest":
        if not self.phone and not self.email:
            raise ValueError("Un numéro de téléphone ou un courriel est obligatoire.")
        if not self.consents.terms_privacy:
            raise ValueError("L'acceptation des conditions et de la politique de confidentialité est obligatoire.")
        return self


class LoginRequest(BaseModel):
    identifier: str = Field(min_length=3, max_length=255)
    password: str = Field(min_length=1, max_length=128)
    device_label: Optional[str] = Field(default="navigateur", max_length=120)


class RefreshRequest(BaseModel):
    refresh_token: str = Field(min_length=20)


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in_seconds: int
    user: "UserPublic"


class UserPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    country_code: str
    full_name: str
    phone: Optional[str]
    email: Optional[str]
    role: str
    organization: Optional[str]
    preferred_lang: str
    created_at: datetime


class ConsentUpdateRequest(BaseModel):
    consent_type: Literal["terms_privacy", "photo_storage", "gps_location", "coop_sharing", "expert_review"]
    granted: bool
    policy_version: str = Field(default="2026-11-v1", max_length=32)


class ConsentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    consent_type: str
    policy_version: str
    granted: bool
    granted_at: datetime
    revoked_at: Optional[datetime]


class ProfileUpdateRequest(BaseModel):
    full_name: Optional[str] = Field(default=None, min_length=2, max_length=150)
    preferred_lang: Optional[str] = Field(default=None, max_length=10)
    organization: Optional[str] = Field(default=None, max_length=150)


# --- Farms, Plots & Campaigns ---

class FarmCreate(BaseModel):
    name: str = Field(min_length=2, max_length=150)
    region: str = Field(min_length=2, max_length=100)
    locality: Optional[str] = Field(default=None, max_length=150)
    owner_user_id: Optional[str] = None


class FarmUpdate(BaseModel):
    base_version: int = Field(ge=1)
    name: Optional[str] = Field(default=None, min_length=2, max_length=150)
    region: Optional[str] = Field(default=None, min_length=2, max_length=100)
    locality: Optional[str] = Field(default=None, max_length=150)
    archived: Optional[bool] = None


class FarmOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    owner_user_id: str
    country_code: str
    name: str
    region: str
    locality: Optional[str]
    version: int
    archived_at: Optional[datetime]
    created_at: datetime
    updated_at: datetime


class PlotCreate(BaseModel):
    name: str = Field(min_length=1, max_length=150)
    code: Optional[str] = Field(default=None, max_length=40)
    area_value: Decimal = Field(gt=0)
    area_unit: Literal["ha", "m2", "are"] = "ha"
    local_unit_note: Optional[str] = Field(default=None, max_length=100)
    location_mode: Literal["none", "manual_locality", "approx_point", "gps"] = "none"
    locality_note: Optional[str] = Field(default=None, max_length=150)
    approx_lat: Optional[Decimal] = Field(default=None, ge=-90, le=90)
    approx_lon: Optional[Decimal] = Field(default=None, ge=-180, le=180)
    gps_precision_m: Optional[Decimal] = Field(default=None, ge=0)


class PlotUpdate(BaseModel):
    base_version: int = Field(ge=1)
    name: Optional[str] = Field(default=None, min_length=1, max_length=150)
    area_value: Optional[Decimal] = Field(default=None, gt=0)
    area_unit: Optional[Literal["ha", "m2", "are"]] = None
    area_change_reason: Optional[str] = Field(default=None, max_length=255)
    local_unit_note: Optional[str] = Field(default=None, max_length=100)
    location_mode: Optional[Literal["none", "manual_locality", "approx_point", "gps"]] = None
    locality_note: Optional[str] = Field(default=None, max_length=150)
    approx_lat: Optional[Decimal] = Field(default=None, ge=-90, le=90)
    approx_lon: Optional[Decimal] = Field(default=None, ge=-180, le=180)
    gps_precision_m: Optional[Decimal] = Field(default=None, ge=0)
    archived: Optional[bool] = None


class PlotOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    farm_id: str
    name: str
    code: str
    area_value: Decimal
    area_unit: str
    local_unit_note: Optional[str]
    location_mode: str
    locality_note: Optional[str]
    approx_lat: Optional[Decimal]
    approx_lon: Optional[Decimal]
    gps_precision_m: Optional[Decimal]
    version: int
    archived_at: Optional[datetime]
    created_at: datetime
    updated_at: datetime


class PlotAreaHistoryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    plot_id: str
    old_area_value: Optional[Decimal]
    old_area_unit: Optional[str]
    new_area_value: Decimal
    new_area_unit: str
    changed_by: str
    reason: Optional[str]
    changed_at: datetime


class CampaignCreate(BaseModel):
    crop_name: str = Field(min_length=2, max_length=100)
    variety: Optional[str] = Field(default=None, max_length=100)
    start_date: Optional[date] = None
    start_date_precision: Literal["exact", "approximate", "unknown"] = "exact"
    start_date_label: Optional[str] = Field(default=None, max_length=100)

    @model_validator(mode="after")
    def check_dates(self) -> "CampaignCreate":
        if self.start_date_precision == "exact" and self.start_date is None:
            raise ValueError("Une date exacte doit fournir start_date (ou choisir 'approximate'/'unknown').")
        return self


class CampaignCloseRequest(BaseModel):
    base_version: int = Field(ge=1)
    end_date: Optional[date] = None


class CampaignOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    plot_id: str
    crop_name: str
    variety: Optional[str]
    start_date: Optional[date]
    start_date_precision: str
    start_date_label: Optional[str]
    end_date: Optional[date]
    status: str
    version: int
    created_by: str
    created_at: datetime
    updated_at: datetime


# --- Events, Observations, Media & Reviews ---

class EventCreate(BaseModel):
    event_type: Literal["semis", "desherbage", "irrigation", "visite", "intervention", "intrant", "recolte", "autre"]
    event_date: date
    date_precision: Literal["exact", "approximate", "unknown"] = "exact"
    quantity: Optional[Decimal] = Field(default=None, ge=0)
    quantity_unit: Optional[str] = Field(default=None, max_length=32)
    input_name: Optional[str] = Field(default=None, max_length=120)
    notes: Optional[str] = Field(default=None, max_length=2000)


class EventUpdate(BaseModel):
    base_version: int = Field(ge=1)
    event_date: Optional[date] = None
    quantity: Optional[Decimal] = Field(default=None, ge=0)
    quantity_unit: Optional[str] = Field(default=None, max_length=32)
    input_name: Optional[str] = Field(default=None, max_length=120)
    notes: Optional[str] = Field(default=None, max_length=2000)
    is_cancelled: Optional[bool] = None
    change_reason: Optional[str] = Field(default=None, max_length=255)


class EventOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    campaign_id: str
    event_type: str
    event_date: date
    date_precision: str
    quantity: Optional[Decimal]
    quantity_unit: Optional[str]
    input_name: Optional[str]
    notes: Optional[str]
    is_cancelled: bool
    cancel_reason: Optional[str]
    created_by: str
    version: int
    created_at: datetime
    updated_at: datetime


class ObservationCreate(BaseModel):
    observed_at: date
    plant_part: Literal["feuille", "tige", "fruit_epi", "racine", "plante_entiere", "sol_eau", "autre"]
    symptoms: List[str] = Field(default_factory=list, max_length=20)
    description: Optional[str] = Field(default=None, max_length=2000)
    extent: Literal["quelques_plants", "une_zone", "majorite_parcelle", "inconnue"] = "inconnue"
    duration_text: Optional[str] = Field(default=None, max_length=80)
    evolution: Literal["stable", "aggravation", "amelioration", "inconnue"] = "inconnue"
    shared_for_review: bool = False


class ObservationUpdate(BaseModel):
    base_version: int = Field(ge=1)
    symptoms: Optional[List[str]] = None
    description: Optional[str] = Field(default=None, max_length=2000)
    extent: Optional[Literal["quelques_plants", "une_zone", "majorite_parcelle", "inconnue"]] = None
    duration_text: Optional[str] = Field(default=None, max_length=80)
    evolution: Optional[Literal["stable", "aggravation", "amelioration", "inconnue"]] = None
    shared_for_review: Optional[bool] = None
    agent_note: Optional[str] = Field(default=None, max_length=2000)


class MediaAssetOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    observation_id: str
    mime_type: str
    size_bytes: int
    width_px: int
    height_px: int
    quality_flag: str
    exif_stripped: bool
    created_at: datetime


class DifferentialHypothesis(BaseModel):
    category: Literal["maladie", "ravageur", "carence", "stress_hydrique", "chaleur", "dommage_mecanique", "vieillissement", "autre"]
    label: str = Field(min_length=2, max_length=160)
    rationale: str = Field(min_length=5, max_length=500)


class AgronomistReviewCreate(BaseModel):
    organization: str = Field(min_length=2, max_length=150)
    differential_hypotheses: List[DifferentialHypothesis] = Field(min_length=1, max_length=5)
    missing_data: str = Field(min_length=3, max_length=1000)
    uncertainty_level: Literal["faible", "moderee", "elevee"]
    prudent_guidance: str = Field(min_length=5, max_length=2000)
    limits_statement: str = Field(min_length=5, max_length=1000)
    sources: Optional[str] = Field(default=None, max_length=500)


class AgronomistReviewOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    observation_id: str
    agronomist_user_id: str
    organization: str
    differential_hypotheses: List[Dict[str, str]]
    missing_data: str
    uncertainty_level: str
    prudent_guidance: str
    limits_statement: str
    sources: Optional[str]
    review_status: str
    created_at: datetime


class ObservationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    campaign_id: str
    observed_at: date
    plant_part: str
    symptoms: List[str]
    description: Optional[str]
    extent: str
    duration_text: Optional[str]
    evolution: str
    provenance: str
    shared_for_review: bool
    agent_note: Optional[str]
    agent_note_by: Optional[str]
    agent_note_at: Optional[datetime]
    created_by: str
    version: int
    created_at: datetime
    updated_at: datetime
    safety_notice: str = "Constat utilisateur — ne constitue pas un diagnostic ni une prescription de traitement."
    ai_preanalysis: Dict[str, Any] = Field(
        default_factory=lambda: {
            "enabled": False,
            "status": "disabled_in_mvp_v1",
            "message": "Pré-analyse visuelle IA désactivée en MVP v1 en attente de données locales validées.",
        }
    )
    media: List[MediaAssetOut] = Field(default_factory=list)
    agronomist_reviews: List[AgronomistReviewOut] = Field(default_factory=list)


# --- Sync ---

class SyncOperationItem(BaseModel):
    client_operation_id: str = Field(min_length=8, max_length=36)
    entity_type: Literal["farm", "plot", "campaign", "event", "observation", "rainfall", "soil", "irrigation", "task"]
    action: Literal["create", "update"]
    entity_id: Optional[str] = None
    parent_id: Optional[str] = None
    base_version: Optional[int] = Field(default=None, ge=1)
    payload: Dict[str, Any]


class SyncPushRequest(BaseModel):
    operations: List[SyncOperationItem] = Field(min_length=1, max_length=50)


class SyncOperationResult(BaseModel):
    client_operation_id: str
    status: Literal["applied", "duplicate", "conflict", "error"]
    http_status: int
    entity_id: Optional[str] = None
    server_version: Optional[int] = None
    server_state: Optional[Dict[str, Any]] = None
    error_message: Optional[str] = None


class SyncPushResponse(BaseModel):
    results: List[SyncOperationResult]


# --- Cooperatives, Mandates, Incidents, Admin ---

class CooperativeCreate(BaseModel):
    name: str = Field(min_length=2, max_length=150)
    region: str = Field(min_length=2, max_length=100)


class CoopMemberAddRequest(BaseModel):
    user_id: str
    member_role: Literal["member", "agent", "coop_admin"] = "member"
    share_aggregates: bool = False
    share_plots: bool = False


class AgentMandateCreate(BaseModel):
    agent_user_id: str
    farm_id: str
    cooperative_id: Optional[str] = None
    can_write: bool = True


class IncidentCreate(BaseModel):
    category: Literal["agronomic_safety", "security", "privacy", "technical"]
    severity: Literal["low", "medium", "high", "critical"] = "medium"
    target_entity_type: Optional[str] = Field(default=None, max_length=32)
    target_entity_id: Optional[str] = Field(default=None, max_length=36)
    description: str = Field(min_length=10, max_length=2000)


class AdminRoleChangeRequest(BaseModel):
    role: Literal["producteur", "agent", "agronome", "coop_admin", "admin"]
    justification: str = Field(min_length=5, max_length=500)

    @field_validator("justification")
    @classmethod
    def non_blank_justification(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("Une justification explicite est obligatoire pour toute action administrative sensible.")
        return v.strip()


TokenResponse.model_rebuild()

