# Phase 2.2 — Modèle de données PostgreSQL, Contraintes et Stratégie de migrations

> **Section PDF couverte** : 29 (Base de données et modèle métier), 10, 11–14, 16, 19, 24, 25, 34  
> **Statut** : Spécification Phase 2 — **Aucun code SQL/migration exécuté avant validation de la Phase 2**.

---

## 1. Diagramme Entité-Association (Mermaid ER)

```mermaid
erDiagram
    COUNTRY_CONFIG ||--o{ USERS : "configure"
    USERS ||--o{ USER_SESSIONS : "possede"
    USERS ||--o{ CONSENT_RECORDS : "signe"
    USERS ||--o{ FARMS : "detient"
    COOPERATIVES ||--o{ COOP_MEMBERSHIPS : "regroupe"
    USERS ||--o{ COOP_MEMBERSHIPS : "adhere"
    USERS ||--o{ AGENT_MANDATES : "recoit_mandat"
    FARMS ||--o{ AGENT_MANDATES : "attribuee_a"
    FARMS ||--o{ PLOTS : "contient"
    PLOTS ||--o{ PLOT_AREA_HISTORY : "trace_surface"
    PLOTS ||--o{ CAMPAIGNS : "enregistre"
    CAMPAIGNS ||--o{ PLOT_EVENTS : "journalise"
    PLOT_EVENTS ||--o{ EVENT_HISTORY : "historise"
    CAMPAIGNS ||--o{ OBSERVATIONS : "porte"
    OBSERVATIONS ||--o{ OBSERVATION_HISTORY : "historise"
    OBSERVATIONS ||--o{ MEDIA_ASSETS : "joint"
    OBSERVATIONS ||--o{ AGRONOMIST_REVIEWS : "recoit_avis"
    OBSERVATIONS ||--o{ INCIDENT_REPORTS : "peut_signaler"
    USERS ||--o{ SYNC_OPERATIONS : "emet"
    USERS ||--o{ AUDIT_LOGS : "genere"
```

---

## 2. Dictionnaire de données détaillé (PostgreSQL 16)

Conventions globales :
- Clés primaires : `UUID` (`gen_random_uuid()`), non séquentielles (anti-énumération).
- Horodatages : tous en `TIMESTAMPTZ` (stockés UTC, affichés côté client selon `country_config.timezone`, par défaut `Africa/Ndjamena` UTC+1).
- Contrôle de concurrence optimiste : colonne `version INTEGER NOT NULL DEFAULT 1` sur toutes les entités synchronisées hors ligne.
- Suppression douce / archivage : `archived_at TIMESTAMPTZ` (jamais de suppression silencieuse des historiques agricoles ; suppression définitive uniquement sur procédure explicite de droit à l’effacement).

### 2.1 Configuration pays & Identité (`country_config`, `users`, `user_sessions`, `consent_records`)

| Table | Colonnes clés & Types | Contraintes & Index | Rôle métier |
| :--- | :--- | :--- | :--- |
| **`country_config`** | `code CHAR(2) PK` (`TD`), `name TEXT NOT NULL`, `timezone TEXT NOT NULL` (`Africa/Ndjamena`), `default_lang TEXT NOT NULL` (`fr`), `allowed_units JSONB NOT NULL`, `is_active BOOLEAN NOT NULL DEFAULT FALSE`, `validated_at TIMESTAMPTZ` | `TD` actif pour pilote ; tout autre code (`CM`, etc.) reste `is_active=FALSE` jusqu’à validation locale | Empêche le codage en dur pays (Section 04) |
| **`users`** | `id UUID PK`, `country_code CHAR(2) FK`, `full_name TEXT NOT NULL`, `phone TEXT UNIQUE`, `email TEXT UNIQUE`, `password_hash TEXT NOT NULL`, `role TEXT NOT NULL`, `is_active BOOLEAN NOT NULL DEFAULT TRUE`, `failed_login_attempts SMALLINT DEFAULT 0`, `locked_until TIMESTAMPTZ`, `preferred_lang TEXT DEFAULT 'fr'`, `created_at`, `updated_at`, `deleted_at` | `CHECK (phone IS NOT NULL OR email IS NOT NULL)` ; `CHECK (role IN ('producteur','agent','agronome','coop_admin','admin'))` | Identité minimale (Section 09) |
| **`user_sessions`** | `id UUID PK`, `user_id UUID FK`, `refresh_token_hash TEXT NOT NULL UNIQUE`, `device_label TEXT`, `expires_at TIMESTAMPTZ NOT NULL`, `revoked_at TIMESTAMPTZ`, `created_at` | Index `(user_id, revoked_at)` | Révocation individuelle ou globale des sessions |
| **`consent_records`** | `id UUID PK`, `user_id UUID FK`, `consent_type TEXT NOT NULL`, `policy_version TEXT NOT NULL`, `granted BOOLEAN NOT NULL`, `granted_at TIMESTAMPTZ NOT NULL`, `revoked_at TIMESTAMPTZ`, `metadata JSONB` | `CHECK (consent_type IN ('terms_privacy','photo_storage','gps_location','coop_sharing','expert_review'))` ; index `(user_id, consent_type)` | Preuve de consentement granulaire (Loi 007/PR/2015) |

