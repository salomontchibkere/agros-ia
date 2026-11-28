# Phase 2.3 — Contrat d’API REST OpenAPI v1 (Backend)

> **Section PDF couverte** : 28 (Backend et API), 09, 10, 11–14, 16, 19, 24, 25, 26  
> **Statut** : Spécification Phase 2 — **Aucun code backend généré avant validation de la Phase 2**.

---

## 1. Conventions transversales d’API (Section 28)

- **Préfixe versionné** : `/api/v1` (ex. `/api/v1/farms`).
- **Format** : JSON UTF-8 (`application/json`), dates ISO 8601 (`YYYY-MM-DD`), horodatages UTC ISO 8601 (`YYYY-MM-DDTHH:MM:SSZ`).
- **Authentification** :
  - `Authorization: Bearer <access_token>` (JWT court : 15 min) + rotation de `refresh_token` stocké haché en base (`user_sessions`, 14 jours, révocable).
- **Idempotence** : en-tête obligatoire `X-Client-Operation-Id: <uuid-v4>` sur les endpoints d’écriture critiques et dans les lots `/sync/push`.
- **Pagination standard** : `?limit=20&offset=0` (max `limit=100`), réponse enveloppée `{ "items": [...], "total": 42, "limit": 20, "offset": 0 }`.
- **Format d’erreur uniforme** :
```json
{
  "error": {
    "code": "CONFLICT_VERSION",
    "message": "Cette parcelle a été modifiée ailleurs. Veuillez comparer les deux versions.",
    "details": { "client_version": 1, "server_version": 2 },
    "request_id": "req_01J..."
  }
}
```
- **Limites de débit (Rate Limiting)** :
  - `/api/v1/auth/login` & `/auth/recover` : 5 requêtes / 15 min par IP + compte (HTTP `429`).
  - Endpoints standards authentifiés : 120 req/min par utilisateur.
  - Upload médias : 20 fichiers/heure par utilisateur.

---

## 2. Catalogue complet des endpoints MVP v1

### 2.1 Santé, Configuration & Authentification (`/health`, `/config`, `/auth`)

| Méthode & Route | Rôles autorisés | Rôle fonctionnel | Codes clés |
| :--- | :--- | :--- | :--- |
| `GET /api/v1/health` | Public | Vérifie santé API + connectivité BDD (sans fuiter d’info sensible) | `200`, `503` |
| `GET /api/v1/config/countries/TD` | Public | Retourne config active Tchad (fuseau, unités autorisées, régions, version CGU, `ai_enabled: false`) | `200` |
| `POST /api/v1/auth/register` | Public | Inscription minimale + enregistrement des consentements initiaux (`terms_privacy` obligatoire) | `201`, `400`, `409`, `422` |
| `POST /api/v1/auth/login` | Public | Connexion (`phone` ou `email` + `password`) → `access_token` + `refresh_token` | `200`, `401`, `429` |
| `POST /api/v1/auth/refresh` | Session valide | Rotation du refresh token et nouvel access token | `200`, `401` |
| `POST /api/v1/auth/logout` | Authentifié | Révoque la session courante (`?all=true` révoque toutes les sessions) | `204`, `401` |

### 2.2 Profil, Consentements & Confidentialité (`/me`)

| Méthode & Route | Rôles autorisés | Rôle fonctionnel | Codes clés |
| :--- | :--- | :--- | :--- |
| `GET /api/v1/me` | Authentifié | Lit son profil, ses rôles, ses consentements actifs et ses partages | `200` |
| `PATCH /api/v1/me` | Authentifié | Met à jour nom, langue préférée ou contact | `200`, `422` |
| `POST /api/v1/me/consents` | Authentifié | Active ou révoque un consentement (`photo_storage`, `gps_location`, `coop_sharing`, `expert_review`) | `201`, `422` |
| `DELETE /api/v1/me` | Authentifié | Demande fermeture / suppression compte selon politique de conservation | `202`, `401` |

### 2.3 Exploitations, Parcelles & Campagnes (`/farms`, `/plots`, `/campaigns`)

