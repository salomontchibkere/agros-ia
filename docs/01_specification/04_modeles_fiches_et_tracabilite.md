# Phase 1.4 — Modèles de fiches, Contrôle qualité éditorial et Matrice de traçabilité

> **Sections PDF couvertes** : 58 (Matrice de traçabilité), 66 (Modèle de rapport agronomique), 67 (Modèle de fiche culturale), 68 (Modèle de fiche d’observation), 69 (Contrôle qualité des contenus)  
> **Statut** : Spécification Phase 1 — **Aucun code généré à ce stade**. Tous les exemples remplis sont explicitement marqués **EXEMPLE FICTIF**.

---

## 1. Modèle de fiche d’observation (Section 68)

Objectif : consigner fidèlement ce qui a été vu et déclaré, en séparant clairement la provenance de chaque information et en permettant le suivi dans le temps.

### 1.1 Structure normalisée
- **Identifiants & contexte** : `observation_id`, `client_operation_id`, `date_observation`, `auteur_id` + `role_auteur`, `exploitation_id`, `parcelle_id`, `campagne_id`, `culture`, `stade_declare` (facultatif).
- **Constat utilisateur (strictement séparé de toute interprétation)** :
  - `partie_plante` ∈ `{feuille, tige, fruit_epi, racine, plante_entiere, sol_eau, autre}`
  - `symptomes_guides[]` (dictionnaire validé par agronome local — `À VALIDER`)
  - `description_libre` (texte court)
  - `etendue` ∈ `{quelques_plants, une_zone, majorite_parcelle, inconnue}`
  - `duree_estimee` (ex. « 3 jours », « 1 semaine », « inconnue »)
  - `evolution` ∈ `{stable, aggravation, amelioration, inconnue}`
- **Médias & consentement** : `photos[]` (`media_id`, `score_qualite_technique`, `exif_supprime=true`, `consentement_stockage=true`, `consentement_partage_expert`).
- **Couches d’avis séparées** :
  - `avis_agent` : `{auteur_id, date, commentaire}` *(facultatif)*
  - `revue_agronome` : `{agronome_id, organisme, date, statut, hypotheses[], limites, recommandation_prudente}` *(facultatif)*
  - `preanalyse_ia` : **désactivée en MVP v1** (`null` ; réservée Phase 6 avec `model_version`, `abstention=true/false`, `limits`).
- **Historique** : `version`, `historique_modifications[]` (`date`, `auteur`, `champ`, `ancienne_valeur`, `nouvelle_valeur`).

### 1.2 Exemple de saisie (`EXEMPLE FICTIF — non issu de données terrain réelles`)
> - **Constat (Producteur P-042, 2026-07-14)** : Parcelle *Maraîchage Sud*, Culture *Tomate* (stade floraison déclarée). Partie : *Feuille*. Symptômes cochés : *Enroulement, jaunissement marginal*. Étendue : *Une zone (~15 % estimé)*. Durée : *4 jours*. Évolution : *Aggravation*. Photo : `img_8f2a.jpg` (nette, EXIF GPS retiré, consentement partage expert : Oui).  
> - **Statut** : `CONSTAT_UTILISATEUR — En attente de revue agronomique`. *(Aucune maladie ni traitement affiché automatiquement.)*

---

## 2. Modèle de rapport agronomique (Section 66)

Objectif : offrir à l’agronome un cadre structuré distinguant constat, hypothèses différentielles, incertitudes et validation signée.

### 2.1 Structure normalisée
1. **En-tête & Contexte** : date du rapport, référence observation(s), parcelle (anonymisable si export agrégé), zone géographique, culture et stade si connus.
2. **Rappel des symptômes rapportés** : reprise intacte du constat (sans le requalifier en diagnostic certain).
3. **Hypothèses différentielles** : classement explicite distinguant au besoin *maladie / ravageur / carence / stress hydrique / chaleur / dommage mécanique / vieillissement*.
4. **Données manquantes & Niveau d’incertitude** : ex. « absence d’examen des racines », « historique d’irrigation incomplet », niveau (`Faible`, `Modérée`, `Élevée`).
5. **Recommandations prudentes / Prochaines vérifications** : observations complémentaires à faire sur place, mesures culturales générales validées, ou nécessité d’une visite terrain. *Aucun dosage chimique non homologué localement.*
6. **Validation & Limites** : nom de l’agronome, organisme, date de signature, sources documentaires citées, zone de validité et mention des limites d’application.

