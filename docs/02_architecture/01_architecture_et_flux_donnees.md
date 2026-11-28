# Phase 2.1 — Architecture logicielle générale, Flux de données et Choix Client (PWA vs Mobile)

> **Sections PDF couvertes** : 27 (Architecture générale), 30 (Frontend & Design System), 31 (Application mobile ou PWA), 40 (Performance & faible connectivité), 41 (Accessibilité & multilinguisme), 64 (Spécification des flux de données)  
> **Statut** : Spécification Phase 2 — **Aucun code applicatif généré avant validation de la Phase 2**.

---

## 1. Architecture logicielle générale : Monolithe modulaire (Section 27)

Pour maîtriser les coûts, la sécurité, la testabilité et la maintenance sur Ubuntu/Linux, le backend adopte une architecture **Monolithe modulaire** : un seul livrable déployable divisé en modules métier strictement isolés (aucune dépendance circulaire, accès à la base uniquement via le repository du module propriétaire).

### 1.1 Diagramme de contexte (Mermaid)

```mermaid
flowchart LR
    P["Producteur / Maraîcher (Mobile modeste, hors ligne)"] --> APP["AGROSMART AI (Client PWA Offline-First)"]
    A["Agent de terrain (Mobile / Tablette)"] --> APP
    G["Agronome (Web / Mobile)"] --> APP
    C["Responsable Coopérative (Web)"] --> APP
    ADM["Administrateur technique (Web audité)"] --> APP

    APP <-->|"HTTPS / JSON + Sync Idempotente"| API["API Monolithe Modulaire AGROSMART"]
    API <--> DB[("PostgreSQL (Données & Historique)")]
    API <--> OBJ[("Stockage Objet Privé S3/MinIO (Photos)")]
    API -->|"Adaptateur + Cache serveur"| MET["Sources Météo (ex. Open-Meteo / ANAM à confirmer)"]
```

### 1.2 Diagramme de conteneurs & frontières des modules

```mermaid
flowchart TB
    subgraph Client["Client Terrain & Web (React + TypeScript + PWA)"]
        UI["Design System Sobre (i18n FR simple)"]
        LOCAL[("IndexedDB (Cache local + File Sync UUID)")]
        CAM["Module Photo Client (Guide + Compression + Check flou)"]
        UI <--> LOCAL
        UI <--> CAM
    end

    subgraph Backend["Backend Monolithe Modulaire (Python 3.10+ + FastAPI)"]
        GW["Middleware : TLS, Rate Limit, Request-ID, Logs structurés"]
        M_AUTH["Module auth (Argon2id, JWT, Sessions révocables)"]
        M_RBAC["Module rbac_mandates (Permissions serveur, Coopératives)"]
        M_CONS["Module consents (Consentements granulaires versionnés)"]
        M_FARM["Module farms_plots (Exploitations, Parcelles, Historique)"]
        M_CAMP["Module campaigns_events (Campagnes, Carnet immuable)"]
        M_OBS["Module observations_reviews (Constats, Avis, Signalements)"]
        M_MED["Module media (Validation MIME, Strip EXIF, URL signée)"]
        M_MET["Module weather (Adaptateur fournisseur + Cache péremption)"]
        M_SYNC["Module sync (Idempotence UUID, Version 409 Conflict)"]
        M_CFG["Module country_config (TD par défaut, extensible CEMAC)"]
        M_AUD["Module audit (Journal immuable actions sensibles)"]

        GW --> M_AUTH
        GW --> M_RBAC
        M_RBAC --> M_FARM
        M_RBAC --> M_CAMP
        M_RBAC --> M_OBS
        M_RBAC --> M_MED
        M_RBAC --> M_MET
        M_SYNC --> M_FARM
        M_SYNC --> M_CAMP
        M_SYNC --> M_OBS
    end

    Client <-->|"HTTPS REST /api/v1"| GW
    Backend <--> PG[("PostgreSQL 16")]
    M_MED <--> S3[("Stockage Objet Privé (MinIO / S3)")]
    M_MET -.->|"Requêtes espacées + Cache"| EXT_MET["Fournisseur Météo Externe"]
```

