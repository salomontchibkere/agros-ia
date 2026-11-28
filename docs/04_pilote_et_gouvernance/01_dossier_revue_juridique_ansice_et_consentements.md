# Phase 4.1 — Dossier Confidentialité, Consentements et Conformité (Loi n° 007/PR/2015 — Tchad)

> **Section PDF couverte** : 34 (Confidentialité et conformité)  
> **Avertissement impératif** : Ce document est un **projet technique préparatoire**. Il **ne constitue pas un avis juridique** et doit être relu et validé par un **juriste qualifié au Tchad** (et déclaré/autorisé auprès de l’**ANSICE** selon ses exigences) avant toute collecte de données réelles en pilote.

---

## 1. Politique de confidentialité en français simple (projet pour validation juridique)

### Qui sommes-nous ?
**AGROSMART AI** est une plateforme d’aide au suivi des parcelles agricoles conçue pour le Tchad. *(Nom légal du responsable de traitement, adresse à N’Djamena et contact DPO/référent : `À COMPLÉTER AVANT PILOTE`.)*

### Quelles informations collectons-nous — et pourquoi ?
Nous collectons uniquement le strict minimum nécessaire au fonctionnement du service :
1. **Compte** : votre nom (ou pseudonyme), votre numéro de téléphone ou courriel, votre rôle et votre mot de passe protégé (jamais stocké en clair).
2. **Exploitations, parcelles, campagnes et carnet** : les informations agricoles que vous choisissez d’enregistrer pour suivre vos saisons.
3. **Localisation (strictement facultative)** : vous pouvez utiliser l’application **sans jamais activer le GPS**. Si vous choisissez d’indiquer un point approximatif ou GPS, un consentement séparé est demandé et peut être retiré à tout moment.
4. **Photos d’observations (strictement facultatives)** : si vous acceptez d’ajouter une photo, nous retirons automatiquement les informations cachées de localisation (métadonnées EXIF GPS) et la photo est stockée dans un espace privé.
5. **Partage avec un agent, un agronome ou une coopérative** : **désactivé par défaut**. Aucun tiers ne voit vos parcelles tant que vous ne donnez pas votre accord explicite, et vous pouvez retirer cet accord immédiatement.

### Ce que nous ne faisons JAMAIS
- Nous ne vendons **jamais** vos données personnelles, vos parcelles ni vos photos.
- Nous ne publions **jamais** la localisation de votre exploitation sur une carte publique.
- Nous n’utilisons **jamais** vos photos pour entraîner une intelligence artificielle sans un consentement spécifique, libre et séparé.

### Vos droits (Loi n° 007/PR/2015 du 10 février 2015 — Tchad)
Vous disposez des droits d’**information**, d’**accès**, de **rectification**, d’**opposition** et d’**effacement** de vos données, ainsi que du droit d’exporter votre carnet de parcelle (CSV) et de fermer votre compte depuis l’écran *Profil & Confidentialité*.

---

## 2. Textes exacts des 5 consentements granulaires (implémentés dans `SCR-02` & `SCR-10`)

| Type (`consent_type`) | Caractère | Libellé affiché à l’utilisateur | Effet d’un refus ou d’une révocation |
| :--- | :---: | :--- | :--- |
| `terms_privacy` | Obligatoire | *J’ai lu et j’accepte les conditions d’utilisation et la politique de confidentialité résumée.* | Compte non créé / fermeture du compte |
| `photo_storage` | Optionnel *(décoché)* | *J’autorise l’enregistrement privé de mes photos d’observations (sans métadonnées GPS).* | Carnet et constats texte restent 100 % utilisables sans photo |
| `gps_location` | Optionnel *(décoché)* | *J’autorise l’enregistrement facultatif de la position de ma parcelle.* | Parcelles 100 % utilisables sans GPS |
| `expert_review` | Optionnel *(décoché)* | *J’autorise un agronome identifié à consulter uniquement les observations que je lui soumets.* | Observations gardées strictement privées |
| `coop_sharing` | Optionnel *(décoché)* | *J’autorise la coopérative choisie à voir les informations que je sélectionne (révocable immédiatement).* | Révocation immédiate de l’accès coopérative et des mandats agents liés |

---

## 3. Questionnaire de validation à soumettre au juriste tchadien (ANSICE)
1. Quelles formalités exactes (déclaration normale vs autorisation préalable) s’appliquent auprès de l’**ANSICE** pour un pilote de 30 à 50 participants agricoles au Tchad ?
2. Si le serveur applicatif ou la sauvegarde chiffrée est hébergé hors du Tchad (ex. Europe), quelles clauses ou autorisations de transfert transfrontalier sont exigées par la Loi n° 007/PR/2015 ?
3. Quelles durées maximales de conservation recommandez-vous pour : (a) les comptes inactifs, (b) les photos supprimées dans les sauvegardes, (c) les journaux techniques d’audit (`audit_logs`) ?
4. Quel libellé exact recommandez-vous pour le recueil de consentement oral/assisté lorsqu’un agent de terrain saisit pour un producteur peu alphabétisé ?

---

## 4. Contrôle de conformité du fichier (Section 01)
- **Chemin** : `docs/04_pilote_et_gouvernance/01_dossier_revue_juridique_ansice_et_consentements.md`
- **Fonction** : Dossier de préparation à la revue juridique Loi n° 007/PR/2015 / ANSICE et textes de consentements.
- **Dépendances** : `docs/02_architecture/04_securite_conformite_hebergement_et_budget.md`, `backend/app/routers/auth.py`.
- **Commande de vérification** : Relecture par un juriste local qualifié au Tchad avant lancement pilote.

