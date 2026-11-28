# Phase 2.4 — Sécurité, Conformité (Loi 007/PR/2015), Hébergement, Budget et Licences

> **Sections PDF couvertes** : 32 (Médias), 33 (Sécurité), 34 (Confidentialité & conformité), 35 (Observabilité), 38 (Déploiement & hébergement), 39 (Sauvegarde & reprise), 43 (Budget & coûts), 54 (Propriété intellectuelle & licences), Annexe 7 (Checklist sécurité)  
> **Statut** : Spécification Phase 2 — **Aucun secret ni code déployé à ce stade**. Les chiffrages budgétaires sont explicitement étiquetés `ESTIMATION INDICATIVE À CONFIRMER`.

---

## 1. Modèle de menace & Sécurité applicative (Sections 32, 33, Annexe 7)

| Menace identifiée | Surface | Mesure obligatoire (implémentée en Phase 3 & vérifiée Annexe 7) |
| :--- | :--- | :--- |
| **Usurpation de compte / brute force** | `/auth/login`, `/auth/recover` | Hachage Argon2id, rate-limit strict (`429`), verrouillage temporaire, tokens JWT courts (15 min) + refresh révocable haché |
| **Escalade de privilèges / IDOR** | Tous endpoints `/api/v1/*` | Vérification RBAC + mandat actif côté serveur sur **chaque** ressource ; UUID non prédictibles ; suite de tests RBAC automatisée |
| **Téléversement malveillant (polyglot / script / DoS)** | `/observations/*/media` | Validation *magic bytes*, limite taille stricte (`2 Mo`), ré-encodage Pillow côté serveur, stockage hors racine web dans bucket privé |
| **Fuite de localisation GPS via photos** | Métadonnées EXIF | Re-encodage serveur garantissant `exif_stripped=TRUE` (test automatisé vérifiant absence totale de tags GPS sur image stockée) |
| **Injection SQL / XSS / CSRF** | API & Frontend | Requêtes paramétrées SQLAlchemy ORM uniquement, validation Pydantic stricte, CSP stricte, échappement React, cookies `HttpOnly/Secure/SameSite` |
| **Fuite de secrets dans Git ou logs** | Code, CI, Logs | Variables d’environnement `.env` ignorées par `.gitignore`, filtre automatique masquant `password`, `token`, `authorization` dans les logs |
| **Dépendances vulnérables** | Python & JS | Versions épinglées (`requirements.lock` / `package-lock.json`) + audit (`pip-audit` / `npm audit`) avant chaque livraison |

---

## 2. Confidentialité & Conformité Tchad — Loi n° 007/PR/2015 / ANSICE (Section 34)

> **Rappel impératif** : cette section prépare le dossier de conformité technique ; elle **ne remplace pas** la revue juridique locale obligatoire avant le lancement du pilote terrain au Tchad.

### 2.1 Registre initial des traitements
| Traitement | Finalité | Données traitées | Base / Consentement | Conservation *(indicative, à valider juriste)* |
| :--- | :--- | :--- | :--- | :--- |
| Gestion des comptes | Authentification & sécurité | Nom/pseudo, téléphone ou email, hash mot de passe, rôle | Exécution du service + CGU | Durée du compte + suppression/anonymisation après fermeture |
| Suivi agricole | Carnet de parcelles, campagnes, événements | Surface, cultures, dates, notes | Exécution du service | Durée du compte ; exportable et supprimable par l’utilisateur |
| Localisation parcelle | Contextualisation météo / zone | Localité ; coordonnées GPS **uniquement si activées** | Consentement explicite séparé (`gps_location`) | Révocable à tout moment (effacement lat/lon immédiat) |
| Observations & Photos | Suivi symptômes & revue agronome | Description, photos nettoyées EXIF | Consentement `photo_storage` (+ `expert_review` si soumise) | Supprimable par l’utilisateur avec purge stockage objet |
| Journaux sécurité & audit | Détection incidents & traçabilité admin | ID acteur, action, horodatage, IP hachée | Obligation sécurité / intérêt légitime | 12 mois glissants (`À CONFIRMER JURISTE`) |