### 2.2 Gouvernance Coopératives & Mandats (`cooperatives`, `coop_memberships`, `agent_mandates`)

| Table | Colonnes clés & Types | Contraintes & Index | Rôle métier |
| :--- | :--- | :--- | :--- |
| **`cooperatives`** | `id UUID PK`, `country_code CHAR(2) FK`, `name TEXT NOT NULL`, `region TEXT NOT NULL`, `created_by UUID FK`, `is_active BOOLEAN DEFAULT TRUE`, `created_at` | Index `(country_code, region)` | Groupes ruraux / coopératives (Section 25) |
| **`coop_memberships`** | `id UUID PK`, `cooperative_id UUID FK`, `user_id UUID FK`, `member_role TEXT NOT NULL`, `share_aggregates BOOLEAN NOT NULL DEFAULT FALSE`, `share_plots BOOLEAN NOT NULL DEFAULT FALSE`, `status TEXT NOT NULL`, `joined_at`, `revoked_at` | `UNIQUE (cooperative_id, user_id)` ; `CHECK (status IN ('invited','active','revoked'))` | Adhésion contrôlée et sortie immédiate |
| **`agent_mandates`** | `id UUID PK`, `agent_user_id UUID FK`, `farm_id UUID FK`, `cooperative_id UUID FK NULL`, `granted_by UUID FK`, `can_write BOOLEAN NOT NULL DEFAULT TRUE`, `status TEXT NOT NULL`, `starts_at`, `revoked_at` | Index `(agent_user_id, status)` et `(farm_id, status)` ; `CHECK (status IN ('active','revoked'))` | Limite strictement l’agent aux exploitations attribuées |

### 2.3 Exploitations, Parcelles & Campagnes (`farms`, `plots`, `plot_area_history`, `campaigns`)

| Table | Colonnes clés & Types | Contraintes & Index | Rôle métier |
| :--- | :--- | :--- | :--- |
| **`farms`** | `id UUID PK`, `owner_user_id UUID FK`, `country_code CHAR(2) FK`, `name TEXT NOT NULL`, `region TEXT NOT NULL`, `locality TEXT`, `version INT NOT NULL DEFAULT 1`, `archived_at`, `created_at`, `updated_at` | Index `(owner_user_id, archived_at)` | Exploitation agricole |
| **`plots`** | `id UUID PK`, `farm_id UUID FK`, `name TEXT NOT NULL`, `code TEXT NOT NULL`, `area_value NUMERIC(10,3) NOT NULL`, `area_unit TEXT NOT NULL`, `local_unit_note TEXT`, `location_mode TEXT NOT NULL DEFAULT 'none'`, `locality_note TEXT`, `approx_lat NUMERIC(7,4) NULL`, `approx_lon NUMERIC(7,4) NULL`, `gps_precision_m NUMERIC(8,2) NULL`, `version INT NOT NULL DEFAULT 1`, `archived_at`, `created_at`, `updated_at` | `CHECK (area_value > 0)` ; `CHECK (area_unit IN ('ha','m2','are'))` ; `CHECK (location_mode IN ('none','manual_locality','approx_point','gps'))` ; `UNIQUE (farm_id, code)` | Parcelle (GPS strictement facultatif, précision contrôlée) |
| **`plot_area_history`** | `id UUID PK`, `plot_id UUID FK`, `old_area_value NUMERIC(10,3)`, `old_area_unit TEXT`, `new_area_value NUMERIC(10,3) NOT NULL`, `new_area_unit TEXT NOT NULL`, `changed_by UUID FK`, `reason TEXT`, `changed_at TIMESTAMPTZ NOT NULL` | Table append-only (aucun UPDATE/DELETE applicatif) | Journal des corrections de superficie (Section 11) |
| **`campaigns`** | `id UUID PK`, `plot_id UUID FK`, `crop_name TEXT NOT NULL`, `variety TEXT NULL`, `start_date DATE NULL`, `start_date_precision TEXT NOT NULL`, `start_date_label TEXT NULL`, `end_date DATE NULL`, `status TEXT NOT NULL DEFAULT 'active'`, `version INT NOT NULL DEFAULT 1`, `created_by UUID FK`, `created_at`, `updated_at` | `CHECK (start_date_precision IN ('exact','approximate','unknown'))` ; `CHECK (status IN ('active','closed','archived'))` ; index `(plot_id, status)` | Préserve l’historique multi-campagnes sans écrasement |