### 2.2 Exemple de rapport (`EXEMPLE FICTIF`)
> **Rapport fictif #AGR-DEMO-01** — *Validé par : [Nom Agronome Fictif], [Organisme Fictif], Date : 2026-07-15, Zone d’application : Périurbain N’Djamena (exemple).*  
> - **Constat reçu** : Enroulement et jaunissement marginal des feuilles sur une zone de tomate en floraison (4 jours, aggravation).  
> - **Hypothèses différentielles** : (1) Stress hydrique ou thermique localisé ; (2) Attaque de ravageurs piqueurs-suceurs (ex. aleurodes/pucerons sous les feuilles) ; (3) Virose ou carence minérale.  
> - **Données manquantes (Incertitude : Élevée)** : pas de photo de la face inférieure des feuilles ni d’information sur la fréquence d’arrosage des 7 derniers jours.  
> - **Actions prudentes proposées** : Vérifier l’humidité du sol à 10 cm et observer le dessous des feuilles tôt le matin (présence d’insectes) ; envoyer une nouvelle photo nette de la face inférieure ou planifier une visite d’agent avant toute intervention.  
> - **Limite** : Cet avis repose uniquement sur une photo et une description déclarée ; il ne vaut pas examen complet au champ.

---

## 3. Modèle de fiche culturale & Contrôle qualité éditorial (Sections 67 & 69)

*(La bibliothèque de fiches culturales est planifiée en Phase v1.1 après validation par des agronomes tchadiens, mais son modèle de gouvernance est défini dès la Phase 1 pour garantir la compatibilité du schéma.)*

### 3.1 Champs obligatoires d’une fiche culturale (Section 67)
- `culture`, `noms_locaux_valides[]`, `pays=TD`, `zone_agroecologique`, `variete` (si applicable).
- `etapes_culturales[]` : nom étape, conditions préalables, période indicative (*jamais présentée comme calendrier universel*).
- `besoins_eau_sol` : uniquement si sourcés (référence bibliographique/organisme obligatoire).
- `problemes_frequents_et_signes_alerte[]` : signes observables documentés (sans prescription automatique).
- `metadonnees_editoriales` : `auteur`, `reviseur`, `validateur_agronome`, `organisme`, `sources[]`, `date_validation`, `date_prochaine_revision`, `version`, `statut` ∈ `{brouillon, en_revue, publiee, retiree}`, `motif_retrait_ou_correction`.

### 3.2 Workflow qualité éditorial (Section 69)
```text
[Brouillon] ──(Vérification sources, unités, zone, clarté)──> [En revue agronomique]
                                                                      │
                    ┌───────────(Refus / corrections)─────────────────┤
                    ▼                                                 ▼ (Signature validateur identifié)
               [Brouillon]                                        [Publiée] ──(Incident / obsolescence)──> [Retirée (motif journalisé)]
```
- **Critère bloquant** : aucune fiche ou notification sensible ne peut passer à l’état `publiee` sans validateur agronome identifié et sources renseignées.

---

## 4. Matrice de traçabilité initiale — MVP v1 (Section 58)

> **Règle Section 01 & 58** : statuts mis à jour avec preuves d’exécution réelles du 2026-11-26 (`pytest --cov=app` : `8/8` passés, `84 %` de couverture ; Alembic `upgrade → downgrade → upgrade` OK ; `npm run typecheck && npm run build` : `0` erreur, bundle PWA `84,34 Ko` gzippé ≤ `350 Ko`). Le passage à `accepté` interviendra après validation terrain (Phase 4/5).

