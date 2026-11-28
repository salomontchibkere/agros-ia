# Phase 1.2 — Catalogue d’exigences, Règles métier MVP et Matrice RBAC

> **Sections PDF couvertes** : 08 (Exigences transversales), 09 (Comptes & auth), 10 (Rôles & gouvernance), 11 (Exploitations & parcelles), 12 (Campagnes), 13 (Carnet), 14 (Observations & photos), 16 (Sécurité agronomique), 19 (Météo), 24 (Hors ligne & sync), 25 (Coopératives & agents), 26 (Tableau de bord), Annexe 5 (Permissions)  
> **Statut** : Spécification Phase 1 — **Aucun code généré à ce stade**.

---

## 1. Catalogue d’exigences vérifiables (Section 08)

Chaque exigence possède un identifiant unique, une priorité (`OBLIGATOIRE`, `IMPORTANTE`, `SOUHAITABLE`, `REPORTÉE`), une règle vérifiable et est reliée à la matrice de traçabilité (`04_modeles_fiches_et_tracabilite.md`).

| Code | Domaine | Priorité | Exigence vérifiable | États & Règles de validation |
| :--- | :--- | :--- | :--- | :--- |
| **EXG-UX-01** | Transversal | `OBLIGATOIRE` | Chaque écran gère explicitement les 5 états : `vide` (avec action suivante claire), `chargement`, `erreur` (message compréhensible + réessayer), `hors ligne` et `réussite`. | Français simple ; jamais d’écran blanc ni de code d’erreur brut exposé à l’utilisateur. |
| **EXG-UX-02** | Accessibilité | `OBLIGATOIRE` | Aucune information critique (statut sync, erreur, avertissement agronomique) n’est transmise uniquement par une couleur ou une icône seule ; contraste lisible en plein soleil et compatibilité écran ≥ 320 px. | Libellé texte obligatoire + icône ; cibles tactiles ≥ 44×44 px. |
| **EXG-AUTH-01** | Compte & Consentement | `OBLIGATOIRE` | L’inscription collecte uniquement les champs strictement nécessaires (`nom/pseudo`, `téléphone` ou `email`, `mot de passe`, `rôle`, `pays=TD`) et enregistre un consentement horodaté, versionné et granulaire (CGU/confidentialité, photos, GPS, partage coopérative). | Aucun partage coopérative/agent ni géolocalisation n’est activé par défaut. |
| **EXG-AUTH-02** | Authentification | `OBLIGATOIRE` | Les mots de passe sont hachés côté serveur avec Argon2id (ou bcrypt coût ≥ 12), jamais stockés ni journalisés en clair ; limitation des tentatives (rate limit), récupération protégée et révocation de toutes les sessions actives. | Blocage temporaire après 5 échecs consécutifs ; jetons courts + refresh révocable. |
| **EXG-RBAC-01** | Autorisations | `OBLIGATOIRE` | Toute opération (API et accès médias) vérifie côté serveur le rôle et le périmètre d’appartenance de l’utilisateur ; un accès direct par URL/API non autorisé retourne systématiquement `403 Forbidden` (ou `404` anti-énumération). | Rôles : `producteur`, `agent`, `agronome`, `coop_admin`, `admin`. |
| **EXG-RBAC-02** | Gouvernance & Audit | `OBLIGATOIRE` | Un agent n’accède qu’aux exploitations explicitement attribuées par mandat actif ; le retrait d’un membre d’une coopérative révoque immédiatement les accès partagés ; toute action administrative sensible exige un motif écrit et crée une entrée d’audit immuable. | Vérifié par tests d’autorisation automatisés (API directe). |
| **EXG-PARC-01** | Exploitations & Parcelles | `OBLIGATOIRE` | Un utilisateur autorisé peut créer, modifier et archiver une exploitation et ses parcelles (`nom`, `code`, `superficie > 0`, `unité`, `zone`, `localisation facultative`). Toute correction de superficie est journalisée sans effacer les campagnes passées. | Unités autorisées : `ha`, `m2`, `are` (+ note unité locale) ; GPS strictement facultatif. |
| **EXG-CAMP-01** | Campagnes | `OBLIGATOIRE` | Une parcelle peut contenir plusieurs campagnes successives (`culture`, `variété` facultative, `date_debut`, `precision_date` ∈ `{exacte, approximative, inconnue}`, `statut` ∈ `{active, cloturee, archivee}`). Clôturer ou démarrer une nouvelle campagne préserve intégralement l’historique. | Si date approximative : saisie mois/décade ou texte guidé autorisée. |
| **EXG-EVT-01** | Carnet d’événements | `OBLIGATOIRE` | Le carnet enregistre chronologiquement les événements (`semis`, `desherbage`, `irrigation`, `visite`, `intervention`, `intrant`, `recolte`, `autre`) avec `date`, `auteur`, `quantité + unité` (si applicable) et `notes`. La correction ou l’annulation conserve l’historique des versions (soft-cancel/audit). | Jamais de suppression silencieuse d’un événement historique. |
| **EXG-OBS-01** | Observations | `OBLIGATOIRE` | Une fiche d’observation enregistre un constat daté (`partie_plante`, `symptomes[]`, `etendue`, `duree`, `evolution`, `description`, `provenance`) sans jamais obliger l’utilisateur à sélectionner une maladie. | Statut initial obligatoire : `CONSTAT_UTILISATEUR`. |
| **EXG-OBS-02** | Photos & Médias | `OBLIGATOIRE` | Les photos sont validées côté client et serveur (formats `JPEG/PNG/WebP`, taille max configurée ex. 5 Mo avant compression / ≤ 800 Ko upload, vérification signature MIME réelle), compressées sans détruire les détails utiles, nettoyées de leurs métadonnées EXIF GPS, et stockées en privé avec accès par URL signée temporaire. | Suppression ou remplacement supprime également les miniatures/dérivés associés. |
| **EXG-SEC-01** | Sécurité agronomique | `OBLIGATOIRE` | L’interface et l’API séparent strictement `Constat utilisateur`, `Avis agent`, `Validation agronome` (signée, datée, avec limites) et (futur Phase 6) `Pré-analyse IA`. Aucune prescription automatique de pesticide, dose, mélange ou délai avant récolte n’est générée. Un bouton « Signaler un contenu erroné ou dangereux » est présent sur chaque fiche/avis. | Tout signalement crée un ticket prioritaire dans le protocole d’incident (Section 70). |
| **EXG-COOP-01** | Escalade & Coopératives | `IMPORTANTE` | Un producteur peut explicitement soumettre une observation pour avis à son agent/agronome rattaché, voir exactement qui a accès à ses données, et révoquer ce partage à tout moment. Les vues coopératives n’exposent que les agrégats ou dossiers consentis. | Traçabilité complète des partages et retraits. |
| **EXG-MET-01** | Météo sourcée | `IMPORTANTE` | L’écran météo affiche toujours : `localité/zone`, `type de donnée` (prévision vs observation vs estimation), `source` (ex. Open-Meteo), `heure de collecte` en fuseau `Africa/Ndjamena (UTC+1)`, `horizon`, et un bandeau `Données en cache / périmées` ou `Indisponible` en l’absence de donnée fraîche (jamais de valeur inventée). | Cache serveur + cache local client ; seuil de péremption explicite (ex. > 6 h). |
| **EXG-SYNC-01** | Hors ligne & Sync | `OBLIGATOIRE` | Les opérations essentielles (créer/modifier parcelle, campagne, événement, observation, photo) fonctionnent hors ligne via une file locale persistante. Chaque opération possède un `client_operation_id` (UUID v4) garantissant l’idempotence serveur. Les conflits de version (`version` / `updated_at`) ne sont jamais écrasés silencieusement. | Statuts visibles : `local`, `en_attente`, `synchronise`, `en_echec`, `conflit`. |
| **EXG-DASH-01** | Tableau de bord & Export | `IMPORTANTE` | Le tableau de bord affiche par persona les indicateurs définis (nombre de parcelles actives, campagnes en cours, observations en attente, éléments non synchronisés) avec période et données manquantes explicites. Export CSV/PDF limité strictement aux données autorisées par RBAC. | Aucun mélange de données d’autres utilisateurs dans un export. |

