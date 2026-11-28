# Phase 1.3 — User Stories, Spécification des écrans et Scénarios métier

> **Sections PDF couvertes** : 57 (User stories et critères d’acceptation), 63 (Spécification des écrans), 65 (Exemples de scénarios métier)  
> **Statut** : Spécification Phase 1 — **Aucun code généré à ce stade**. Les scénarios de la section 3 sont explicitement marqués **EXEMPLES FICTIFS**.

---

## 1. Backlog de User Stories et critères d’acceptation (Section 57)

Format normalisé : *En tant que…, je veux…, afin de…* avec critères observables **Given / When / Then** couvrant les cas **nominal**, **erreur**, **hors ligne** et **permission refusée**.

### US-01 — Inscription minimale et consentement granulaire (`EXG-AUTH-01`, `EXG-AUTH-02`) — `P0`
- *En tant que* producteur, *je veux* créer un compte simple et choisir précisément mes consentements, *afin d’*utiliser l’application tout en gardant le contrôle de mes données.
- **Nominal** : *Given* un visiteur sur `SCR-02`, *When* il renseigne nom, téléphone/email, mot de passe (≥ 8 car.) et coche uniquement les CGU/confidentialité, *Then* le compte est créé avec le rôle `producteur`, le mot de passe est haché côté serveur, et les options photos/GPS/partage restent désactivées.
- **Erreur** : *Given* un mot de passe faible ou 5 tentatives de connexion échouées, *When* l’utilisateur soumet, *Then* un message clair explique l’erreur ou le délai de blocage temporaire (HTTP `429`).
- **Hors ligne** : *Given* aucune connexion, *When* l’utilisateur tente une première inscription, *Then* l’écran affiche « Connexion requise pour créer un compte pour la première fois » sans perdre les champs saisis.

### US-02 — Gestion d’exploitations et parcelles sans GPS obligatoire (`EXG-PARC-01`) — `P0`
- *En tant que* producteur, *je veux* enregistrer une exploitation et ses parcelles sans être obligé d’activer le GPS, *afin de* suivre mes cultures même sans localisation précise.
- **Nominal** : *Given* un producteur authentifié sur `SCR-03`, *When* il crée une parcelle avec nom « Parcelle Nord », surface `1.5 ha`, sans GPS, *Then* la parcelle est enregistrée et affichée dans la liste.
- **Correction historisée** : *Given* une parcelle existante de `1.5 ha`, *When* le producteur corrige la surface à `1.25 ha`, *Then* la nouvelle surface s’affiche et l’ancienne valeur est conservée dans le journal des changements.
- **Erreur** : *Given* une surface `<= 0` ou non numérique, *When* il valide, *Then* le formulaire bloque et affiche un message d’erreur clair sur le champ.
- **Permission refusée** : *Given* un autre producteur B appelant `PATCH /api/v1/plots/{id_A}`, *When* la requête arrive au serveur, *Then* l’API retourne `403` (ou `404`) sans modifier la parcelle.

### US-03 — Campagnes agricoles avec dates exactes ou approximatives (`EXG-CAMP-01`) — `P0`
- *En tant que* producteur, *je veux* démarrer une campagne même si je ne connais pas la date exacte de semis, *afin de* ne pas être bloqué ni obligé d’inventer une date.
- **Nominal** : *Given* une parcelle sur `SCR-04`, *When* le producteur crée une campagne « Sorgho », date de semis `approximative : mi-juin 2026`, *Then* la campagne est créée avec `precision_date=approximative` et l’historique des campagnes précédentes reste intact.
- **Clôture** : *Given* une campagne active, *When* le producteur la clôture, *Then* elle passe en lecture historique et une nouvelle campagne peut être ouverte sur la même parcelle.