### 2.2 Points à vérifier impérativement avec un juriste au Tchad avant Phase 5
1. Déclaration ou demande d’autorisation préalable auprès de l’**ANSICE** selon la nature exacte des données collectées.
2. Conditions juridiques applicables à un éventuel hébergement serveur hors du territoire tchadien (transfert international de données).
3. Mentions obligatoires exactes des textes d’information et de consentement en français simple (et arabe si ajouté ultérieurement).

---

## 3. Observabilité, Déploiement, Sauvegarde & Reprise (Sections 35, 38, 39)

### 3.1 Observabilité sobre (Section 35)
- **Logs JSON structurés** (`timestamp`, `level`, `request_id`, `route`, `status_code`, `latency_ms`, `module`) — **interdiction absolue** de journaliser mots de passe, jetons JWT, numéros de téléphone bruts ou coordonnées GPS.
- **Métriques suivies** : disponibilité (`/health`), taux d’erreur HTTP `5xx`/`4xx`, latence P95, volume d’opérations `/sync/push` en succès/conflit/échec, espace disque & sauvegardes.

### 3.2 Déploiement & Hébergement (Section 38)
- **Conteneurisation reproductible** : `Docker` + `Docker Compose` sur Ubuntu Linux LTS (conteneurs : `reverse-proxy Caddy/Nginx TLS automatique`, `api FastAPI`, `frontend PWA statique`, `postgres 16`, `minio` en dev ou S3 privé managé en prod).
- **Comparaison hébergement pour pilote** *(tarifs indicatifs à vérifier au moment de l’achat)* :
  - **Option 1 (Minimal / Pilote économique)** : 1 VPS Ubuntu Linux (2 vCPU, 4 Go RAM, 80 Go SSD) chez un hébergeur européen/africain fiable + stockage objet privé S3 séparé pour sauvegardes hors-site. Avantage : coût maîtrisé, contrôle total. Limite : administration Linux/mises à jour sécurité à assurer.
  - **Option 2 (PaaS managé)** : API + PostgreSQL managé + S3 privé (ex. Render/Fly/Scaleway/OVH). Avantage : sauvegardes managées, moins d’ops. Limite : coût qui monte plus vite.
- **Procédure de retour arrière** : images Docker taguées par version SemVer (`v0.1.0`), sauvegarde BDD systématique avant toute migration, script de rollback documenté.

### 3.3 Plan de sauvegarde et reprise (Section 39)
- **RPO cible (perte max acceptable)** : `≤ 24 h` en scénario minimal (sauvegarde quotidienne chiffrée GPG/AES-256 envoyée hors-site sur un stockage distinct).
- **RTO cible (délai de reprise)** : `≤ 4 h` (reconstruction complète d’une instance fraîche à partir de Docker Compose + dump chiffré).
- **Test de restauration obligatoire (avant pilote — Phase 4)** : restauration complète sur une machine vierge et vérification de l’intégrité des comptes, parcelles et photos, consignée dans un journal des tests.

---

## 4. Budget indicatif & Maîtrise financière (Section 43)

> **Avertissement Section 43** : tous les montants ci-dessous sont des **ESTIMATIONS INDICATIVES (`À CONFIRMER` sur devis réels)** destinées à rendre visibles les coûts récurrents et les coûts souvent oubliés. Parité indicative utilisée : `1 EUR ≈ 655,957 FCFA` (taux fixe zone CFA).