---

## 2. Règles métier critiques détaillées

### 2.1 Séparation stricte Constat vs Avis vs Diagnostic (Sections 14, 16, 68)
- **Constat (`observation`)** : ce que le producteur ou l’agent a vu/déclaré. Peut être modifié avec conservation d’historique. Ne contient jamais un verdict médical/phytosanitaire automatique.
- **Avis agent (`agent_note`)** : commentaire de terrain daté et nominatif d’un agent mandaté. Distinct de la validation d’un agronome.
- **Revue agronome (`agronomist_review`)** : avis structuré d’un compte au rôle `agronome` validé :
  - hypothèses différentielles (distinction obligatoire : maladie, ravageur, carence, stress hydrique, chaleur, dommage mécanique, vieillissement) ;
  - éléments manquants et niveau d’incertitude ;
  - conduite prudente recommandée (ou demande de visite terrain) ;
  - identité de l’agronome, organisme, date, sources et limites d’application.
- **Interdiction absolue** : le système ne génère jamais automatiquement un nom de produit chimique, une dose, un mélange ou un délai avant récolte.

### 2.2 Stratégie hors ligne et résolution de conflits (Section 24 & Annexe 6)
1. **Idempotence** : chaque requête de création/modification émise depuis le client porte un `client_operation_id` (UUID v4) stocké côté serveur dans une table `sync_operations` ; si la requête est rejouée après coupure réseau, le serveur renvoie le résultat initial sans créer de doublon.
2. **Détection de conflit (Optimistic Locking)** : chaque ressource mutable (`farm`, `plot`, `campaign`, `event`, `observation`) possède un entier `version` incrémenté côté serveur à chaque écriture. Si le client envoie `base_version < current_version` :
   - le serveur répond `409 Conflict` avec l’état serveur actuel ;
   - le client bascule l’opération en statut `conflit` dans `SCR-09` et présente la version locale et la version serveur à l’utilisateur (choix : « Garder la version serveur », « Appliquer ma version en conservant l’historique », ou « Créer une nouvelle entrée »).