### US-04 — Saisie d’événements dans le carnet de parcelle hors ligne (`EXG-EVT-01`, `EXG-SYNC-01`) — `P0`
- *En tant que* producteur ou agent mandaté, *je veux* noter un semis, un arrosage ou une récolte même sans réseau, *afin de* tenir le carnet à jour directement au champ.
- **Hors ligne (nominal)** : *Given* un téléphone sans réseau sur `SCR-05`, *When* l’utilisateur saisit un événement « Irrigation — 2 heures », *Then* l’événement est sauvegardé localement avec un UUID unique et le badge `En attente de synchronisation`.
- **Correction** : *Given* un événement déjà enregistré, *When* l’utilisateur le corrige ou l’annule, *Then* la version précédente reste consultable dans l’historique avec date et auteur.
- **Permission refusée** : *Given* un agent non attribué à cette exploitation, *When* il tente `POST /api/v1/campaigns/{id}/events`, *Then* le serveur répond `403`.

### US-05 — Enregistrement d’une observation guidée et photo contrôlée (`EXG-OBS-01`, `EXG-OBS-02`, `EXG-SEC-01`) — `P0`
- *En tant que* producteur, *je veux* décrire un symptôme et joindre une photo avec des conseils simples de cadrage, *afin de* garder une trace fiable sans devoir deviner une maladie.
- **Nominal** : *Given* `SCR-06`, *When* l’utilisateur sélectionne `Feuille`, `Taches brunes`, `Quelques plants`, ajoute une photo nette JPEG et valide sans nommer de maladie, *Then* la photo est compressée, ses tags EXIF GPS sont supprimés, et l’observation est créée avec le statut `CONSTAT_UTILISATEUR`.
- **Erreur média** : *Given* un fichier non image (ex. `.exe`/`.pdf`) ou > taille max ou photo trop floue détectée localement, *When* l’utilisateur tente de l’ajouter, *Then* le fichier est rejeté avec un message explicatif et une proposition de reprendre la photo ou de continuer sans photo.

### US-06 — Sécurité agronomique & Signalement d’un contenu dangereux (`EXG-SEC-01`) — `P0`
- *En tant que* producteur, *je veux* voir clairement la différence entre mon constat et un avis d’agronome, et pouvoir signaler une erreur, *afin de* ne pas appliquer un conseil dangereux.
- **Nominal** : *Given* `SCR-07`, *When* le producteur consulte son observation, *Then* les blocs `Constat rapporté`, `Avis agent` (si présent) et `Revue agronome` (si présente) sont visuellement séparés, et un bouton `Signaler une erreur ou un conseil risqué` permet d’ouvrir un ticket incident horodaté.

### US-07 — Escalade d’une observation vers un agronome & Revue signée (`EXG-COOP-01`, `EXG-SEC-01`) — `P0`
- *En tant qu’*agronome, *je veux* consulter uniquement les observations qui m’ont été soumises et publier une revue structurée avec hypothèses et limites, *afin d’*accompagner prudemment les producteurs.
- **Nominal** : *Given* une observation soumise avec consentement sur `SCR-11`, *When* l’agronome saisit ses hypothèses différentielles, éléments manquants et recommandations prudentes, *Then* la revue est publiée avec son nom, organisme, date et limites, sans modifier le constat d’origine.
- **Permission refusée** : *Given* une observation gardée privée par le producteur, *When* un agronome tente d’y accéder par API, *Then* le serveur répond `403`/`404`.

### US-08 — Synchronisation hors ligne, reprise et résolution de conflit (`EXG-SYNC-01`) — `P0`
- *En tant qu’*utilisateur terrain, *je veux* que mes saisies hors ligne se synchronisent sans doublon ni perte au retour du réseau, et être averti en cas de conflit, *afin de* faire confiance à l’application.
- **Reprise & anti-doublon** : *Given* 3 opérations locales en attente après redémarrage du téléphone, *When* le réseau revient et la sync s’exécute (même avec coupure intermédiaire), *Then* chaque opération est appliquée exactement une fois côté serveur (idempotence par UUID).
- **Conflit** : *Given* une parcelle modifiée entre-temps par un agent sur le serveur (`version=2` vs `base_version=1`), *When* le client synchronise, *Then* le serveur renvoie `409 Conflict` et `SCR-09` affiche les deux versions pour arbitrage explicite sans écrasement silencieux.

