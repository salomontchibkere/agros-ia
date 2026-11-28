# 01 — Protocole de collaboration, Plan de progression et Registre projet

> **Référence maître** : [AGROSMART_AI_PROMPT_70_PAGES_MINIMUM_VERSION_INTEGRALE.pdf](../../AGROSMART_AI_PROMPT_70_PAGES_MINIMUM_VERSION_INTEGRALE.pdf) (Sections 01, 47, 56, 58, 72)  
> **Date de création** : 2026-11-26  
> **Dernière mise à jour** : 2026-11-26  
> **Statut** : **Phases 0, 1, 2, 3 et préparation Phase 4 livrées et vérifiées** (`Pytest 8/8`, `84 %` couverture, Alembic OK, build PWA `84,34 Ko` gzippé, sauvegarde chiffrée/restauration testée) — **Prochaine étape : validations humaines locales au Tchad (juriste Loi 007/PR/2015, agronome, test Android modeste, déploiement HTTPS)**

---

## 1. Mandat et limites de l’IA

L’IA agit comme une équipe pluridisciplinaire d’appui (produit, UX, architecture, backend, frontend, mobile/PWA, données, IA, sécurité, qualité).  
**Limite impérative** : cette simulation de rôle **ne remplace jamais** la validation réelle par :
- un **agronome qualifié** connaissant la zone tchadienne ciblée (pour fiches culturales, taxonomie de symptômes, protocoles de sécurité et revue d’observations) ;
- un **juriste local** (pour la conformité à la Loi n° 007/PR/2015 et les démarches auprès de l’ANSICE) ;
- des **utilisateurs réels sur le terrain** (producteurs, maraîchers, agents, coopératives) pour valider l’utilisabilité, la langue et la pertinence.

## 2. Règles impératives de travail (« zéro erreur, zéro invention »)

1. **Distinction stricte des statuts d’information** : chaque affirmation est étiquetée `FAIT VÉRIFIÉ`, `HYPOTHÈSE`, `À CONFIRMER (TERRAIN/EXPERT)` ou `RECOMMANDATION`.
2. **Zéro invention** : aucune statistique agricole, aucun chiffre de rendement, aucune licence, aucun partenaire, aucune étude scientifique ni aucun résultat de test n’est inventé.
3. **Progression par portes de validation (Go / No-Go)** : aucun code applicatif n’est écrit avant validation écrite du cadrage (Phase 0), du périmètre MVP et de l’architecture (Phase 2).
4. **Preuve avant déclaration « terminé »** : une exigence n’est déclarée terminée qu’après implémentation, test exécuté et preuve consignée dans la matrice de traçabilité.
5. **Traçabilité des fichiers** : chaque fichier créé indique son chemin, sa fonction, ses dépendances et sa commande de vérification/test.
6. **Sécurité agronomique absolue** : aucune prédiction IA incertaine n’est présentée comme un diagnostic ; aucune prescription automatique de pesticides, doses, mélanges ou délais avant récolte.

---

## 3. Plan de progression complet (du début jusqu’à la fin)