### 1.3 Règles d’isolation inter-modules (anti-dette technique)
1. **Zéro dépendance circulaire** : les modules métier (`farms_plots`, `campaigns_events`, `observations_reviews`) dépendent de `rbac_mandates`, `country_config` et `audit`, jamais l’inverse.
2. **Accès BDD encapsulé** : chaque module possède ses modèles SQLAlchemy, ses schémas Pydantic, ses services métier et ses tests unitaires/intégration.
3. **Préparation IA Phase 6 sans couplage** : le module `observations_reviews` expose une interface abstraite `PreAnalysisPort` actuellement câblée sur `DisabledPreAnalysisAdapter` (qui retourne explicitement `enabled=false, reason="IA non activée en MVP v1"`). Aucun modèle non validé ne peut s’exécuter.
4. **Environnements strictement séparés** : `development` (local Ubuntu + Docker Compose), `staging` (pré-production avec données fictives), `production` (pilote Tchad avec sauvegardes chiffrées et approbations manuelles).

---

## 2. Comparaison des options techniques (Section 27 & 28)

| Composant | Option retenue (Proposition) | Alternatives évaluées | Avantages | Limites & Dépendances |
| :--- | :--- | :--- | :--- | :--- |
| **Backend API** | **Python 3.10+ + FastAPI + SQLAlchemy 2 + Alembic** | Node.js/NestJS ; Django/DRF | OpenAPI automatique, typage strict Pydantic, excellent écosystème traitement d’images (Pillow) et futur ML Phase 6 sans changer de langage | Demande rigueur sur structure modulaire et async/sync BDD |
| **Base de données** | **PostgreSQL 14+** *(sans PostGIS en v1)* | SQLite (trop limité multi-utilisateurs/concurrence), MySQL | Intégrité transactionnelle, contraintes `CHECK`, JSONB contrôlé, prêt pour PostGIS ultérieur si besoin | Demande sauvegardes automatisées (`pg_dump` + WAL) |
| **Stockage médias** | **Stockage objet privé compatible S3** (MinIO en local/VPS ou S3 managé privé) | Stockage disque local seul | URLs signées natives, séparation code/médias, migration hébergeur facile | Coût stockage/bande passante à surveiller via quotas |
| **Frontend Web/Mobile** | **React 19 + TypeScript + Vite + PWA (Workbox + IndexedDB/Dexie)** | Flutter (Android/iOS), React Native, HTML/HTMX | Un seul codebase pour Producteur mobile + Agent + Agronome + Admin ; poids léger ; mise à jour instantanée sans Play Store bloquant | Voir benchmark obligatoire PWA vs Android ci-dessous (Section 31) |

---

## 3. Comparaison PWA offline-first vs Application Android dédiée (Section 31)

> **Règle Section 31** : la décision définitive doit être validée par un **prototype testé sur smartphone Android modeste**, pas par préférence de développeur.

| Critère terrain (Tchad) | Option A : **PWA Offline-First (React + TS + IndexedDB)** | Option B : **Application Android dédiée (Flutter / Kotlin)** |
| :--- | :--- | :--- |
| **Coût & délai MVP** | **Très favorable** : 1 seule base de code (mobile + bureau agronome/coopérative) | Plus élevé : double maintenance Web (agronome/admin) + Mobile |
| **Taille & installation** | **Très léger** (~300–600 Ko de bundle initial), installable via lien/QR code sans compte Google Play | APK de ~15–40 Mo ; distribution Play Store (frais/revue) ou sideloading APK risqué |
| **Mode hors ligne & persistance** | Très bon sur Chrome Android (Service Worker + IndexedDB persistant), mais le système peut purger le cache si stockage téléphone quasi plein (`StorageManager.persist()` requis) | **Supérieur** : SQLite natif très résistant à la purge OS et aux fermetures forcées |
| **Caméra & compression photo** | Correct via `<input type="file" accept="image/*" capture="environment">` + Canvas/WebP compression ; contrôle exposition moins fin | **Supérieur** : contrôle natif autofocus, résolution, prévisualisation temps réel |
| **Notifications hors ligne** | Push Web supporté sur Chrome Android (avec réseau), limité pour rappels locaux hors ligne stricts | **Supérieur** : rappels locaux natifs même 100 % hors ligne |
| **Mises à jour** | Transparentes et rapides (correction critique immédiate) | Nécessite téléchargement d’une nouvelle version |