| Méthode & Route | Rôles autorisés | Contrôle RBAC serveur | Codes clés |
| :--- | :--- | :--- | :--- |
| `GET /api/v1/farms` | `producteur`, `agent` | Producteur : les siennes ; Agent : uniquement exploitations sous mandat `active` | `200` |
| `POST /api/v1/farms` | `producteur`, `agent` | Crée une exploitation (idempotent via `X-Client-Operation-Id`) | `201`, `422` |
| `PATCH /api/v1/farms/{farm_id}` | Propriétaire, Agent mandaté `can_write` | Vérifie `base_version` ; sinon `409 Conflict` | `200`, `403`, `404`, `409` |
| `GET /api/v1/farms/{farm_id}/plots` | Propriétaire, Agent mandaté | Liste parcelles actives/archivées | `200`, `403`, `404` |
| `POST /api/v1/farms/{farm_id}/plots` | Propriétaire, Agent mandaté `can_write` | Crée parcelle (GPS strictement facultatif ; bloque GPS si consentement `gps_location` absent) | `201`, `403`, `422` |
| `PATCH /api/v1/plots/{plot_id}` | Propriétaire, Agent mandaté `can_write` | Si `area_value`/`area_unit` change, écrit dans `plot_area_history` ; vérifie `base_version` | `200`, `403`, `409`, `422` |
| `GET /api/v1/plots/{plot_id}/campaigns` | Propriétaire, Agent mandaté | Liste campagne active + historique complet | `200`, `403` |
| `POST /api/v1/plots/{plot_id}/campaigns` | Propriétaire, Agent mandaté `can_write` | Crée campagne (tolère `start_date_precision=approximate|unknown`) | `201`, `403`, `422` |
| `POST /api/v1/campaigns/{campaign_id}/close` | Propriétaire, Agent mandaté `can_write` | Clôture campagne sans perdre l’historique | `200`, `403`, `409` |

### 2.4 Carnet d’événements, Observations, Médias & Revues (`/events`, `/observations`, `/media`, `/reviews`)

| Méthode & Route | Rôles autorisés | Contrôle RBAC & Sécurité métier | Codes clés |
| :--- | :--- | :--- | :--- |
| `GET /api/v1/campaigns/{campaign_id}/events` | Propriétaire, Agent mandaté, Agronome *(si obs soumise)* | Filtres `?type=&from=&to=` | `200`, `403` |
| `POST /api/v1/campaigns/{campaign_id}/events` | Propriétaire, Agent mandaté `can_write` | Enregistre événement daté avec auteur + unité/quantité | `201`, `403`, `422` |
| `PATCH /api/v1/events/{event_id}` | Propriétaire, Agent mandaté `can_write` | Sauvegarde l’état précédent dans `event_history` ; supporte `is_cancelled=true` | `200`, `403`, `409` |
| `GET /api/v1/campaigns/{campaign_id}/observations` | Propriétaire, Agent mandaté, Agronome *(si soumise)* | Retourne constat + avis agent + revue agronome dans des objets séparés | `200`, `403` |
| `POST /api/v1/campaigns/{campaign_id}/observations` | Propriétaire, Agent mandaté `can_write` | Crée constat sans jamais exiger une maladie (`provenance` fixé côté serveur) | `201`, `403`, `422` |
| `POST /api/v1/observations/{obs_id}/media` | Propriétaire, Agent mandaté `can_write` | Vérifie consentement `photo_storage`, magic bytes, taille ≤ 2 Mo, retire EXIF, stocke en privé | `201`, `400`, `403`, `413`, `415` |
| `GET /api/v1/media/{media_id}/signed-url` | Autorisé sur l’observation parente | Retourne `{ "url": "...", "expires_in_seconds": 300 }` | `200`, `403`, `404` |
| `DELETE /api/v1/media/{media_id}` | Propriétaire, Agent auteur | Supprime original + miniature du stockage objet et marque `deleted_at` | `204`, `403` |
| `GET /api/v1/reviews/queue` | `agronome` | Uniquement les observations avec `shared_for_review=true` | `200`, `403` |
| `POST /api/v1/observations/{obs_id}/reviews` | `agronome` | Publie revue signée (hypothèses, données manquantes, incertitude, limites obligatoires) | `201`, `403`, `422` |