| Phase | Intitulé | Sections PDF couvertes | Livrables principaux | Porte de validation (Go/No-Go) |
| :--- | :--- | :--- | :--- | :--- |
| **Phase 0** | **Cadrage initial & Gouvernance** *(en cours)* | 01, 02, 03, 04, 07, 72, Annexes 1 & 2 | Protocole, registre, rapport de cadrage, matrice MVP, fiches sources | Validation humaine des décisions D-01 à D-08 |
| **Phase 1** | **Recherche terrain, Personas & Spécification produit** | 02, 03, 05, 06, 08, 09, 10, 11–14, 19–21, 24–26, 57, 58, 63–68 | Personas terrain, parcours, backlog User Stories, catalogue d’exigences, maquettes d’écrans, modèles de fiches, matrice de traçabilité | Validation des parcours, du périmètre exact MVP et des règles métier |
| **Phase 2** | **Architecture technique, Données, Sécurité & Prototype PWA/Mobile** | 27–35, 38–41, 54, Annexe 5 | Dossier d’architecture (monolithe modulaire), schéma BDD & migrations, contrat OpenAPI, modèle de menace, décision PWA vs Mobile sur prototype | Validation coût, sécurité, choix technique et stack avant développement |
| **Phase 3** | **Développement incrémental du MVP & Tests automatisés** | 09–14, 19, 24, 28–33, 35, 36, 48, 56, 59, Annexes 6 & 7 | Code backend/frontend/offline, tests unitaires/API/RBAC/hors ligne, documentation Ubuntu/Linux, CI | 100 % des tests critiques passés (RBAC, hors ligne, sécurité) |
| **Phase 4** | **Validation agronomique, Conformité & Audit Pré-pilote** | 16, 21, 34, 37, 39, 44, 49, 50, 69–71, Annexes 4 & 7 | Revue juridique (Loi 007/PR/2015), revue agronomique, sauvegardes testées, protocole pilote, audit Go/No-Go | Checklist sécurité & audit Go/No-Go signés sans risque critique ouvert |
| **Phase 5** | **Pilote contrôlé au Tchad & Évaluation** | 37, 42, 43, 45, 46, 50, 60 | Déploiement pilote limité, collecte de retours anonymisés, rapport d’usage et corrections | Décision documentée : corriger, étendre au Tchad ou arrêter |
| **Phase 6** | **Module IA prudente (conditionnel)** | 15–18, 53, Annexe 3 | Jeu de données local tracé & annoté, baseline, évaluation indépendante, politique d’abstention, Fiche Modèle IA | Seuils de performance & calibration validés par agronomes sur données Tchad |
| **Phase 7** | **Consolidation, Financement & Extension CEMAC (conditionnel)** | 04, 42, 43, 51, 52, 55, 61, 62 | Dossier financement, plan maintenance, puis étude indépendante Cameroun / autres pays CEMAC | Nouvelle validation locale complète par pays cible |

---

## 4. Registre vivant des décisions (ADR / Produit)

| ID | Décision à prendre | Statut | Options identifiées / Base retenue | Propriétaire | Impact |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **D-01** | Zone(s) pilote(s) prioritaire(s) au Tchad | `PROVISOIRE (TERRAIN REQUIS)` | Base de travail Phase 1 : Tchad multi-zones configurable (`country_code=TD`), exemples de conception orientés maraîchage périurbain & cultures vivrières ; zone pilote exacte à confirmer par enquête terrain | Porteur de projet | Périmètre culturel, météo, logistique |
| **D-02** | Périmètre exact du MVP v1 | `ADOPTÉ (BASE PHASE 1)` | Socle Carnet de parcelle hors ligne + Observations/Photos (constat ≠ diagnostic) + Escalade agent/agronome + Météo sourcée ; IA visuelle reportée en Phase 6 | Porteur de projet | Délai, budget, risque agronomique |
| **D-03** | Public utilisateur prioritaire du MVP | `ADOPTÉ (BASE PHASE 1)` | Binôme Producteur + Agent de terrain (+ Agronome pour revue), avec cumul de rôles explicite | Porteur de projet | UX, alphabétisation, formation |
| **D-04** | Identifiant de connexion initial | `À TRANCHER PHASE 2` | Téléphone ou email + mot de passe haché (vérification non bloquante pour tests hors ligne ; SMS OTP optionnel selon budget) | Porteur de projet | Coût récurrent (SMS), sécurité, adoption |
| **D-05** | Canal client initial (PWA vs App native/hybride) | `À TRANCHER PHASE 2` | PWA offline-first vs Application Android dédiée (comparaison sur prototype réel en Phase 2, section 31) | Porteur + Tech | Hors ligne, caméra, stockage local, coût |
| **D-06** | Stack technique backend / BDD / frontend | `PROVISOIRE (BASE PHASE 2)` | Monolithe modulaire Python/FastAPI + PostgreSQL + Frontend TypeScript léger | Porteur + Tech | Maintenabilité, hébergement, compétences |
| **D-07** | Budget cible & contraintes d’équipe | `OUVERTE (BLOQUANT PHASE 4)` | Scénario minimal (autofinancé) vs Scénario pilote accompagné — à chiffrer avant hébergement/pilote | Porteur de projet | Choix hébergement, API commerciales, terrain |
| **D-08** | Expertise agronomique & juridique mobilisable | `OUVERTE (BLOQUANT PHASE 4)` | Agronome local + juriste local (Loi 007/PR/2015 / ANSICE) — obligatoires avant pilote terrain | Porteur de projet | Condition bloquante avant pilote (Phases 4 & 6) |

---