### Décision de gouvernance proposée (`D-05`)
- **Démarrer le développement MVP (Phase 3) en PWA Offline-First** (permettant de livrer simultanément l’interface Producteur, Agent, Agronome et Admin avec coût minimal).
- **Protocole de validation obligatoire dès la fin du premier incrément** : tester sur un smartphone Android d’entrée de gamme (≤ 2–3 Go RAM, Chrome Android) : (1) prise/compression de 5 photos, (2) création hors ligne + fermeture forcée + redémarrage, (3) mesure RAM/poids réseau. Si la purge IndexedDB ou la caméra échoue en conditions réelles, encapsuler le client via **Capacitor** (SQLite natif + plugin Caméra natif) tout en conservant 95 % du code TypeScript.

---

## 4. Spécification des flux de données (Section 64)

### 4.1 Flux 1 — Opération métier & Synchronisation hors ligne
```mermaid
sequenceDiagram
    participant U as Utilisateur (Mobile)
    participant IDB as IndexedDB Local
    participant API as FastAPI (/api/v1/sync)
    participant DB as PostgreSQL

    U->>IDB: Saisit parcelle / événement / observation (hors ligne)
    IDB-->>U: Enregistré localement (UUID op_id, statut=en_attente)
    Note over U,IDB: Fermeture app / redémarrage → données conservées
    U->>API: Retour réseau : POST /sync/push [op_id, base_version, payload] (TLS 1.3 + JWT)
    API->>DB: Vérifie RBAC + vérifie op_id dans sync_operations
    alt op_id déjà traité
        API-->>U: 200 OK (résultat idempotent existant, zéro doublon)
    else base_version < current_version
        API-->>U: 409 Conflict (version serveur + diff)
        U->>IDB: Passe en statut=conflit (arbitrage manuel sur SCR-09)
    else Valide
        API->>DB: Transaction atomique (écrit ressource + version++ + sync_operations + history)
        API-->>U: 200 OK (new_version, server_id)
        U->>IDB: Passe en statut=synchronise
    end
```

### 4.2 Flux 2 — Flux image sécurisé (Observation → Stockage privé)
1. **Capture & Prétraitement client** : contrôle poids/format, redimensionnement max `1600 px` côté long, compression JPEG/WebP cible `≤ 600 Ko`, contrôle netteté basique (variance Laplacien) avec option de reprise.
2. **Téléversement authentifié** : `POST /api/v1/observations/{id}/media` (vérification RBAC + consentement photo actif + quota utilisateur).
3. **Assainissement serveur (Pillow)** : vérification *magic bytes* (rejet tout fichier non JPEG/PNG/WebP), décodage et ré-encodage propre **supprimant 100 % des métadonnées EXIF (GPS, modèle appareil)**, génération miniature `320 px`.
4. **Stockage privé** : écriture chiffrée dans le bucket privé S3/MinIO sous clé UUID aléatoire (`media/{tenant_hash}/{media_uuid}.webp`).
5. **Consultation** : le client demande `GET /api/v1/media/{media_id}/signed-url` → vérification RBAC serveur → URL signée valide **300 secondes** (5 min).
6. **Suppression** : `DELETE /api/v1/media/{media_id}` → suppression immédiate de l’objet original + miniature dans S3/MinIO + marquage `deleted_at` en base (journalisé).