| ID Exigence | Priorité | User Stories | Personas | Écrans | Domaine API *(implémenté)* | Tables / Données *(implémentées)* | Preuve d’exécution réelle (2026-11-26) | Statut actuel |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **EXG-UX-01** | Obligatoire | US-01..12 | P1–P4 | SCR-01..12 | Transversal | N/A (UI) | `tsc --noEmit` + `vite build` OK (`84,34 Ko` gzippé) | `testé (build)` |
| **EXG-UX-02** | Obligatoire | US-01..12 | P1–P4 | SCR-01..12 | Transversal | N/A (UI) | CSS haut contraste ≥44px compilé ; validation terrain Annexe 4 requise | `testé (build — terrain requis)` |
| **EXG-AUTH-01** | Obligatoire | US-01 | P1–P4 | SCR-02, SCR-10 | `/api/v1/auth/*`, `/api/v1/me/consents` | `users`, `consent_records` | `test_auth_and_consents.py` — **PASSED** | `testé (automatisé)` |
| **EXG-AUTH-02** | Obligatoire | US-01 | P1–P4 | SCR-02, SCR-10 | `/api/v1/auth/*` | `users`, `user_sessions` | `test_auth_and_consents.py` (Argon2id, 429, rotation, logout all) — **PASSED** | `testé (automatisé)` |
| **EXG-RBAC-01** | Obligatoire | US-02, 04, 07, 12 | Tous | SCR-01..12 | Tous endpoints | `users`, `agent_mandates` | `test_rbac_security.py` (API directe 403 tous rôles) — **PASSED** | `testé (automatisé)` |
| **EXG-RBAC-02** | Obligatoire | US-10, 12 | P2, P4, Admin | SCR-10, SCR-11, SCR-12 | `/api/v1/cooperatives/*`, `/api/v1/admin/*` | `cooperatives`, `agent_mandates`, `audit_logs` | `test_rbac_security.py` (révocation immédiate + motif admin) — **PASSED** | `testé (automatisé)` |
| **EXG-PARC-01** | Obligatoire | US-02 | P1, P2 | SCR-03, SCR-04 | `/api/v1/farms/*`, `/api/v1/plots/*` | `farms`, `plots`, `plot_area_history` | `test_farms_campaigns_events.py` (sans GPS + historique surface) — **PASSED** | `testé (automatisé)` |
| **EXG-CAMP-01** | Obligatoire | US-03 | P1, P2 | SCR-04 | `/api/v1/plots/*/campaigns`, `/campaigns/*/close` | `campaigns` | `test_farms_campaigns_events.py` (dates approx + clôture) — **PASSED** | `testé (automatisé)` |
| **EXG-EVT-01** | Obligatoire | US-04 | P1, P2 | SCR-05 | `/api/v1/campaigns/*/events`, `/events/*` | `plot_events`, `event_history` | `test_farms_campaigns_events.py` (historique corrections) — **PASSED** | `testé (automatisé)` |
| **EXG-OBS-01** | Obligatoire | US-05 | P1, P2, P3 | SCR-06, SCR-07 | `/api/v1/campaigns/*/observations`, `/observations/*` | `observations`, `observation_history` | `test_observations_media_reviews.py` (Constat ≠ Diagnostic) — **PASSED** | `testé (automatisé)` |
| **EXG-OBS-02** | Obligatoire | US-05 | P1, P2 | SCR-06, SCR-07 | `/api/v1/observations/*/media`, `/media/*` | `media_assets` + stockage privé | `test_observations_media_reviews.py` (0 EXIF, rejet faux MIME, URL signée, purge) — **PASSED** | `testé (automatisé)` |
| **EXG-SEC-01** | Obligatoire | US-05, 06, 07 | P1–P3, Admin | SCR-06, SCR-07, SCR-11, SCR-12 | `/api/v1/observations/*/reviews`, `/incidents` | `agronomist_reviews`, `incident_reports` | `test_observations_media_reviews.py` + `test_weather_dashboard_incidents.py` — **PASSED** | `testé (automatisé)` |
| **EXG-COOP-01** | Importante | US-07, 10 | P1–P4 | SCR-07, SCR-10, SCR-11 | `/api/v1/cooperatives/*`, `/mandates/*` | `cooperatives`, `coop_memberships`, `agent_mandates` | `test_rbac_security.py` — **PASSED** | `testé (automatisé)` |
| **EXG-MET-01** | Importante | US-09 | P1, P2, P4 | SCR-01, SCR-08 | `/api/v1/weather` | `weather_cache` | `test_weather_dashboard_incidents.py` (source, UTC+1, stale, unavailable) — **PASSED** | `testé (automatisé)` |
| **EXG-SYNC-01** | Obligatoire | US-04, 08 | P1, P2 | SCR-01, SCR-09 | `/api/v1/sync/push`, `/sync/pull` | `sync_operations` + `version` | `test_sync_offline_annexe6.py` (idempotence UUID + conflit 409) — **PASSED** | `testé (automatisé)` |
| **EXG-DASH-01** | Importante | US-11 | P1–P4 | SCR-01, SCR-04, SCR-11 | `/api/v1/dashboard`, `/plots/*/export` | Vues agrégées + CSV isolé | `test_weather_dashboard_incidents.py` (isolation CSV 403) — **PASSED** | `testé (automatisé)` |

### Contrôle anti-orphelins (Section 58)
- Exigences MVP v1 sans User Story : **0**
- Exigences MVP v1 sans test prévu : **0**
- User Stories sans exigence liée : **0**

---

## 5. Questions de contrôle (Sections 58, 66–69)
1. **Preuve contexte Tchad** : Les modèles de fiches imposent la contextualisation par zone agroécologique tchadienne, l’absence de calendrier universel, et la séparation stricte entre constat terrain et revue agronomique.
2. **Données/compétences manquantes** : Validation par un agronome tchadien du dictionnaire de symptômes (`symptomes_guides[]`) et rédaction des premières fiches culturales réelles (Phase v1.1).
3. **Cas d’échec & risques** : Publication accidentelle d’un brouillon non validé (bloqué par le workflow d’état et le RBAC), perte de traçabilité d’une exigence lors du développement (prévenue par la mise à jour obligatoire de la matrice à chaque phase).
4. **Vérification objective** : Contrôle de complétude (0 exigence orpheline, 0 test sans exigence) et validation humaine de la Phase 1 avant passage en Phase 2 (Architecture technique, schéma BDD, contrat OpenAPI et choix PWA vs Mobile).

---

## 6. Contrôle de conformité du fichier (Section 01)
- **Chemin** : `docs/01_specification/04_modeles_fiches_et_tracabilite.md`
- **Fonction** : Modèles structurés (observation, rapport agronomique, fiche culturale), workflow éditorial et matrice de traçabilité complète du MVP v1.
- **Dépendances** : `docs/01_specification/01_vision_personas_et_parcours.md`, `02_exigences_regles_metier_et_rbac.md`, `03_user_stories_ecrans_et_scenarios.md`.
- **Commande de vérification** : Contrôle d’intégrité des fichiers Phase 1 (`ls -la docs/01_specification/`) et revue humaine avant Phase 2.