### 2.5 Synchronisation, Météo, Coopératives, Incidents & Exports

| Méthode & Route | Rôles autorisés | Rôle fonctionnel | Codes clés |
| :--- | :--- | :--- | :--- |
| `POST /api/v1/sync/push` | `producteur`, `agent` | Traite un lot d’opérations hors ligne (`client_operation_id`, `base_version`, `entity_type`, `payload`) → résultats par opération (`applied`, `duplicate`, `conflict`, `error`) | `200`, `401`, `422` |
| `GET /api/v1/sync/pull?since=<iso>` | `producteur`, `agent` | Récupère les changements serveur autorisés depuis `since` | `200`, `401` |
| `GET /api/v1/weather?locality_code=TD-NDJ` | Authentifié | Retourne météo sourcée (`source_name`, `data_kind`, `fetched_at`, `timezone`, `is_stale`, `limits_note`) ou état `unavailable` | `200`, `404` |
| `POST /api/v1/cooperatives/{coop_id}/members/{user_id}/revoke` | `coop_admin` ou le membre lui-même | Révoque immédiatement l’adhésion et les mandats liés | `200`, `403` |
| `POST /api/v1/incidents` | Authentifié | Signale un contenu dangereux, une erreur agronomique ou un incident sécurité | `201`, `422` |
| `GET /api/v1/dashboard` | Authentifié | Indicateurs filtrés par persona, période et données manquantes explicites | `200` |
| `GET /api/v1/plots/{plot_id}/export?format=csv` | Propriétaire, Agent mandaté | Exporte uniquement le carnet de cette parcelle (isolation stricte) | `200`, `403` |
| `POST /api/v1/admin/users/{user_id}/role` | `admin` | Change un rôle (`agent`/`agronome`) — exige `justification` non vide, écrit `audit_logs` | `200`, `400`, `403` |

---

## 3. Exemple de contrat JSON : `POST /api/v1/sync/push`

```json
// Requête
{
  "operations": [
    {
      "client_operation_id": "550e8400-e29b-41d4-a716-446655440000",
      "entity_type": "plot",
      "action": "update",
      "entity_id": "7c9e6679-7425-40de-944b-e07fc1f90ae7",
      "base_version": 1,
      "payload": { "area_value": 1.25, "area_unit": "ha", "change_reason": "Remesure terrain" }
    }
  ]
}

// Réponse (cas conflit non silencieux)
{
  "results": [
    {
      "client_operation_id": "550e8400-e29b-41d4-a716-446655440000",
      "status": "conflict",
      "http_status": 409,
      "server_version": 2,
      "server_state": { "area_value": 1.40, "area_unit": "ha", "updated_at": "2026-07-10T09:12:00Z" }
    }
  ]
}
```

---

## 4. Questions de contrôle (Section 28)
1. **Preuve contexte Tchad** : Le batch `/sync/push` idempotent réduit le nombre de requêtes sur réseau 2G/3G lent ; la météo porte systématiquement sa provenance et son état de péremption.
2. **Données/compétences manquantes** : Validation du catalogue exact des `locality_code` pilotes au Tchad.
3. **Cas d’échec & risques** : Contournement RBAC via changement d’ID dans l’URL (bloqué côté serveur par contrôle d’appartenance/mandat systématique) ; rejeu réseau créant doublons (bloqué par `sync_operations`).
4. **Vérification objective** : Spécification OpenAPI auto-générée vérifiée par tests d’intégration Pytest couvrant tous les codes `200/201/400/401/403/404/409/415/422/429`.

---

## 5. Contrôle de conformité du fichier (Section 01)
- **Chemin** : `docs/02_architecture/03_contrat_api_openapi_v1.md`
- **Fonction** : Spécification complète des endpoints REST `/api/v1`, conventions JSON, sécurité RBAC par route et contrat de synchronisation.
- **Dépendances** : `docs/02_architecture/02_modele_donnees_postgresql.md`, `docs/01_specification/02_exigences_regles_metier_et_rbac.md`.
- **Commande de vérification** : Alignement vérifié avec la matrice de traçabilité (`04_modeles_fiches_et_tracabilite.md`).