### 2.4 Carnet d’événements, Observations, Médias & Revue (`plot_events`, `event_history`, `observations`, `observation_history`, `media_assets`, `agronomist_reviews`)

| Table | Colonnes clés & Types | Contraintes & Index | Rôle métier |
| :--- | :--- | :--- | :--- |
| **`plot_events`** | `id UUID PK`, `campaign_id UUID FK`, `event_type TEXT NOT NULL`, `event_date DATE NOT NULL`, `date_precision TEXT NOT NULL DEFAULT 'exact'`, `quantity NUMERIC(12,3) NULL`, `quantity_unit TEXT NULL`, `input_name TEXT NULL`, `notes TEXT NULL`, `is_cancelled BOOLEAN NOT NULL DEFAULT FALSE`, `cancel_reason TEXT NULL`, `created_by UUID FK`, `version INT NOT NULL DEFAULT 1`, `created_at`, `updated_at` | `CHECK (event_type IN ('semis','desherbage','irrigation','visite','intervention','intrant','recolte','autre'))` ; index `(campaign_id, event_date DESC)` | Carnet chronologique d’opérations |
| **`event_history`** | `id UUID PK`, `event_id UUID FK`, `version_before INT NOT NULL`, `snapshot_json JSONB NOT NULL`, `changed_by UUID FK`, `change_reason TEXT`, `changed_at TIMESTAMPTZ NOT NULL` | Append-only | Traçabilité des corrections et annulations |
| **`observations`** | `id UUID PK`, `campaign_id UUID FK`, `observed_at DATE NOT NULL`, `plant_part TEXT NOT NULL`, `symptoms JSONB NOT NULL DEFAULT '[]'`, `description TEXT`, `extent TEXT NOT NULL DEFAULT 'inconnue'`, `duration_text TEXT`, `evolution TEXT NOT NULL DEFAULT 'inconnue'`, `provenance TEXT NOT NULL DEFAULT 'CONSTAT_UTILISATEUR'`, `shared_for_review BOOLEAN NOT NULL DEFAULT FALSE`, `agent_note TEXT NULL`, `agent_note_by UUID FK NULL`, `agent_note_at TIMESTAMPTZ NULL`, `created_by UUID FK`, `version INT NOT NULL DEFAULT 1`, `created_at`, `updated_at` | `CHECK (plant_part IN ('feuille','tige','fruit_epi','racine','plante_entiere','sol_eau','autre'))` ; `CHECK (provenance IN ('CONSTAT_UTILISATEUR','CONSTAT_AGENT'))` ; index `(campaign_id, observed_at DESC)` | Séparation stricte constat vs interprétation |
| **`observation_history`** | `id UUID PK`, `observation_id UUID FK`, `version_before INT`, `snapshot_json JSONB NOT NULL`, `changed_by UUID FK`, `changed_at TIMESTAMPTZ NOT NULL` | Append-only | Historique des retouches de constat |
| **`media_assets`** | `id UUID PK`, `observation_id UUID FK`, `uploaded_by UUID FK`, `object_key TEXT NOT NULL UNIQUE`, `thumb_key TEXT NOT NULL UNIQUE`, `mime_type TEXT NOT NULL`, `size_bytes INT NOT NULL`, `width_px INT`, `height_px INT`, `quality_flag TEXT NOT NULL DEFAULT 'ok'`, `exif_stripped BOOLEAN NOT NULL DEFAULT TRUE`, `consent_record_id UUID FK NOT NULL`, `deleted_at TIMESTAMPTZ`, `created_at` | `CHECK (mime_type IN ('image/jpeg','image/png','image/webp'))` ; `CHECK (exif_stripped = TRUE)` ; `CHECK (size_bytes > 0 AND size_bytes <= 2097152)` | Médias privés, vérifiés et sans EXIF GPS |
| **`agronomist_reviews`** | `id UUID PK`, `observation_id UUID FK`, `agronomist_user_id UUID FK`, `organization TEXT NOT NULL`, `differential_hypotheses JSONB NOT NULL`, `missing_data TEXT NOT NULL`, `uncertainty_level TEXT NOT NULL`, `prudent_guidance TEXT NOT NULL`, `limits_statement TEXT NOT NULL`, `sources TEXT`, `review_status TEXT NOT NULL DEFAULT 'published'`, `created_at`, `updated_at` | `CHECK (uncertainty_level IN ('faible','moderee','elevee'))` ; `CHECK (review_status IN ('draft','published','retracted'))` | Revue agronomique signée, séparée du constat |