3. **Persistance** : la file locale survit à la fermeture de l’application et au redémarrage du téléphone.

### 2.3 Règles de confidentialité des localisations et médias (Sections 23, 32, 34)
- **GPS facultatif** : une parcelle est 100 % valide sans latitude/longitude. Si fournies, elles sont classées comme **données sensibles** et masquées par défaut dans les agrégats coopératifs.
- **Médias privés** : aucun bucket public. Les fichiers sont validés (magic bytes), nettoyés des tags EXIF (notamment coordonnées GPS et identifiant appareil), stockés sous clé aléatoire non devinable et servis uniquement via URL signée à courte durée de vie (ex. 5 minutes) après vérification RBAC.

---

## 3. Matrice RBAC détaillée côté serveur (Section 10 & Annexe 5)

Légende : **L** = Lire · **C** = Créer · **M** = Modifier · **V** = Valider/Signer · **E** = Exporter · **S** = Supprimer/Archiver · **—** = Interdit (`403`).

| Ressource | `producteur` | `agent` | `agronome` | `coop_admin` | `admin` *(technique)* |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Son propre profil & consentements** | L, M, E, S *(compte)* | L, M, E, S *(compte)* | L, M, E, S *(compte)* | L, M, E, S *(compte)* | L *(métadonnées)*, M *(statut avec motif journalisé)* |
| **Exploitations & Parcelles** | L, C, M, S *(les siennes uniquement)* | L, C, M *(uniquement exploitations attribuées par mandat actif)* | L *(uniquement liées à une observation soumise)* | L *(agrégats ou parcelles explicitement partagées)* | — *(pas d’accès libre aux données privées ; audit obligatoire si support)* |
| **Campagnes & Carnet d’événements** | L, C, M, E *(ses parcelles)* | L, C, M *(exploitations attribuées, auteur tracé)* | L *(contexte d’une observation soumise)* | L, E *(agrégats anonymisés ou consentis)* | — |
| **Observations & Photos** | L, C, M, S *(les siennes)* | L, C, M *(exploitations attribuées ; ajout note agent)* | L *(observations soumises pour revue)* | L *(agrégats ou partagées avec consentement)* | — *(sauf modération incident signalé, tracé)* |
| **Revue / Validation agronomique** | L *(sur ses observations)* | L *(sur dossiers attribués)* | L, C, M, V *(ses revues signées)* | L *(statut agrégé ou consenti)* | — |
| **Fiches culturales *(Phase suivante / admin éditorial)*** | L *(publiées uniquement)* | L *(publiées)* | L, C, M, V *(brouillon → validé → retiré)* | L *(publiées)* | L, M *(retrait d’urgence journalisé)* |
| **Coopératives & Mandats agents** | L *(ses adhésions)*, S *(quitter groupe & révoquer accès)* | L *(ses mandats)* | — | L, C, M, S *(son groupe : invitations, mandats, retraits)* | L, V *(création coopérative/validation rôles, journalisé)* |
| **Météo sourcée** | L | L | L | L | L, M *(config sources/cache)* |
| **Signalements d’incidents** | C, L *(les siens)* | C, L *(les siens)* | C, L *(dossiers assignés)* | C, L *(les siens)* | L, M *(traitement & désactivation urgence, journalisé)* |
| **Journaux d’audit & Configuration pays** | — | — | — | — | L, M *(journalisé ; jamais de suppression des logs d’audit)* |

