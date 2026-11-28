# Dossier Pré-Pilote Tchad, Tests Utilisateurs, Protocole d’Incident et Audit Go/No-Go

> **Sections PDF couvertes** : 37 (Tests utilisateurs), 42 (Modèle économique), 44 (Partenariats), 49 (Formation & support), 50 (Plan pilote Tchad), 51–52 (Cadre expansion CEMAC), 53 (Éthique IA), 60 (Lancement), 61 (Feuille de route 12 mois), 62 (Dossier financement), 70 (Protocole d’incident), 71 (Audit Go/No-Go) ; **Annexes 3, 4 et 7**.  
> **Statut** : Kit opérationnel Phase 4/5 prêt à être complété avec les validations humaines locales (agronome, juriste, pilote terrain).

---

## 1. Protocole de tests utilisateurs terrain — Annexe 4 (Section 37)
- **Échantillon pilote initial** : 10 à 20 personnes réelles (producteurs/maraîchers, agents de terrain, 1 à 2 agronomes) — *sans gonfler artificiellement l’échantillon*.
- **Règle d’observation** : ne pas souffler la solution ; noter hésitations, temps, incompréhensions et abandons.
- **Consentement écrit/oral consigné** avant toute collecte ; synthèse strictement anonymisée.
- **5 tâches chronométrées obligatoires** :
  1. Créer une parcelle sans GPS (`SCN-01`).
  2. Ouvrir une campagne avec date approximative (`SCN-02`).
  3. Enregistrer 2 événements + 1 observation en **mode avion** (`SCN-03`).
  4. Fermer l’application, redémarrer le téléphone, réactiver le réseau et synchroniser (`Annexe 6`).
  5. Expliquer avec ses propres mots la différence entre *constat*, *météo* et *avis d’agronome*.

## 2. Protocole d’incident (Section 70)
| Gravité | Exemples | Délai prise en charge | Action immédiate |
| :--- | :--- | :---: | :--- |
| **Critique (P0)** | Conseil agronomique dangereux publié, fuite de données GPS/photos, faille RBAC | < 2 h | Désactivation immédiate de la fonction/fiche concernée + préservation logs + notification personnes concernées (Loi 007/PR/2015) |
| **Élevée (P1)** | Échec synchronisation / blocage connexion | < 24 h | Correctif + vérification zéro perte locale |
| **Modérée (P2)** | Erreur météo cache / bug affichage | < 72 h | Correctif planifié + note de version |

## 3. Checklist Sécurité & Audit Go/No-Go avant Pilote Tchad (Section 71 & Annexe 7)

> **Règle bloquante** : tout point marqué `BLOQUANT` non validé entraîne automatiquement une décision **NO-GO (report du pilote)**.

| # | Contrôle requis | Statut actuel | Preuve attendue |
| :---: | :--- | :---: | :--- |
| 1 | Tests automatisés Backend (Auth, RBAC, EXIF, Sync Annexe 6, Météo) | `PASSÉ (2026-11-26)` | Pytest `8/8` passés (`84 %` couverture), Alembic `upgrade/downgrade` OK, garde-fou seed prod OK |
| 2 | Build Frontend PWA léger (< 350 Ko gzip) & vérification hors ligne | `PASSÉ (BUILD — TEST ANDROID REQUIS)` | `tsc --noEmit` + `vite build` OK : **`84,34 Ko` gzippé** (`≤ 350 Ko`) |
| 3 | HTTPS/TLS activé en production + secrets absents du dépôt Git | `À VÉRIFIER AU DÉPLOIEMENT` | Certificat TLS + scan dépôt |
| 4 | Sauvegarde chiffrée testée par restauration réelle sur base vierge | `PASSÉ EN LOCAL (À REFAIRE SUR PROD POSTGRES)` | Script `scripts/backup_and_restore.sh` exécuté le 2026-11-26 (`AES-256-CBC`, `SHA-256`, `integrity=ok, tables=22, users=4`) |
| 5 | Revue juridique locale (Loi n° 007/PR/2015 & ANSICE) | `DOSSIER PRÊT — VISA JURISTE REQUIS` | Dossier préparé : `01_dossier_revue_juridique_ansice_et_consentements.md` |
| 6 | Validation agronomique du glossaire symptômes & limites affichées | `DOSSIER PRÊT — VISA AGRONOME REQUIS` | Glossaire + modèles de fiches prêts pour revue par un agronome tchadien |
| 7 | IA visuelle désactivée en MVP v1 (`AI_PREANALYSIS_ENABLED=false`) | `VÉRIFIÉ DANS LE CODE & TESTS` | Test automatisé `test_observations_media_reviews.py` + `/api/v1/health` |
| 8 | Formation courte (fiche « Ce que l’app fait / ne fait pas ») + canal support | `SUPPORTS PRÊTS (CONTACTEUR SUPPORT À RENSEIGNER)` | Guide complet : `02_supports_formation_et_guide_utilisateur.md` |

## 4. Feuille de route indicative 12 mois & Cadre Phase 6 / CEMAC (Sections 51, 52, 53, 61, 62)
- **Mois 1–2** : Enquête terrain Tchad, validation juridique (ANSICE) et agronomique, mise en ligne staging, test restauration sauvegardes.
- **Mois 3–5** : Pilote contrôlé au Tchad (1 zone prioritaire, 1 cycle cultural court), mesures d’usage & compréhension, corrections UX/sync.
- **Mois 6–7** : Bilan pilote (Go/No-Go extension Tchad), validation hypothèses économiques (freemium vs licences coopératives/institutionnelles — Section 42), montage dossier financement transparent (Section 62).
- **Mois 8–10 (Conditionnel — Phase 6 IA)** : Si et seulement si un corpus local tchadien consenti et annoté par des agronomes est constitué, entraînement d’une baseline + évaluation indépendante sans fuite (séparation par producteur/parcelle/période) + publication obligatoire de la **Fiche de Modèle IA (Annexe 3)** avec politique d’abstention.
- **Mois 11–12 (Conditionnel — Extension Cameroun / CEMAC)** : Dossier pays autonome pour le Cameroun (nouvelle étude cultures, langues, météo, juridique et pilote local indépendant ; jamais de copier-coller automatique depuis le Tchad).