### 2.5 Météo, Synchronisation, Incidents & Audit (`weather_cache`, `sync_operations`, `incident_reports`, `audit_logs`)

| Table | Colonnes clés & Types | Contraintes & Index | Rôle métier |
| :--- | :--- | :--- | :--- |
| **`weather_cache`** | `id UUID PK`, `country_code CHAR(2) FK`, `locality_code TEXT NOT NULL`, `locality_name TEXT NOT NULL`, `source_name TEXT NOT NULL`, `data_kind TEXT NOT NULL`, `resolution_note TEXT NOT NULL`, `fetched_at TIMESTAMPTZ NOT NULL`, `expires_at TIMESTAMPTZ NOT NULL`, `payload_json JSONB NOT NULL` | `UNIQUE (locality_code, source_name, data_kind)` ; `CHECK (data_kind IN ('forecast','observation','historical_estimate'))` | Cache météo sourcé + contrôle fraîcheur |
| **`sync_operations`** | `client_operation_id UUID PK`, `user_id UUID FK`, `entity_type TEXT NOT NULL`, `entity_id UUID NULL`, `action TEXT NOT NULL`, `status TEXT NOT NULL`, `response_status SMALLINT NOT NULL`, `response_body JSONB`, `processed_at TIMESTAMPTZ NOT NULL` | Index `(user_id, processed_at DESC)` | Garantit l’idempotence absolue hors ligne (anti-doublon) |
| **`incident_reports`** | `id UUID PK`, `reporter_user_id UUID FK`, `category TEXT NOT NULL`, `severity TEXT NOT NULL`, `target_entity_type TEXT`, `target_entity_id UUID`, `description TEXT NOT NULL`, `status TEXT NOT NULL DEFAULT 'open'`, `resolution_note TEXT`, `handled_by UUID FK NULL`, `created_at`, `resolved_at` | `CHECK (category IN ('agronomic_safety','security','privacy','technical'))` ; `CHECK (severity IN ('low','medium','high','critical'))` | Protocole d’incident & signalement (Sections 16 & 70) |
| **`audit_logs`** | `id BIGSERIAL PK`, `actor_user_id UUID FK NULL`, `actor_role TEXT`, `action TEXT NOT NULL`, `resource_type TEXT NOT NULL`, `resource_id TEXT`, `justification TEXT`, `ip_hash TEXT`, `outcome TEXT NOT NULL`, `created_at TIMESTAMPTZ NOT NULL` | Table append-only (permissions SQL révoquant `UPDATE`/`DELETE` pour le rôle applicatif) | Traçabilité sécurité et actions admin |

---

## 3. Stratégie de migrations & retour arrière (Section 29)
- **Outil** : **Alembic** versionné dans Git (`backend/alembic/versions/`).
- **Règle zéro perte** : chaque migration inclut une méthode `upgrade()` et `downgrade()` testées en CI ; les changements destructifs (suppression colonne) passent par un schéma en 2 étapes (*expand → migrate → contract*).
- **Jeux de données fictifs (seed)** : script séparé `seed_demo_fictif.py` réservé exclusivement aux environnements `dev` et `staging` (bloqué si `APP_ENV=production`), contenant des données explicitement préfixées `[FICTIF]`.

---

## 4. Questions de contrôle (Section 29)
1. **Preuve contexte Tchad** : `country_config` (`TD`), `location_mode='none'` par défaut, `start_date_precision` tolérant les dates approximatives, et `sync_operations` pour les coupures réseau répondent aux contraintes terrain tchadiennes.
2. **Données/compétences manquantes** : Validation juridique des durées de rétention avant purge automatique (Loi 007/PR/2015) et liste exacte des localités pilotes pour `weather_cache`.
3. **Cas d’échec & risques** : Suppression accidentelle d’historique (bloquée par tables append-only + `archived_at`) ; double insertion après coupure réseau (bloquée par PK `client_operation_id`).
4. **Vérification objective** : Tests d’intégration PostgreSQL vérifiant chaque contrainte `CHECK`, `UNIQUE`, rollback Alembic (`upgrade head → downgrade -1 → upgrade head`) et idempotence.

---

## 5. Contrôle de conformité du fichier (Section 01)
- **Chemin** : `docs/02_architecture/02_modele_donnees_postgresql.md`
- **Fonction** : Diagramme ER, dictionnaire complet des 19 tables PostgreSQL du MVP, contraintes d’intégrité et stratégie Alembic.
- **Dépendances** : `docs/01_specification/02_exigences_regles_metier_et_rbac.md`, `04_modeles_fiches_et_tracabilite.md`.
- **Commande de vérification** : Cohérence vérifiée avec les endpoints de `03_contrat_api_openapi_v1.md`.