> **Règle Annexe 5** : Le rôle `admin` est strictement technique et ne donne **jamais** un accès libre sans audit aux données privées des producteurs. Toute consultation exceptionnelle (incident critique / support) requiert un motif enregistré dans le journal d’audit.

---

## 4. Questions de contrôle (Sections 08–14, 16, 19, 24–26)
1. **Preuve contexte Tchad** : Le GPS facultatif, la tolérance aux dates approximatives, la compression photo sans EXIF, le fuseau `Africa/Ndjamena` et la file hors ligne idempotente répondent directement aux contraintes terrain tchadiennes documentées dans le cahier des charges.
2. **Données/compétences manquantes** : Validation juridique (Loi n° 007/PR/2015 / ANSICE) des durées exactes de conservation et mentions légales ; validation par un agronome tchadien du dictionnaire de symptômes guidés.
3. **Cas d’échec & risques** : Contournement d’interface via appels API directs (couvert par RBAC serveur + tests d’intrusion API), conflits de synchronisation multi-appareils (couvert par `version` + `409 Conflict`), exposition d’une photo par URL devinable (couvert par stockage privé + URLs signées).
4. **Vérification objective** : Chaque exigence `EXG-*` ci-dessus est reliée à au moins un test automatisé et un critère d’acceptation vérifiable dans `04_modeles_fiches_et_tracabilite.md`.

---

## 5. Contrôle de conformité du fichier (Section 01)
- **Chemin** : `docs/01_specification/02_exigences_regles_metier_et_rbac.md`
- **Fonction** : Catalogue d’exigences codifiées (`EXG-*`), règles métier critiques du MVP, stratégie hors ligne/conflits et matrice RBAC complète côté serveur.
- **Dépendances** : `docs/01_specification/01_vision_personas_et_parcours.md`, `AGROSMART_AI_PROMPT_70_PAGES_MINIMUM_VERSION_INTEGRALE.pdf`.
- **Commande de vérification** : Contrôle croisé avec la matrice de traçabilité (`04_modeles_fiches_et_tracabilite.md`) pour vérifier qu’aucune exigence n’est orpheline.