| Poste de coût | Scénario 1 : **Minimal (Dev / Pré-pilote)** | Scénario 2 : **Pilote Tchad (30–50 utilisateurs, 6 mois)** | Scénario 3 : **Croissance (500 utilisateurs)** | Nature / Variable |
| :--- | :---: | :---: | :---: | :--- |
| **Serveur / Hébergement API + BDD** | ~10–15 €/mois (~6 500–10 000 FCFA) | ~25–45 €/mois (~16 500–30 000 FCFA) | ~100–200 €/mois | Fixe mensuel (`À CONFIRMER`) |
| **Stockage objet privé + Sauvegardes chiffrées** | ~2–5 €/mois | ~5–15 €/mois | ~25–60 €/mois | Variable selon volume photos |
| **Nom de domaine + TLS (Let’s Encrypt)** | ~15 €/an (~10 000 FCFA/an) | ~15 €/an | ~15 €/an | Fixe annuel |
| **API Météo** | 0 € *(Open-Meteo non-commercial dev uniquement)* | ~30 €/mois si usage commercial *(ou 0 € si projet non-commercial/recherche — `À CONFIRMER`)* | ~30–100 €/mois | Dépend du statut commercial & cache |
| **SMS OTP (si activé)** | 0 € *(mot de passe / email ou vérif agent)* | Variable (`À ÉVITER` en v1 si budget serré ; coût SMS Tchad `À CONFIRMER`) | Variable selon volume | Variable par inscription |
| **Coûts terrain souvent oubliés** *(déplacements, crédit data testeurs, impression guides, honoraires agronome/juriste)* | Ponctuel (entretiens terrain) | **Poste majeur à budgéter sur devis local** (`À CONFIRMER`) | Récurrent (support + revue agronomique) | Humain & opérationnel |

---

## 5. Registre initial des licences & Propriété intellectuelle (Section 54)

Aucun actif tiers n’est intégré sans licence vérifiée compatible avec un usage libre ou commercial ultérieur :

| Composant / Dépendance | Licence | Compatibilité commerciale | Attribution / Obligation |
| :--- | :--- | :--- | :--- |
| Python 3.12 | PSF License | Oui | Mentions standard |
| FastAPI / Pydantic / Uvicorn | MIT | Oui | Notice copyright MIT |
| SQLAlchemy / Alembic | MIT | Oui | Notice copyright MIT |
| PostgreSQL 16 | PostgreSQL License (type BSD/MIT) | Oui | Notice copyright |
| Pillow (nettoyage EXIF & compression) | HPND (permissive) | Oui | Notice copyright |
| React / TypeScript / Vite / Dexie.js | MIT / Apache-2.0 | Oui | Notices copyright |
| Open-Meteo API | CC-BY 4.0 (gratuit non-commercial uniquement) | **Plan payant requis si commercial** | Attribution + licence commerciale si revenu |
| NASA POWER / CHIRPS | Domaine public / CC-BY 4.0 | Oui | Attribution recommandée/obligatoire |
| Icônes UI (ex. Lucide Icons) | ISC / MIT | Oui | Aucune restriction bloquante |
| Polices système (sans chargement externe) | Système OS | Oui | Zéro transfert réseau inutile |

---

## 6. Questions de contrôle (Sections 32–35, 38, 39, 43, 54)
1. **Preuve contexte Tchad** : Prise en compte explicite de la Loi n° 007/PR/2015 et de l’ANSICE, conversion indicative en FCFA, évitement des coûts SMS OTP superflus en v1 et hébergement sobre.
2. **Données/compétences manquantes** : Revue juridique locale (ANSICE + hébergement), devis réels hébergeur/agronome/déplacements terrain.
3. **Cas d’échec & risques** : Non-test des sauvegardes (bloqué par test de restauration obligatoire en Phase 4) ; dépassement de quota média (bloqué par limites taille + rate-limit + monitoring).
4. **Vérification objective** : Exécution complète de la **Checklist sécurité Annexe 7** en Phase 3/4 avant toute exposition à des données réelles.

---

## 7. Contrôle de conformité du fichier (Section 01)
- **Chemin** : `docs/02_architecture/04_securite_conformite_hebergement_et_budget.md`
- **Fonction** : Modèle de menace, plan conformité Tchad (Loi 007/PR/2015), observabilité, déploiement/sauvegardes, budget indicatif 3 scénarios et registre de licences.
- **Dépendances** : `docs/02_architecture/01_architecture_et_flux_donnees.md`, `02_modele_donnees_postgresql.md`, `03_contrat_api_openapi_v1.md`.
- **Commande de vérification** : Contrôle complet des livrables Phase 2 (`ls -la docs/02_architecture/`).

