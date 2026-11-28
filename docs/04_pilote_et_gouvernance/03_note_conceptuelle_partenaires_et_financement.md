# Phase 4.3 — Note conceptuelle, Cartographie Partenaires, Modèle économique et Dossier de financement

> **Sections PDF couvertes** : 42 (Modèle économique), 44 (Partenariats et gouvernance scientifique), 61 (Feuille de route 12 mois), 62 (Dossier de financement)  
> **Règle impérative de sincérité** : Aucune statistique agricole inventée, aucune promesse de rendement non prouvée, aucun partenaire présenté comme acquis sans convention signée.

---

## 1. Note conceptuelle synthétique (Section 62)

- **Problème ciblé (à documenter par enquête terrain dans la zone pilote)** : les exploitations familiales, maraîchers et agents de terrain disposent rarement d’un outil numérique sobre, utilisable hors ligne et respectueux de la confidentialité pour conserver l’historique de leurs parcelles, transmettre des observations structurées aux agronomes et consulter une météo transparente.
- **Solution livrée en MVP v1 (maturité réelle actuelle)** : un **prototype logiciel fonctionnel et testé en laboratoire** (backend monolithe modulaire FastAPI + PostgreSQL 21 tables + PWA offline-first `84,34 Ko` gzippé + suite de tests automatisés Auth/RBAC/EXIF/Synchronisation Annexe 6 passée à 100 %). Le produit **n’est pas encore validé sur le terrain** : la prochaine étape financée est le **pilote contrôlé au Tchad**.
- **Différenciation honnête** :
  1. **Conçu pour les conditions réelles** : fonctionne hors ligne, sans GPS obligatoire, sur smartphone Android modeste (`84 Ko` gzippé).
  2. **Sécurité agronomique d’abord** : séparation stricte entre *constat*, *note agent* et *revue agronome signée* ; aucune prescription automatique de pesticide ; module IA volontairement désactivé jusqu’à validation locale.
  3. **Souveraineté des données** : aligné sur les principes de la Loi n° 007/PR/2015 (consentements granulaires, révocation immédiate, photos sans EXIF GPS).

---

## 2. Cartographie des catégories de partenaires à contacter au Tchad (Section 44)

> **Statut de toutes les pistes ci-dessous** : **`NON CONTACTÉ / PISTE UNIQUEMENT`** — aucun logo ni nom d’institution ne peut être utilisé publiquement sans accord écrit.

| Catégorie | Exemples d’acteurs existants au Tchad *(pistes)* | Apport attendu | Intérêt pour le partenaire |
| :--- | :--- | :--- | :--- |
| **Recherche agronomique** | ITRAD, facultés d’agronomie / universités locales | Relecture scientifique du glossaire, des fiches culturales et (Phase 6) protocole d’annotation | Valorisation de la recherche sur le terrain, données structurées consenties |
| **Vulgarisation & encadrement** | ANADER, ONG agricoles locales et internationales | Accès aux agents de terrain, tests utilisateurs, déploiement pilote | Outil hors ligne structurant les visites et réduisant la perte de notes papier |
| **Météorologie nationale** | ANAM / Météo Tchad | Accès officiel aux bulletins agro-météorologiques locaux ou convention de diffusion | Diffusion élargie de bulletins sourcés auprès des acteurs ruraux |
| **Organisations paysannes** | Coopératives maraîchères et vivrières locales | Co-conception terrain, identification des problèmes prioritaires, pilote | Suivi collectif respectueux de la vie privée des membres |
| **Cadre juridique & numérique** | Cabinet juridique local, démarches ANSICE | Conformité Loi n° 007/PR/2015 avant lancement pilote | Projet exemplaire en protection des données |

