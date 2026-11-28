"""Service de synchronisation hors ligne idempotente avec détection de conflits 409 (Section 24 & Annexe 6)."""
from __future__ import annotations

import uuid
from datetime import date
from decimal import Decimal
from typing import Any, Dict, List

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.core.rbac import (
    assert_campaign_access,
    assert_farm_access,
    assert_observation_access,
    assert_plot_access,
    has_active_consent,
)
from app.core.security import utcnow
from app.models.entities import (
    Campaign,
    EventHistory,
    Farm,
    Observation,
    ObservationHistory,
    Plot,
    PlotAreaHistory,
    PlotEvent,
    SyncOperation,
    User,
)
from app.models.v2_entities import FarmTask, IrrigationLog, RainfallLog, SoilMeasurement
from app.schemas.api_schemas import SyncOperationItem, SyncOperationResult


def process_sync_batch(db: Session, user: User, operations: List[SyncOperationItem]) -> List[SyncOperationResult]:
    results: List[SyncOperationResult] = []
    for op in operations:
        existing = db.get(SyncOperation, op.client_operation_id)
        if existing:
            if existing.user_id != user.id:
                results.append(
                    SyncOperationResult(
                        client_operation_id=op.client_operation_id,
                        status="error",
                        http_status=403,
                        error_message="Identifiant d'opération déjà utilisé par un autre compte.",
                    )
                )
                continue
            body = existing.response_body or {}
            results.append(
                SyncOperationResult(
                    client_operation_id=op.client_operation_id,
                    status="duplicate",
                    http_status=existing.response_status,
                    entity_id=existing.entity_id,
                    server_version=body.get("server_version"),
                    server_state=body.get("server_state"),
                )
            )
            continue

        try:
            res = _apply_single_operation(db, user, op)
            # Enregistre dans sync_operations pour idempotence future (sauf erreur 403/500 non idempotente)
            if res.status in ("applied", "conflict"):
                db.add(
                    SyncOperation(
                        client_operation_id=op.client_operation_id,
                        user_id=user.id,
                        entity_type=op.entity_type,
                        entity_id=res.entity_id,
                        action=op.action,
                        status=res.status,
                        response_status=res.http_status,
                        response_body={
                            "server_version": res.server_version,
                            "server_state": res.server_state,
                        },
                    )
                )
            db.commit()
            results.append(res)
        except HTTPException as exc:
            db.rollback()
            results.append(
                SyncOperationResult(
                    client_operation_id=op.client_operation_id,
                    status="error",
                    http_status=exc.status_code,
                    error_message=str(exc.detail),
                )
            )
        except Exception as exc:
            db.rollback()
            results.append(
                SyncOperationResult(
                    client_operation_id=op.client_operation_id,
                    status="error",
                    http_status=422,
                    error_message=f"Opération invalide : {exc}",
                )
            )
    return results