### US-09 — Consultation météo sourcée et honnête (`EXG-MET-01`) — `P1`
- *En tant que* producteur ou agent, *je veux* voir les prévisions météo de ma localité avec leur source et leur ancienneté, *afin de* savoir dans quelle mesure je peux m’y fier.
- **Nominal** : *Given* une localité au Tchad sur `SCR-08`, *When* la météo est chargée, *Then* l’écran affiche température, pluie prévue, source (ex. Open-Meteo), date/heure de collecte (`UTC+1`), horizon et limite de résolution.
- **Hors ligne / Indisponible** : *Given* aucune connexion et un cache datant de 12 h, *When* l’écran s’ouvre, *Then* un bandeau indique `Données enregistrées il y a 12 h (peuvent ne plus être à jour)`. S’il n’y a aucun cache, l’écran affiche `Météo indisponible hors ligne` sans aucune valeur inventée.

### US-10 — Gestion des mandats coopératives/agents et retrait immédiat (`EXG-RBAC-02`, `EXG-COOP-01`) — `P1`
- *En tant que* producteur membre d’une coopérative, *je veux* pouvoir quitter la coopérative ou révoquer l’accès d’un agent à tout moment, *afin de* garder la souveraineté sur mes données.
- **Nominal** : *Given* un partage actif sur `SCR-10`, *When* le producteur clique « Révoquer l’accès », *Then* toute requête ultérieure de l’agent ou du responsable coopérative sur ses parcelles privées reçoit immédiatement `403`.

### US-11 — Tableau de bord sobre et export individuel sécurisé (`EXG-DASH-01`) — `P1`
- *En tant que* producteur, *je veux* voir l’essentiel de mes parcelles, observations et éléments à synchroniser, et exporter mon propre carnet en CSV/PDF, *afin de* conserver ou partager un résumé lisible.
- **Sécurité export** : *Given* une demande d’export sur la parcelle du producteur A, *When* le fichier est généré côté serveur, *Then* il ne contient que les données de A avec mention des données manquantes et période couverte.

### US-12 — Journalisation des actions d’administration sensibles (`EXG-RBAC-02`) — `P0`
- *En tant qu’*administrateur technique, *je veux* valider un compte agent/agronome ou désactiver une fonction en cas d’incident avec trace obligatoire, *afin de* garantir la gouvernance et l’auditabilité.
- **Erreur** : *Given* une action sensible sur `SCR-12` sans champ `motif` rempli, *When* l’admin soumet, *Then* l’API rejette la requête (`400 Bad Request`).

---

## 2. Spécification des écrans du MVP (Section 63)

> **Règles transversales appliquées à tous les écrans (`SCR-01` à `SCR-12`)** : compatibilité mobile dès `320 px` de large, champs visibles au-dessus du clavier virtuel, sauvegarde brouillon locale si saisie longue, indicateur de statut réseau/sync visible dans l’en-tête, aucun texte purement dépendant de la couleur.