### Clauses minimales d’une future convention de collaboration (modèle)
1. **Objet & périmètre** : zone pilote précise, durée limitée (ex. 6 mois), objectifs mesurables.
2. **Gouvernance des données** : les producteurs restent propriétaires de leurs données ; aucun partage sans consentement tracé ; agrégats anonymisés pour la recherche.
3. **Responsabilité scientifique** : tout avis agronomique ou fiche validée identifie l’expert, son organisme, la date et ses limites.
4. **Indépendance & conflits d’intérêts** : déclaration obligatoire de tout lien commercial (fournisseur d’intrants) susceptible d’influencer un conseil.
5. **Propriété intellectuelle & communication** : interdiction d’utiliser le nom/logo d’une partie sans accord écrit préalable.

---

## 3. Hypothèses de modèle économique à tester pendant le pilote (Section 42)

> **Règle Section 42** : aucun prix n’est présenté comme déjà validé ; la disposition à payer sera mesurée uniquement auprès de payeurs réels en Phase 5.

| Modèle comparé | Qui paie ? | Avantages | Risques / Limites | Statut |
| :--- | :--- | :--- | :--- | :--- |
| **A. Gratuit producteurs + Licence Coopérative / ONG** *(piste prioritaire)* | Coopératives, ONG, projets de développement | Zéro barrière financière pour les exploitations familiales ; finance l’hébergement et le support | Dépendance aux cycles de financement des projets/ONG | `HYPOTHÈSE À TESTER` |
| **B. Contrat institutionnel + Formation / Déploiement** | Institutions publiques, programmes ruraux | Revenus structurés couvrant formation, support et hébergement | Cycles de décision longs | `HYPOTHÈSE À TESTER` |
| **C. Freemium individuel** | Producteurs commerciaux / maraîchers avancés | Indépendance vis-à-vis des subventions | Capacité/disposition à payer incertaine ; coûts de paiement mobile/support | `HYPOTHÈSE À TESTER` |
| **❌ Exclu par principe** | Vente de données personnelles / parcelles ou publicité d’intrants déguisée | — | Contraire à l’éthique, à la confiance et à la confidentialité | `REJETÉ` |

---

## 4. Besoins de financement transparents pour le Pilote Tchad (6 mois — Section 43 & 62)

- **Financements obtenus à ce jour** : `0` (`À ACTUALISER PAR LE PORTEUR`).
- **Postes à budgéter sur devis réels** *(estimations techniques indicatives reprises de `docs/02_architecture/04_securite_conformite_hebergement_et_budget.md`)* :
  1. **Infrastructure & Exploitation (6 mois)** : hébergement serveur + PostgreSQL + stockage privé + sauvegardes hors-site + domaine TLS (+ éventuelle licence météo commerciale si usage commercial) — estimation indicative ~`200–450 €` (`~130 000–295 000 FCFA`) sur 6 mois (`À CONFIRMER SUR DEVIS`).
  2. **Validation juridique (Loi 007/PR/2015 & ANSICE)** : consultation juriste local (`À CHIFFRER SUR DEVIS LOCAL`).
  3. **Validation agronomique & comité de revue** : indemnisation/prestation d’1 à 2 agronomes locaux (`À CHIFFRER SUR DEVIS LOCAL`).
  4. **Logistique pilote terrain (30–50 participants)** : déplacements, impression fiches de formation, crédit data testeurs, 2 smartphones Android d’entrée de gamme de test (`À CHIFFRER SUR DEVIS LOCAL`).

---

## 5. Contrôle de conformité du fichier (Section 01)
- **Chemin** : `docs/04_pilote_et_gouvernance/03_note_conceptuelle_partenaires_et_financement.md`
- **Fonction** : Note conceptuelle honnête, cartographie des pistes partenaires Tchad, modèle de clauses de convention, comparaison modèle économique et structure budgétaire pilote.
- **Dépendances** : `docs/02_architecture/04_securite_conformite_hebergement_et_budget.md`, `docs/04_pilote_et_gouvernance/PLAN_PILOTE_TCHAD_ET_AUDIT_GONOGO.md`.
- **Commande de vérification** : Relecture par le porteur de projet pour compléter les montants réels obtenus/recherchés sur devis locaux.

