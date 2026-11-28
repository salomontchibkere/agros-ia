"""Script de seed [FICTIF] complet v2.0 — strictement bloqué en production (Sections 29 & 65)."""
from __future__ import annotations

import sys
from datetime import date, datetime, timezone
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.config import get_settings
from app.core.database import Base, SessionLocal, engine
from app.core.security import hash_password
from app.models.entities import (
    AgentMandate,
    Campaign,
    ConsentRecord,
    Farm,
    Observation,
    Plot,
    PlotEvent,
    User,
)
from app.models.v2_entities import (
    FieldVisit,
    IrrigationLog,
    KnowledgeArticle,
    Notification,
    ObservationMessage,
    SoilMeasurement,
)
from app.routers.system import ensure_default_country


def run_seed() -> None:
    settings = get_settings()
    if settings.app_env.lower() == "production":
        raise RuntimeError("INTERDIT : le jeu de données fictif ne doit jamais être exécuté en production.")

    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        ensure_default_country(db)
        prod = db.query(User).filter(User.email == "producteur.fictif@agrosmart.td").first()
        if not prod:
            prod = User(
                country_code="TD",
                full_name="[FICTIF] Moussa Producteur",
                phone="+23560000001",
                email="producteur.fictif@agrosmart.td",
                password_hash=hash_password("DemoTchad2026!"),
                role="producteur",
            )
            agent = User(
                country_code="TD",
                full_name="[FICTIF] Jean Agent Terrain",
                phone="+23560000002",
                email="agent.fictif@agrosmart.td",
                password_hash=hash_password("DemoTchad2026!"),
                role="agent",
            )
            agro = User(
                country_code="TD",
                full_name="[FICTIF] Dr Amina Agronome",
                phone="+23560000003",
                email="agronome.fictif@agrosmart.td",
                password_hash=hash_password("DemoTchad2026!"),
                role="agronome",
                organization="[FICTIF] Réseau Conseil Agronomique",
            )
            admin = User(
                country_code="TD",
                full_name="[FICTIF] Admin Technique",
                phone="+23560000004",
                email="admin.fictif@agrosmart.td",
                password_hash=hash_password("DemoTchad2026!"),
                role="admin",
            )
            db.add_all([prod, agent, agro, admin])
            db.flush()

            for u in (prod, agent, agro, admin):
                db.add(ConsentRecord(user_id=u.id, consent_type="terms_privacy", granted=True))
                db.add(ConsentRecord(user_id=u.id, consent_type="photo_storage", granted=True))

            farm = Farm(
                owner_user_id=prod.id,
                country_code="TD",
                name="[FICTIF] Ferme Maraîchère Est",
                region="Chari-Baguirmi",
                locality="Périurbain N'Djamena (exemple fictif)",
            )
            db.add(farm)
            db.flush()

            db.add(AgentMandate(agent_user_id=agent.id, farm_id=farm.id, granted_by=prod.id, can_write=True))

            plot = Plot(
                farm_id=farm.id,
                name="[FICTIF] Parcelle Tomate 1",
                code="FICTIF-T1",
                area_value=Decimal("0.500"),
                area_unit="ha",
                location_mode="none",
            )
            db.add(plot)
            db.flush()

            camp = Campaign(
                plot_id=plot.id,
                crop_name="Tomate",
                variety="Variété locale (exemple)",
                start_date=date(2026, 10, 15),
                start_date_precision="approximate",
                start_date_label="Mi-octobre 2026",
                created_by=prod.id,
            )
            db.add(camp)
            db.flush()

            db.add(
                PlotEvent(
                    campaign_id=camp.id,
                    event_type="semis",
                    event_date=date(2026, 10, 15),
                    date_precision="approximate",
                    notes="[FICTIF] Repiquage sur planches préparées.",
                    created_by=prod.id,
                )
            )
            obs = Observation(
                campaign_id=camp.id,
                observed_at=date(2026, 11, 20),
                plant_part="feuille",
                symptoms=["jaunissement_marginal", "enroulement"],
                description="[FICTIF] Feuilles jaunies sur une petite zone ; aucun diagnostic supposé.",
                extent="une_zone",
                duration_text="4 jours",
                evolution="aggravation",
                provenance="CONSTAT_UTILISATEUR",
                shared_for_review=True,
                created_by=prod.id,
            )
            db.add(obs)
            db.flush()
        else:
            agent = db.query(User).filter(User.email == "agent.fictif@agrosmart.td").first()
            agro = db.query(User).filter(User.email == "agronome.fictif@agrosmart.td").first()
            farm = db.query(Farm).filter(Farm.owner_user_id == prod.id).first()
            plot = db.query(Plot).filter(Plot.farm_id == farm.id).first() if farm else None
            camp = db.query(Campaign).filter(Campaign.plot_id == plot.id).first() if plot else None
            obs = db.query(Observation).filter(Observation.campaign_id == camp.id).first() if camp else None

        # Enrichissement v2 [FICTIF] si absent
        if plot and db.query(SoilMeasurement).filter(SoilMeasurement.plot_id == plot.id).count() == 0:
            db.add(
                SoilMeasurement(
                    plot_id=plot.id,
                    measured_at=date(2026, 10, 1),
                    source_type="observation_declaree",
                    method_note="[FICTIF] Observation tactile de texture + historique parcelle (non mesuré en labo)",
                    depth_cm=15,
                    texture="Sablo-limoneux",
                    notes="[FICTIF] pH non mesuré — laisser vide tant qu'aucune analyse réelle n'est faite.",
                    created_by=prod.id,
                )
            )
            db.add(
                IrrigationLog(
                    plot_id=plot.id,
                    campaign_id=camp.id if camp else None,
                    logged_at=date(2026, 11, 22),
                    water_source="Forage maraîcher (exemple fictif)",
                    method="gravitaire",
                    duration_minutes=45,
                    soil_moisture_obs="Sol humide en surface",
                    notes="[FICTIF] Arrosage matinal avant la forte chaleur.",
                    created_by=prod.id,
                )
            )

        if agro and db.query(KnowledgeArticle).count() == 0:
            db.add_all(
                [
                    KnowledgeArticle(
                        country_code="TD",
                        zone_agroecologique="Zone sahélienne / Périurbain N'Djamena",
                        crop_name="Tomate",
                        local_names=["Tomate maraîchère"],
                        stage="floraison",
                        topic="Observation du flétrissement et gestion de l'eau",
                        title="[EXEMPLE FICTIF] Reconnaître les causes possibles d'enroulement des feuilles",
                        summary="Fiche modèle de démonstration (à faire valider par un agronome tchadien avant diffusion pilote).",
                        content_markdown=(
                            "1. Vérifier l'humidité du sol à 10 cm avant toute intervention.\n"
                            "2. Observer le dessous des feuilles tôt le matin (présence éventuelle de petits insectes).\n"
                            "3. Ne jamais appliquer de produit phytosanitaire sans confirmation locale qualifiée."
                        ),
                        alert_signs=["Enroulement prolongé malgré arrosage", "Taches nécrotiques en extension rapide"],
                        sources="[EXEMPLE FICTIF] À remplacer par référence validée ITRAD / ANADER / FAO",
                        organization="[FICTIF] Comité de relecture démonstration",
                        author_id=agro.id,
                        validator_id=agro.id,
                        status="published",
                        validated_at=datetime.now(timezone.utc),
                    ),
                    KnowledgeArticle(
                        country_code="TD",
                        zone_agroecologique="Zone sahélienne & soudanienne (Tchad)",
                        crop_name="Sorgho",
                        local_names=["Sorgho pluvial", "Berbéré (décrue)"],
                        stage="semis",
                        topic="Suivi des dates de semis et variabilité des pluies",
                        title="[EXEMPLE FICTIF] Tenir un carnet de semis adapté à la zone",
                        summary="Les dates de semis varient fortement entre le Sud soudanien et la bande sahélienne.",
                        content_markdown=(
                            "1. Noter la date exacte ou approximative réelle du semis dans le carnet.\n"
                            "2. Consigner tout resemis après une pause pluviométrique précoce.\n"
                            "3. Consulter la météo sourcée et les bulletins locaux avant les travaux sensibles."
                        ),
                        alert_signs=["Pause sèche > 10 jours après levée"],
                        sources="[EXEMPLE FICTIF] Cadre FAO/GIEWS — à contextualiser localement",
                        organization="[FICTIF] Comité de relecture démonstration",
                        author_id=agro.id,
                        validator_id=agro.id,
                        status="published",
                        validated_at=datetime.now(timezone.utc),
                    ),
                ]
            )

        if farm and agent and db.query(FieldVisit).count() == 0:
            db.add(
                FieldVisit(
                    farm_id=farm.id,
                    plot_id=plot.id if plot else None,
                    agent_user_id=agent.id,
                    scheduled_date=date(2026, 12, 2),
                    visit_mode="presentiel",
                    purpose="[FICTIF] Visite de suivi parcelle tomate et contrôle humidité sol",
                    status="planned",
                    created_by=agent.id,
                )
            )

        if obs and agro and db.query(ObservationMessage).count() == 0:
            db.add(
                ObservationMessage(
                    observation_id=obs.id,
                    author_user_id=agro.id,
                    author_role="agronome",
                    channel_mode="distance",
                    message_type="question",
                    body="[FICTIF] Bonjour, pouvez-vous préciser la fréquence d'arrosage de cette semaine et regarder sous les feuilles tôt le matin ?",
                )
            )
            db.add(
                Notification(
                    user_id=prod.id,
                    kind="teleconseil",
                    title="[FICTIF] Question à distance de votre agronome",
                    message="Votre agronome demande une précision sur l'arrosage avant de finaliser son avis.",
                    source_label="[FICTIF] Dr Amina Agronome",
                    zone_label="Chari-Baguirmi",
                )
            )

        db.commit()
        print("Jeu de données [FICTIF] v2.0 prêt (mot de passe démo : DemoTchad2026!).")
    finally:
        db.close()


if __name__ == "__main__":
    run_seed()