## 5. Registre initial des hypothèses et éléments non vérifiés

| ID | Élément | Nature | Pourquoi c’est critique | Comment vérifier |
| :--- | :--- | :--- | :--- | :--- |
| **H-01** | Taux d’équipement en smartphones Android modestes et qualité réelle du réseau dans la zone pilote | `À CONFIRMER (TERRAIN)` | Conditionne le choix PWA/Android, le budget de poids et l’ergonomie | Enquête terrain auprès de 10 à 20 utilisateurs cibles (Phase 1) |
| **H-02** | Niveau d’aisance en lecture du français simple vs besoin immédiat d’arabe tchadien ou langues locales | `À CONFIRMER (TERRAIN)` | Conditionne l’accessibilité (section 41) et la compréhension des limites | Entretiens terrain + tests de maquettes papier/cliquables |
| **H-03** | Cultures exactes, variétés locales et calendriers par zone pilote choisie | `À CONFIRMER (EXPERT)` | Interdiction d’utiliser un calendrier générique non validé (section 12) | Validation par un agronome local / services techniques |
| **H-04** | Disponibilité et conditions d’accès technique/juridique aux bulletins ou API de l’ANAM (Météo Tchad) | `À CONFIRMER` | Détermine si ANAM peut être source directe ou référence complémentaire | Contact direct ANAM / consultation des conditions officielles |
| **H-05** | Formalités exactes de déclaration/autorisation auprès de l’ANSICE (Loi n° 007/PR/2015) pour l’hébergement hors Tchad ou au Tchad | `À CONFIRMER (JURISTE)` | Conditionne le choix d’hébergement et la conformité avant pilote (section 34) | Revue juridique locale avant collecte de données réelles |
| **H-06** | Disponibilité d’images terrain représentatives du Tchad pour entraîner/évaluer une IA visuelle | `À CONFIRMER` | Sans jeu local annoté, aucun modèle IA fiable ne peut être mis en production | Collecte progressive via le carnet d’observations (avec consentement) |

---

## 6. Registre initial des risques majeurs

| ID | Risque | Probabilité | Impact | Mesure de réduction dès le cadrage |
| :--- | :--- | :--- | :--- | :--- |
| **R-01** | **Sur-périmètre / effet tunnel** : vouloir coder les 72 sections d’un coup | Élevée | Critique | Découpage strict en 7 phases ; MVP resserré (Annexe 1) |
| **R-02** | **Erreur agronomique / prédiction IA trompeuse** entraînant perte de récolte ou mauvais traitement | Moyenne | Critique | Exclusion de l’IA visuelle du MVP v1 ; séparation constat vs diagnostic ; aucune prescription automatique |
| **R-03** | **Perte de données en zone sans réseau** (synchronisation défaillante) | Élevée | Élevé | Architecture offline-first testée selon l’Annexe 6 ; journal d’opérations avec identifiant unique |
| **R-04** | **Exposition de données sensibles** (GPS des parcelles, photos, identité) | Moyenne | Élevé | GPS facultatif, stockage privé signé, RBAC strict côté serveur, suppression métadonnées EXIF |
| **R-05** | **Coûts récurrents non maîtrisés** (API météo payantes, SMS OTP, stockage médias) | Moyenne | Élevé | Cache météo serveur, compression images, validation budgétaire avant engagement de services payants |
| **R-06** | **Faible adoption terrain** (interface trop complexe, langue inadaptée) | Élevée | Élevé | Tests utilisateurs précoces sur maquettes, rôle facilitateur des agents de terrain |

---

## 7. Questions ouvertes bloquantes pour passer en Phase 1

Voir la section finale du [Rapport de cadrage (Section 72)](./02_rapport_de_cadrage_section_72.md) qui synthétise les 8 décisions courtes à confirmer par le porteur de projet.

---

## 8. Contrôle de conformité du fichier (Section 01)
- **Chemin** : `docs/00_cadrage/01_protocole_et_registre.md`
- **Fonction** : Protocole de collaboration, plan directeur en 7 phases, registre initial des décisions, hypothèses et risques (livrable Section 01).
- **Dépendances** : `AGROSMART_AI_PROMPT_70_PAGES_MINIMUM_VERSION_INTEGRALE.pdf`.
- **Commande de vérification** : Relecture humaine par le porteur de projet + vérification de présence/liens (`ls -la docs/00_cadrage/`).

