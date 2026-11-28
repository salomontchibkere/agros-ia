# Phase 4.4 — Cadre Conditionnel Phase 6 (IA Prudente & Annexe 3) et Extension Cameroun / CEMAC

> **Sections PDF couvertes** : 15 (Diagnostic visuel assisté), 16 (Sécurité & abstention), 17 (Jeux de données & annotation), 18 (Entraînement & évaluation), 51 (Extension Cameroun), 52 (Extension autres pays CEMAC), 53 (Éthique IA), **Annexe 3 (Modèle de fiche de modèle IA)**  
> **Statut** : Cadre de gouvernance prêt — **Aucun modèle IA n’est entraîné ni activé en MVP v1 (`AI_PREANALYSIS_ENABLED=false`)**.

---

## 1. Conditions bloquantes avant d’activer une pré-analyse visuelle IA (Phase 6)

Conformément aux sections 15–18 et 53, l’adaptateur `DisabledPreAnalysisAdapter` ([ai_port.py](../../backend/app/services/ai_port.py)) **ne peut être remplacé** par un modèle réel qu’après validation de **toutes** les conditions suivantes :

1. **Jeu de données local tchadien licite et tracé (Section 17)** :
   - Images collectées sur le terrain au Tchad (appareils réels, lumière naturelle, arrière-plans réels) avec **consentement spécifique distinct** pour l’usage recherche/IA.
   - Registre de provenance, dates, cultures, zones et droits vérifiés ; aucune image récupérée sans licence vérifiée.
2. **Protocole d’annotation par agronomes compétents** :
   - Taxonomie explicite séparant *maladie*, *ravageur*, *carence*, *stress hydrique*, *chaleur*, *dommage mécanique*, *sain*, et classe obligatoire *hors domaine / inexploitable*.
   - Double annotation sur un sous-ensemble, conservation des désaccords et procédure d’arbitrage documentée.
3. **Séparation anti-fuite stricte (Section 17 & 18)** :
   - Séparation `train / validation / test` par **producteur, parcelle et période** (jamais d’images de la même parcelle dans train et test).
   - Comparaison obligatoire : baseline simple vs transfert d’apprentissage léger (ex. MobileNet/EfficientNet-Lite) évalué par culture, classe, région, saison et qualité photo.
4. **Calibration, Abstention et Sécurité agronomique (Sections 15, 16, 18)** :
   - Contrôle automatique préalable de qualité image (netteté, exposition, cadrage, présence plante) avant inférence.
   - Calibration des scores (ex. *temperature scaling*, mesure ECE) et explication utilisateur que le score n’est pas une certitude.
   - **Politique d’abstention active** : en dessous du seuil validé, ou si la culture n’est pas couverte, ou si plusieurs causes ont des scores proches → **abstention explicite + orientation vers un agronome**.
   - **Zéro prescription automatique** de pesticide, dose, mélange ou délai avant récolte.

---

## 2. Modèle opérationnel de Fiche de Modèle IA — Annexe 3 *(à remplir avant toute mise en ligne Phase 6)*

| Champ obligatoire (Annexe 3) | État MVP v1 | Exigence avant passage en production Phase 6 |
| :--- | :--- | :--- |
| **Nom et version du modèle** | `AUCUN (DisabledPreAnalysisAdapter v1)` | Identifiant SemVer + hash des poids + commit code |
| **Tâche et classes couvertes** | Aucune classe active | Liste fermée culture × symptôme/cause + classe `hors_domaine` |
| **Jeux de données, provenance et licences** | Non applicable en v1 | Catalogue complet (part locale Tchad vs pré-entraînement public, licences vérifiées) |
| **Protocole de séparation & tailles** | Non applicable en v1 | Split par producteur/parcelle/période ; effectifs exacts par classe |
| **Métriques globales et par classe** | Non mesurées (pas de modèle) | Précision, rappel, F1, matrice de confusion, erreurs à fort impact |
| **Calibration, seuils et abstention** | Abstention 100 % | Courbe de calibration, seuil d’abstention et taux d’abstention mesuré |
| **Limites, risques, date & validateur** | IA désactivée en v1 | Nom du validateur agronomique, date, zones valides et procédure de désactivation rapide |

---

## 3. Cadre d’extension indépendante : Cameroun puis autres pays CEMAC (Sections 04, 51, 52)

> **Règle non négociable** : L’architecture utilise `country_config` (`TD` actif par défaut), mais **aucun autre pays ne peut être activé (`is_active=TRUE`) sans un dossier pays autonome et un pilote local indépendant**.

### Grille pays à compléter avant toute entrée sur un marché CEMAC

| Pays cible | Statut actuel | Étude cultures & calendriers locaux | Cadre juridique données personnelles | Sources météo & licences | Langues & traductions relues | Pilote local & évaluation IA séparée |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Tchad (`TD`)** | `PRIORITAIRE (MVP v1)` | En cours (à valider terrain/agronome) | Loi n° 007/PR/2015 / ANSICE *(revue requise)* | Open-Meteo / ANAM *(à confirmer)* | Français simple *(arabe/locales à étudier)* | Phase 5 planifiée |
| **Cameroun (`CM`)** | `NON ACTIVÉ (FUTUR)` | `À ÉTUDIER INDÉPENDAMMENT` | `À VÉRIFIER PAR JURISTE LOCAL` | `À ÉTUDIER` | Français + Anglais *(+ langues locales à étudier)* | Requis indépendamment avant lancement |
| **RCA (`CF`), Congo (`CG`), Gabon (`GA`), Guinée Éq. (`GQ`)** | `NON ACTIVÉ (FUTUR)` | `À ÉTUDIER PAR PAYS` | `À VÉRIFIER PAR PAYS` | `À ÉTUDIER` | Selon pays (FR / ES / locales relues) | Requis par pays |

---

## 4. Contrôle de conformité du fichier (Section 01)
- **Chemin** : `docs/04_pilote_et_gouvernance/04_cadre_phase6_ia_et_extension_cemac.md`
- **Fonction** : Protocole de gouvernance IA Phase 6, modèle Annexe 3 et matrice autonome d’extension Cameroun / CEMAC.
- **Dépendances** : `backend/app/services/ai_port.py`, `backend/app/routers/system.py`.
- **Commande de vérification** : Vérifier que `AI_PREANALYSIS_ENABLED=false` et que seul `TD` est actif dans `country_config` (couvert par `test_auth_and_consents.py` et `test_observations_media_reviews.py`).