def _apply_single_operation(db: Session, user: User, op: SyncOperationItem) -> SyncOperationResult:
    p = op.payload

    if op.entity_type == "farm":
        if op.action == "create":
            farm = Farm(
                owner_user_id=user.id,
                country_code=user.country_code,
                name=p["name"],
                region=p["region"],
                locality=p.get("locality"),
            )
            db.add(farm)
            db.flush()
            return SyncOperationResult(
                client_operation_id=op.client_operation_id,
                status="applied",
                http_status=201,
                entity_id=farm.id,
                server_version=farm.version,
                server_state={"id": farm.id, "name": farm.name, "region": farm.region, "version": farm.version},
            )
        farm = assert_farm_access(db, user, op.entity_id or "", require_write=True)
        if op.base_version is not None and op.base_version != farm.version:
            return SyncOperationResult(
                client_operation_id=op.client_operation_id,
                status="conflict",
                http_status=409,
                entity_id=farm.id,
                server_version=farm.version,
                server_state={"id": farm.id, "name": farm.name, "region": farm.region, "locality": farm.locality, "version": farm.version},
                error_message="Conflit de version sur l'exploitation.",
            )
        if "name" in p:
            farm.name = p["name"]
        if "region" in p:
            farm.region = p["region"]
        if "locality" in p:
            farm.locality = p["locality"]
        farm.version += 1
        farm.updated_at = utcnow()
        db.flush()
        return SyncOperationResult(
            client_operation_id=op.client_operation_id,
            status="applied",
            http_status=200,
            entity_id=farm.id,
            server_version=farm.version,
            server_state={"id": farm.id, "name": farm.name, "version": farm.version},
        )

    if op.entity_type == "plot":
        if op.action == "create":
            farm = assert_farm_access(db, user, op.parent_id or p.get("farm_id", ""), require_write=True)
            loc_mode = p.get("location_mode", "none")
            if loc_mode in ("approx_point", "gps") and not has_active_consent(db, farm.owner_user_id, "gps_location"):
                raise HTTPException(status_code=403, detail="Consentement GPS requis pour enregistrer des coordonnées.")
            area_val = Decimal(str(p["area_value"]))
            area_unit = p.get("area_unit", "ha")
            plot = Plot(
                farm_id=farm.id,
                name=p["name"],
                code=p.get("code") or f"P-{uuid.uuid4().hex[:6].upper()}",
                area_value=area_val,
                area_unit=area_unit,
                local_unit_note=p.get("local_unit_note"),
                location_mode=loc_mode,
                locality_note=p.get("locality_note"),
                approx_lat=Decimal(str(p["approx_lat"])) if p.get("approx_lat") is not None else None,
                approx_lon=Decimal(str(p["approx_lon"])) if p.get("approx_lon") is not None else None,
            )
            db.add(plot)
            db.flush()
            return SyncOperationResult(
                client_operation_id=op.client_operation_id,
                status="applied",
                http_status=201,
                entity_id=plot.id,
                server_version=plot.version,
                server_state={"id": plot.id, "name": plot.name, "area_value": str(plot.area_value), "area_unit": plot.area_unit, "version": plot.version},
            )
        plot = assert_plot_access(db, user, op.entity_id or "", require_write=True)
        if op.base_version is not None and op.base_version != plot.version:
            return SyncOperationResult(
                client_operation_id=op.client_operation_id,
                status="conflict",
                http_status=409,
                entity_id=plot.id,
                server_version=plot.version,
                server_state={
                    "id": plot.id,
                    "name": plot.name,
                    "area_value": str(plot.area_value),
                    "area_unit": plot.area_unit,
                    "version": plot.version,
                },
                error_message="Conflit de version sur la parcelle : aucun écrasement silencieux.",
            )
        if "area_value" in p or "area_unit" in p:
            new_val = Decimal(str(p.get("area_value", plot.area_value)))
            new_unit = p.get("area_unit", plot.area_unit)
            if new_val != plot.area_value or new_unit != plot.area_unit:
                db.add(
                    PlotAreaHistory(
                        plot_id=plot.id,
                        old_area_value=plot.area_value,
                        old_area_unit=plot.area_unit,
                        new_area_value=new_val,
                        new_area_unit=new_unit,
                        changed_by=user.id,
                        reason=p.get("area_change_reason", "Synchronisation hors ligne"),
                    )
                )
                plot.area_value = new_val
                plot.area_unit = new_unit
        if "name" in p:
            plot.name = p["name"]
        plot.version += 1
        plot.updated_at = utcnow()
        db.flush()
        return SyncOperationResult(
            client_operation_id=op.client_operation_id,
            status="applied",
            http_status=200,
            entity_id=plot.id,
            server_version=plot.version,
            server_state={"id": plot.id, "name": plot.name, "area_value": str(plot.area_value), "version": plot.version},
        )

    if op.entity_type == "campaign":
        if op.action == "create":
            plot = assert_plot_access(db, user, op.parent_id or p.get("plot_id", ""), require_write=True)
            camp = Campaign(
                plot_id=plot.id,
                crop_name=p["crop_name"],
                variety=p.get("variety"),
                start_date=date.fromisoformat(p["start_date"]) if p.get("start_date") else None,
                start_date_precision=p.get("start_date_precision", "approximate"),
                start_date_label=p.get("start_date_label"),
                created_by=user.id,
            )
            db.add(camp)
            db.flush()
            return SyncOperationResult(
                client_operation_id=op.client_operation_id,
                status="applied",
                http_status=201,
                entity_id=camp.id,
                server_version=camp.version,
                server_state={"id": camp.id, "crop_name": camp.crop_name, "version": camp.version},
            )
        raise HTTPException(status_code=400, detail="Action campagne non supportée en sync.")

    if op.entity_type == "event":
        if op.action == "create":
            camp = assert_campaign_access(db, user, op.parent_id or p.get("campaign_id", ""), require_write=True)
            evt = PlotEvent(
                campaign_id=camp.id,
                event_type=p["event_type"],
                event_date=date.fromisoformat(p["event_date"]),
                date_precision=p.get("date_precision", "exact"),
                quantity=Decimal(str(p["quantity"])) if p.get("quantity") is not None else None,
                quantity_unit=p.get("quantity_unit"),
                input_name=p.get("input_name"),
                notes=p.get("notes"),
                created_by=user.id,
            )
            db.add(evt)
            db.flush()
            return SyncOperationResult(
                client_operation_id=op.client_operation_id,
                status="applied",
                http_status=201,
                entity_id=evt.id,
                server_version=evt.version,
                server_state={"id": evt.id, "event_type": evt.event_type, "version": evt.version},
            )
        evt = db.get(PlotEvent, op.entity_id or "")
        if not evt:
            raise HTTPException(status_code=404, detail="Événement introuvable.")
        assert_campaign_access(db, user, evt.campaign_id, require_write=True)
        if op.base_version is not None and op.base_version != evt.version:
            return SyncOperationResult(
                client_operation_id=op.client_operation_id,
                status="conflict",
                http_status=409,
                entity_id=evt.id,
                server_version=evt.version,
                server_state={"id": evt.id, "notes": evt.notes, "version": evt.version},
                error_message="Conflit de version sur l'événement.",
            )
        db.add(
            EventHistory(
                event_id=evt.id,
                version_before=evt.version,
                snapshot_json={"notes": evt.notes, "quantity": str(evt.quantity) if evt.quantity is not None else None},
                changed_by=user.id,
                change_reason=p.get("change_reason", "Sync hors ligne"),
            )
        )
        if "notes" in p:
            evt.notes = p["notes"]
        if "is_cancelled" in p:
            evt.is_cancelled = bool(p["is_cancelled"])
        evt.version += 1
        evt.updated_at = utcnow()
        db.flush()
        return SyncOperationResult(
            client_operation_id=op.client_operation_id,
            status="applied",
            http_status=200,
            entity_id=evt.id,
            server_version=evt.version,
            server_state={"id": evt.id, "version": evt.version},
        )

    if op.entity_type == "observation":
        if op.action == "create":
            camp = assert_campaign_access(db, user, op.parent_id or p.get("campaign_id", ""), require_write=True)
            provenance = "CONSTAT_AGENT" if user.role == "agent" else "CONSTAT_UTILISATEUR"
            obs = Observation(
                campaign_id=camp.id,
                observed_at=date.fromisoformat(p["observed_at"]),
                plant_part=p["plant_part"],
                symptoms=p.get("symptoms", []),
                description=p.get("description"),
                extent=p.get("extent", "inconnue"),
                duration_text=p.get("duration_text"),
                evolution=p.get("evolution", "inconnue"),
                provenance=provenance,
                shared_for_review=bool(p.get("shared_for_review", False)),
                created_by=user.id,
            )
            db.add(obs)
            db.flush()
            return SyncOperationResult(
                client_operation_id=op.client_operation_id,
                status="applied",
                http_status=201,
                entity_id=obs.id,
                server_version=obs.version,
                server_state={"id": obs.id, "provenance": obs.provenance, "version": obs.version},
            )
        obs = assert_observation_access(db, user, op.entity_id or "", require_write=True)
        if op.base_version is not None and op.base_version != obs.version:
            return SyncOperationResult(
                client_operation_id=op.client_operation_id,
                status="conflict",
                http_status=409,
                entity_id=obs.id,
                server_version=obs.version,
                server_state={"id": obs.id, "description": obs.description, "version": obs.version},
                error_message="Conflit de version sur l'observation.",
            )
        db.add(
            ObservationHistory(
                observation_id=obs.id,
                version_before=obs.version,
                snapshot_json={"description": obs.description, "symptoms": obs.symptoms},
                changed_by=user.id,
            )
        )
        if "description" in p:
            obs.description = p["description"]
        if "symptoms" in p:
            obs.symptoms = p["symptoms"]
        obs.version += 1
        obs.updated_at = utcnow()
        db.flush()
        return SyncOperationResult(
            client_operation_id=op.client_operation_id,
            status="applied",
            http_status=200,
            entity_id=obs.id,
            server_version=obs.version,
            server_state={"id": obs.id, "version": obs.version},
        )

    if op.entity_type == "rainfall" and op.action == "create":
        plot = assert_plot_access(db, user, op.parent_id or p.get("plot_id", ""), require_write=True)
        mm_val = Decimal(str(p["rainfall_mm"])) if p.get("rainfall_mm") is not None else None
        if mm_val is not None and (mm_val < 0 or mm_val > 500):
            raise HTTPException(status_code=422, detail="Pluviométrie hors plage (0 à 500 mm).")
        rec = RainfallLog(
            plot_id=plot.id,
            recorded_date=date.fromisoformat(p["recorded_date"]),
            measurement_source=p.get("measurement_source", "pluviometre_parcelle"),
            rainfall_mm=mm_val,
            intensity_label=p.get("intensity_label", "moderee"),
            notes=p.get("notes"),
            created_by=user.id,
        )
        db.add(rec)
        db.flush()
        return SyncOperationResult(
            client_operation_id=op.client_operation_id,
            status="applied",
            http_status=201,
            entity_id=rec.id,
            server_version=1,
            server_state={"id": rec.id, "recorded_date": rec.recorded_date.isoformat()},
        )

    if op.entity_type == "soil" and op.action == "create":
        plot = assert_plot_access(db, user, op.parent_id or p.get("plot_id", ""), require_write=True)
        ph_val = Decimal(str(p["ph_value"])) if p.get("ph_value") is not None else None
        if ph_val is not None and (ph_val < 0 or ph_val > 14):
            raise HTTPException(status_code=422, detail="pH sol hors plage (0 à 14).")
        om_val = Decimal(str(p["organic_matter_pct"])) if p.get("organic_matter_pct") is not None else None
        rec = SoilMeasurement(
            plot_id=plot.id,
            measured_at=date.fromisoformat(p["measured_at"]),
            source_type=p["source_type"],
            method_note=p["method_note"],
            depth_cm=p.get("depth_cm"),
            ph_value=ph_val,
            organic_matter_pct=om_val,
            nutrients_json=p.get("nutrients_json"),
            texture=p.get("texture"),
            notes=p.get("notes"),
            created_by=user.id,
        )
        db.add(rec)
        db.flush()
        return SyncOperationResult(
            client_operation_id=op.client_operation_id,
            status="applied",
            http_status=201,
            entity_id=rec.id,
            server_version=1,
            server_state={"id": rec.id, "measured_at": rec.measured_at.isoformat()},
        )

    if op.entity_type == "irrigation" and op.action == "create":
        plot = assert_plot_access(db, user, op.parent_id or p.get("plot_id", ""), require_write=True)
        rec = IrrigationLog(
            plot_id=plot.id,
            logged_at=date.fromisoformat(p["logged_at"]),
            water_source=p["water_source"],
            method=p["method"],
            duration_minutes=p.get("duration_minutes"),
            soil_moisture_obs=p.get("soil_moisture_obs"),
            notes=p.get("notes"),
            created_by=user.id,
        )
        db.add(rec)
        db.flush()
        return SyncOperationResult(
            client_operation_id=op.client_operation_id,
            status="applied",
            http_status=201,
            entity_id=rec.id,
            server_version=1,
            server_state={"id": rec.id, "logged_at": rec.logged_at.isoformat()},
        )

    if op.entity_type == "task" and op.action == "create":
        farm = assert_farm_access(db, user, op.parent_id or p.get("farm_id", ""), require_write=True)
        task = FarmTask(
            farm_id=farm.id,
            plot_id=p.get("plot_id"),
            title=str(p["title"]).strip(),
            category=str(p.get("category") or "entretien").strip(),
            assigned_to_name=str(p.get("assigned_to_name") or user.full_name).strip(),
            due_date=date.fromisoformat(p["due_date"]),
            priority=p.get("priority", "medium"),
            status="todo",
            notes=p.get("notes"),
            created_by=user.id,
        )
        db.add(task)
        db.flush()
        return SyncOperationResult(
            client_operation_id=op.client_operation_id,
            status="applied",
            http_status=201,
            entity_id=task.id,
            server_version=1,
            server_state={"id": task.id, "title": task.title},
        )

    raise HTTPException(status_code=400, detail="Type d'entité non supporté.")