| ID Écran | Nom & Objectif | Utilisateurs | Données affichées | Actions principales | États obligatoires | Exigences liées |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **SCR-01** | **Accueil / Tableau de bord terrain** — Point d’entrée rapide | Producteur, Agent | Résumé parcelles actives, dernières observations, compteur file sync, carte météo résumée (avec fraîcheur) | + Parcelle, + Événement, + Observation, Ouvrir Sync, Ouvrir Météo | Vide (guide 1re parcelle), Chargement, Hors ligne, Erreur partielle (ex. météo KO mais parcelles OK) | `EXG-UX-01`, `EXG-UX-02`, `EXG-DASH-01`, `EXG-SYNC-01` |
| **SCR-02** | **Connexion / Inscription & Consentements** | Tous | Formulaire auth, résumé confidentialité, 4 cases de consentement séparées | Se connecter, S’inscrire, Mot de passe oublié | Erreur validation, Compte bloqué (429), Hors ligne (info connexion requise 1re fois) | `EXG-AUTH-01`, `EXG-AUTH-02` |
| **SCR-03** | **Exploitations & Création de parcelle** | Producteur, Agent mandaté | Liste exploitations/parcelles, surface + unité, badge sync | Créer/modifier/archiver exploitation ou parcelle, localisation facultative | Vide, Erreur surface/champ, Hors ligne (`En attente`), Conflit | `EXG-PARC-01`, `EXG-SYNC-01` |
| **SCR-04** | **Fiche Parcelle & Campagnes** | Producteur, Agent mandaté | Infos parcelle, journal corrections surface, campagne active, historique campagnes clôturées | Nouvelle campagne, Clôturer campagne, Ouvrir carnet, Exporter carnet | Vide (aucune campagne), Hors ligne, Lecture seule si clôturée | `EXG-PARC-01`, `EXG-CAMP-01`, `EXG-DASH-01` |
| **SCR-05** | **Carnet d’événements** | Producteur, Agent mandaté | Timeline filtrable (période, type), auteur, quantités/unités, marqueur modifié/annulé | + Événement rapide (icône+texte), Corriger/Annuler avec historique | Vide, Erreur champ, Hors ligne (`En attente`) | `EXG-EVT-01`, `EXG-SYNC-01` |
| **SCR-06** | **Saisie guidée Observation & Photo** | Producteur, Agent mandaté | Bandeau `Constat ≠ Diagnostic`, choix guidés symptômes, guide cadrage/lumière photo, aperçu compressé | Prendre/remplacer/supprimer photo, Enregistrer privé ou Soumettre pour avis | Photo floue/invalide (reprise guidée), Permission caméra refusée (continuer sans photo), Hors ligne | `EXG-OBS-01`, `EXG-OBS-02`, `EXG-SEC-01`, `EXG-SYNC-01` |
| **SCR-07** | **Détail d’Observation & Avis** | Producteur, Agent, Agronome | 3 blocs distincts : Constat rapporté · Note agent · Revue agronome (signée + limites) | Soumettre à un expert, Signaler contenu erroné/dangereux, Supprimer photo | En attente d’avis, Avis disponible, Photo en attente d’envoi réseau | `EXG-OBS-01`, `EXG-SEC-01`, `EXG-COOP-01` |
| **SCR-08** | **Météo locale sourcée** | Producteur, Agent, Coopérative | Localité, prévisions J à J+5, pluie prévue/T°, **Source, Heure collecte (UTC+1), Horizon, Résolution** | Actualiser, Changer de localité autorisée | Cache frais, Cache périmé (bandeau alerte), Indisponible (aucune valeur inventée) | `EXG-MET-01`, `EXG-UX-01` |
| **SCR-09** | **Centre de synchronisation & Conflits** | Producteur, Agent | Liste opérations (`en attente`, `en échec`, `conflit`), poids photos en attente, date dernière sync | Synchroniser maintenant, Envoyer photos, Résoudre un conflit (comparaison 2 versions) | Tout synchronisé, En cours, Erreur réseau (réessayer), Conflit à arbitrer | `EXG-SYNC-01`, `EXG-UX-01` |
| **SCR-10** | **Profil, Consentements & Partages** | Tous | Infos compte, état des consentements, liste coopératives/agents ayant accès, sessions actives | Modifier consentement, Révoquer partage/agent, Déconnecter appareils, Supprimer compte | Confirmation double pour suppression/révocation, Hors ligne (action différée ou bloquée selon sensibilité) | `EXG-AUTH-01`, `EXG-AUTH-02`, `EXG-COOP-01`, `EXG-RBAC-02` |
| **SCR-11** | **Espace Agent / File de revue Agronome** | Agent, Agronome, Coop Admin | Agent : exploitations attribuées ; Agronome : observations soumises à revoir ; Coop : agrégats consentis | Ouvrir dossier autorisé, Publier revue agronome structurée, Gérer mandats (Coop Admin) | Vide, Accès refusé (403 si hors mandat), Hors ligne (lecture dossiers mis en cache) | `EXG-RBAC-01`, `EXG-RBAC-02`, `EXG-COOP-01`, `EXG-SEC-01` |
| **SCR-12** | **Console Administration & Audit** | Admin technique | Demandes de rôles, tickets signalements incidents, statut santé système, journal d’audit | Approuver rôle (avec motif), Désactiver fonction en urgence, Consulter audit | Motif manquant (bloqué), Erreur serveur | `EXG-RBAC-01`, `EXG-RBAC-02`, `EXG-SEC-01` |

---

## 3. Bibliothèque de scénarios métier de référence (`EXEMPLES FICTIFS` — Section 65)

> **Mention obligatoire (Section 65)** : les 6 scénarios ci-dessous sont **entièrement fictifs**. Ils ne représentent pas des données réelles collectées au Tchad ; ils servent à valider les parcours et les tests automatisés.