### 4.3 Flux 3 — Météo sourcée et mise en cache
1. Le client demande `GET /api/v1/weather?locality_code=TD-NDJ`.
2. Le serveur consulte `weather_cache` en PostgreSQL :
   - Si donnée valide (`age <= 3 h`) : renvoi immédiat (économise les quotas API externes).
   - Sinon : appel serveur vers l’adaptateur météo (`Open-Meteo` en dev/non-commercial, plan commercial ou ANAM selon décision pilote), stockage avec `source_name`, `fetched_at_utc`, `horizon_days`, `resolution_note`.
   - Si fournisseur externe indisponible : renvoi du dernier cache avec `is_stale=true` et `stale_warning`, ou `status="unavailable"` (jamais de valeur inventée).
3. Le client met en cache la réponse dans IndexedDB avec son horodatage pour affichage hors ligne honnête.

---

## 5. Design System sobre, Performance faible connectivité & i18n (Sections 30, 40, 41)

### 5.1 Budget de performance (Section 40)
- **Poids initial (1re visite)** : `≤ 350 Ko` gzippé (HTML + CSS + JS) ; zéro vidéo, zéro animation lourde, zéro bibliothèque cartographique chargée au démarrage.
- **Poids d’une requête JSON courante** : `≤ 20 Ko` (pagination par défaut `limit=20`, champs minimaux).
- **Poids d’une photo uploadée** : cible `250–600 Ko` (max absolu serveur `2 Mo`).
- **Temps d’interaction hors ligne** : `< 300 ms` (lecture/écriture IndexedDB).
- **Tests réseau lent obligatoires (Phase 3)** : profil simulé *Slow 3G* (`400 kbps`, `400 ms` RTT) et coupures intermittentes.

### 5.2 Design System & Accessibilité terrain (Sections 30 & 41)
- **Palette à haut contraste** (ratio WCAG AA ≥ 4,5:1, lisible au soleil) : fond blanc/gris très clair `#F8FAFC`, texte principal `#0F172A`, primaire vert agricole `#166534`, alerte orange `#B45309`, danger rouge `#B91C1C`, statut hors ligne bleu-gris `#334155`.
- **Composants normalisés** : `StatusBanner` (réseau/sync), `SafetyDisclaimer` (`Constat ≠ Diagnostic`), `ActionCard`, `FormField` (avec erreur explicite), `EmptyState`, `ErrorState`, `ConflictResolver`.
- **Internationalisation (i18n)** : toutes les chaînes externalisées dans des fichiers de traduction (`i18n/fr.json`), formats de date/nombre liés à `country_config` (`fr-TD`, `Africa/Ndjamena`), architecture prête pour le sens d’écriture `RTL` (`dir="rtl"`) le jour où l’arabe tchadien sera traduit et relu par des locuteurs qualifiés.

---

## 6. Questions de contrôle (Sections 27, 30, 31, 40, 41, 64)
1. **Preuve contexte Tchad** : Le monolithe modulaire évite les coûts de microservices ; la PWA légère + cache météo serveur + compression photo ciblée `≤ 600 Ko` + mode hors ligne IndexedDB répondent directement aux réseaux instables et appareils modestes.
2. **Données/compétences manquantes** : Mesure réelle sur un smartphone Android tchadien d’entrée de gamme (ram/caméra/purge IndexedDB) à exécuter dès le premier prototype Phase 3.
3. **Cas d’échec & risques** : Purge du stockage navigateur par Android sous pression mémoire (mitigation : `navigator.storage.persist()` + alerte quota + plan de repli Capacitor SQLite).
4. **Vérification objective** : Tests automatisés de poids de bundle, tests Lighthouse/accessibilité, tests de synchronisation hors ligne (Annexe 6) et tests d’intégration flux média/météo.

---

## 7. Contrôle de conformité du fichier (Section 01)
- **Chemin** : `docs/02_architecture/01_architecture_et_flux_donnees.md`
- **Fonction** : Architecture monolithe modulaire, diagrammes de contexte/conteneurs/flux, comparaison PWA vs Android, budget de performance et règles UX/i18n.
- **Dépendances** : `docs/01_specification/02_exigences_regles_metier_et_rbac.md`, `03_user_stories_ecrans_et_scenarios.md`.
- **Commande de vérification** : Revue croisée avec `02_modele_donnees_postgresql.md` et `03_contrat_api_openapi_v1.md`.