- **SCN-01 — Producteur créant une parcelle sans GPS** *(fictif)* : Moussa (rôle `producteur`, téléphone Android 2 Go RAM) ouvre `SCR-03`, crée l’exploitation « Ferme Familiale Est » (zone indicative : Chari-Baguirmi), puis ajoute « Parcelle Tomate 1 » de `0.5 ha` en laissant le GPS désactivé. Le système valide sans erreur, crée la parcelle et n’enregistre aucune coordonnée GPS.
- **SCN-02 — Saisie d’un semis avec date approximative** *(fictif)* : Sur « Parcelle Mil Sud », Amina démarre une campagne `Mil` sur `SCR-04` en choisissant `Date approximative : fin juin 2026`. Le système enregistre `precision_date=approximative` et n’affiche aucun compte à rebours prétendument précis au jour près.
- **SCN-03 — Observation enregistrée hors ligne puis synchronisée** *(fictif)* : Sans réseau mobile au champ, un agent mandaté ouvre `SCR-06`, décrit un jaunissement sur quelques feuilles de tomate, prend une photo (compressée à 420 Ko, EXIF GPS retiré) et valide. Il ferme l’application et redémarre son téléphone. De retour en zone 3G, `SCR-09` synchronise l’observation et la photo via `client_operation_id` sans créer de doublon.
- **SCN-04 — Photo floue refusée et reprise guidée** *(fictif)* : Un utilisateur prend une photo très floue en marchant. Le contrôle local sur `SCR-06` détecte une netteté insuffisante et affiche : *« La photo semble floue. Essayez de vous stabiliser avec le soleil dans le dos, ou continuez sans photo. »* L’utilisateur reprend une photo nette qui est acceptée.
- **SCN-05 — Cas incertain / Abstention & Orientation vers un expert** *(fictif)* : Un producteur enregistre des feuilles flétries (pouvant relever d’un stress hydrique, d’une maladie racinaire ou d’un ravageur). L’application affiche clairement *« Constat enregistré — plusieurs causes sont possibles (eau, sol, ravageur ou maladie). Aucun traitement automatique n’est recommandé. »* et propose de soumettre la fiche à l’agronome rattaché.
- **SCN-06 — Agent consultant uniquement les parcelles autorisées** *(fictif)* : L’agent Jean est mandaté pour l’exploitation #101 mais pas pour #102. Sur `SCR-11`, seule #101 apparaît. S’il appelle manuellement `GET /api/v1/farms/102`, le backend renvoie `403 Forbidden` et journalise la tentative non autorisée.

---

## 4. Questions de contrôle (Sections 57, 63, 65)
1. **Preuve contexte Tchad** : Les scénarios et écrans couvrent explicitement les conditions réelles attendues (absence de GPS, dates approximatives, téléphone modeste, coupure réseau + redémarrage, reprise de photo floue, prudence agronomique).
2. **Données/compétences manquantes** : Validation des libellés exacts et des maquettes basse fidélité auprès de vrais producteurs/agents au Tchad (Phase 1 terrain / Phase 4).
3. **Cas d’échec & limites** : Saisie interrompue par appel téléphonique/batterie (atténué par brouillon local), photo non transférée faute de forfait (atténué par séparation sync texte vs média), incompréhension des conflits (atténué par comparaison simplifiée dans `SCR-09`).
4. **Vérification objective** : Chaque User Story possède des critères `Given/When/Then` directement traduisibles en tests automatisés API/E2E et en scénarios de tests utilisateurs.

---

## 5. Contrôle de conformité du fichier (Section 01)
- **Chemin** : `docs/01_specification/03_user_stories_ecrans_et_scenarios.md`
- **Fonction** : Backlog de User Stories (`US-01` à `US-12`), catalogue des 12 écrans du MVP (`SCR-01` à `SCR-12`) et 6 scénarios métier fictifs (`SCN-01` à `SCN-06`).
- **Dépendances** : `docs/01_specification/02_exigences_regles_metier_et_rbac.md`.
- **Commande de vérification** : Vérification de la couverture 100 % dans `docs/01_specification/04_modeles_fiches_et_tracabilite.md`.

