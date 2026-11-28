# 02 — Étude de cadrage initiale (Section 72, Annexes 1 & 2)

> **Référence maître** : [AGROSMART_AI_PROMPT_70_PAGES_MINIMUM_VERSION_INTEGRALE.pdf](../../AGROSMART_AI_PROMPT_70_PAGES_MINIMUM_VERSION_INTEGRALE.pdf) (Sections 02, 03, 04, 07, 15–19, 27, 45, 72 ; Annexes 1, 2 et 8)  
> **Date** : 2026-11-26  
> **Code applicatif généré à ce stade** : **Aucun** (conformément aux sections 01, 72 et Annexe 8).

---

## 1. Résumé exécutif & Priorité Tchad

**AGROSMART AI** vise à construire une plateforme numérique d’aide à la décision agricole utile, sobre, fiable et sécurisée, conçue **d’abord pour le Tchad**.

- **Priorité géographique absolue (Tchad d’abord)** : la recherche utilisateur, le choix des cultures, la provenance des données, la conformité juridique, la validation agronomique et le pilote sont réalisés au Tchad.
- **Extension Cameroun puis CEMAC (ultérieure et conditionnelle)** : aucune règle agronomique, aucun calendrier cultural ni aucun modèle IA conçu au Tchad ne sera transféré automatiquement au Cameroun ou vers un autre pays de la CEMAC. Chaque pays d’expansion fera l’objet d’une étude autonome et d’un pilote local (Sections 04, 51, 52).
- **Orientation stratégique recommandée** : bâtir un **MVP v1 sans modèle de vision IA en production**, centré sur la valeur terrain immédiate, sûre et mesurable — **Carnet de parcelle hors ligne + Collecte guidée d’observations/photos (avec séparation stricte constat/diagnostic) + Informations météo sourcées avec cache** — tout en préparant proprement la collecte consentie de données qui permettra, dans un second temps (Phase 6), d’entraîner et d’évaluer rigoureusement une pré-analyse visuelle prudente sur des données tchadiennes réelles.

> **Pourquoi ce choix ?** Sur le terrain, la qualité de l’organisation des parcelles, la traçabilité des observations (partageables avec un agent ou un agronome) et une météo honnête créent de la valeur dès le premier jour **sans exposer le producteur au risque d’un faux diagnostic IA**. Les jeux de données publics existants (ex. PlantVillage) sont majoritairement pris en laboratoire sur fond uni et généralisent mal aux conditions réelles de terrain.

---

## 2. Contexte agricole tchadien et cultures candidates (sans statistiques inventées)

### 2.1 Grille d’analyse par zone agroécologique (`FAIT VÉRIFIÉ` — cadres FAO/GIEWS & FEWS NET)

Le Tchad ne présente pas une agriculture uniforme : les systèmes de culture suivent un fort gradient pluviométrique Nord–Sud, habituellement structuré en trois grandes zones agroécologiques. *Aucun chiffre de production, rendement ou part de marché n’est inventé ici ; les chiffres locaux précis devront être recueillis auprès de sources primaires datées et d’entretiens terrain.*

| Zone agroécologique | Profil climatique général *(FAO/GIEWS)* | Cultures candidates documentées | Systèmes & saisons indicatifs *(à confirmer localement)* | Contraintes / incertitudes à vérifier sur le terrain |
| :--- | :--- | :--- | :--- | :--- |
| **Zone saharienne** *(Extrême Nord)* | Aride (< 200 mm/an, pluies très rares/irrégulières) | Palmier dattier, maraîchage oasien localisé | Agriculture pluviale quasi absente ; micro-calendriers d’oasis liés à l’eau souterraine | Faible densité agricole, connectivité et logistique pilote très contraintes (`À CONFIRMER`) |
| **Zone sahélienne** *(Bande centrale & bassin du Lac)* | Semi-aride (env. 200 à 700 mm/an, forte variabilité) | **Mil** (notamment mil chandelle), **sorgho pluvial** (cycle court), **sorgho de décrue (*berbéré*)**, **maraîchage de contre-saison** (oignon, ail, tomate, gombo, légumes feuilles) autour des wadis, mares et du Lac Tchad | Pluvial : préparation avril–mai, semis juin–juillet, récolte sept.–oct. ; *Berbéré* : repiquage sept.–oct., récolte déc.–févr. | Dates très sensibles au démarrage réel des pluies ; besoins hydriques et variétés exactes `À CONFIRMER (EXPERT)` |
| **Zone soudanienne** *(Sud)* | Tropical humide / savane (> 700 mm/an, jusqu’à > 1 200 mm/an) | **Sorgho** (cycle long), **maïs**, **mil**, **arachide**, **sésame**, **coton**, **maraîchage de bas-fonds** (Chari, Logone) | Démarrage des pluies plus précoce (mai) ; semis mi-mai à juin ; récolte sept.–nov. ; contre-saison en bas-fonds | Forte diversité de filières ; accès aux intrants et circuits coopératifs `À CONFIRMER (TERRAIN)` |

### 2.2 Acteurs institutionnels existants au Tchad (`FAIT VÉRIFIÉ` — **pistes à contacter uniquement, aucun partenariat acquis**)

- **ITRAD** (*Institut Tchadien de Recherche Agronomique pour le Développement*) : recherche agronomique publique, variétés adaptées et semences de base.
- **ANADER** (*Agence Nationale d’Appui au Développement Rural*) : vulgarisation agricole et accompagnement technique sur le terrain.
- **ANAM / Météo Tchad** (*Agence Nationale de la Météorologie*) : observation météorologique, prévisions et bulletins agro-météorologiques.
- **ANSICE** (*Agence Nationale de Sécurité Informatique et de Certification Électronique*) : autorité de contrôle instituée par la Loi n° 006/PR/2015, chargée de superviser l’application de la **Loi n° 007/PR/2015 du 10 février 2015 portant protection des données à caractère personnel** (droits d’information, d’accès, de rectification, d’effacement et d’opposition).

> **Mention obligatoire (Section 44)** : aucune de ces institutions n’est partenaire du projet à ce jour. Elles sont recensées uniquement comme repères institutionnels et pistes potentielles de prise de contact.

### 2.3 Éléments manquants nécessitant recherche terrain (Phase 1)
- Profils réels des téléphones utilisés (version Android, RAM, stockage disponible, qualité caméra) : `À CONFIRMER (TERRAIN)`.
- Qualité réelle de la couverture réseau (2G/3G/4G), coût de la donnée mobile et accès à l’électricité/recharge : `À CONFIRMER (TERRAIN)`.
- Pratiques actuelles de suivi (cahiers papier, WhatsApp, appels aux agents, mémoire orale) et principaux problèmes vécus : `À CONFIRMER (TERRAIN)`.
- Langues parlées et lues dans la zone pilote (français simple, arabe tchadien, langues locales) : `À CONFIRMER (TERRAIN)`.

---

## 3. Matrice de priorisation du MVP (Section 07 & Annexe 1)

### 3.1 Critères et pondérations proposés (soumis à validation)

Chaque fonction candidate est notée de **1 (défavorable)** à **5 (très favorable)** sur 7 critères issus de l’Annexe 1 :

| Critère | Poids | Justification de la pondération |
| :--- | :---: | :--- |
| **1. Valeur utilisateur concrète** | 20 % | Utilité directe sur un besoin quotidien documentable |
| **2. Fréquence du problème** | 15 % | Problème récurrent tout au long de la campagne |
| **3. Faisabilité technique (offline / mobile modeste)** | 15 % | Capacité à livrer un outil fiable avec moyens maîtrisés |
| **4. Disponibilité des données** | 15 % | Données réellement disponibles et légalement utilisables dès aujourd’hui |
| **5. Maîtrise des coûts (initial + récurrent)** | 10 % | Soutenabilité financière pour un pilote au Tchad |
| **6. Sécurité agronomique (5 = risque faible si erreur)** | 15 % | Protection des producteurs contre tout conseil dommageable |
| **7. Facilité de validation objective** | 10 % | Possibilité de prouver que la fonction marche avant mise en ligne |
| **Total** | **100 %** | |

### 3.2 Comparaison pondérée des fonctions candidates

| Fonction candidate | Utilisateur principal | Val. (20%) | Fréq. (15%) | Fais. (15%) | Donn. (15%) | Coût (10%) | Séc. agro (15%) | Valid. (10%) | **Score /5** | **Décision recommandée** |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **F1. Exploitations, parcelles & carnet d’événements hors ligne** | Producteur, Agent | 4 | 5 | 4 | 5 | 5 | 5 | 5 | **4,65** | **MVP v1 (Essentiel)** |
| **F2. Fiche d’observation guidée (symptômes + photos + statut constat)** | Producteur, Agent, Agronome | 5 | 4 | 4 | 5 | 4 | 4 | 4 | **4,35** | **MVP v1 (Essentiel)** |
| **F3. Météo contextualisée et sourcée (avec provenance, fraîcheur & cache)** | Producteur, Agent | 4 | 5 | 4 | 4 | 4 | 4 | 4 | **4,15** | **MVP v1 (Secondaire / activable)** |
| **F4. Calendrier cultural personnalisé (saisie manuelle + rappels simples)** | Producteur, Agent | 4 | 4 | 4 | 3 | 5 | 3 | 4 | **3,80** | **Phase suivante (v1.1)** *(après validation locale des fiches)* |
| **F5. Bibliothèque de fiches agricoles validées & sourcées** | Producteur, Agent | 4 | 3 | 5 | 2 | 4 | 3 | 3 | **3,40** | **Phase suivante (v1.1)** *(dépend d’agronomes validateurs)* |
| **F6. Espace Coopérative / revue agronome structurée (workflow escalade)** | Agent, Agronome, Coopérative | 4 | 3 | 4 | 4 | 4 | 5 | 4 | **4,00** | **MVP v1 léger** *(partage agent/agronome sur consentement)* |
| **F7. Pré-analyse visuelle IA (maladies/ravageurs sur photo)** | Producteur, Agent | 5 | 4 | 2 | 1 | 2 | 1 | 1 | **2,45** | **Reportée (Phase 6)** *(données locales & validation absentes)* |
| **F8. Sols, irrigation avancée & cartographie SIG complète** | Agronome, Coopérative | 3 | 2 | 3 | 1 | 3 | 2 | 2 | **2,25** | **Exclue du MVP** *(mesures labo/SIG non prioritaires)* |

---

## 4. Recommandation de MVP, alternatives et critères de sortie

### 4.1 Cas d’usage initial recommandé : « Carnet de terrain & Observation assistée (hors ligne) »

Permettre à un **producteur** (autonome ou accompagné par un **agent de terrain**) d’enregistrer ses exploitations, parcelles (GPS facultatif), campagnes et événements quotidiens **même sans connexion**, de documenter proprement une anomalie/symptôme par **fiche d’observation + photo contrôlée**, de consulter une **météo transparente et mise en cache**, et (si souhaité avec consentement) de **soumettre l’observation à un agent/agronome identifié** pour avis humain.

- **Périmètre essentiel (obligatoire MVP v1)** :
  1. Comptes simples, authentification sécurisée et gestion stricte des rôles côté serveur (`producteur`, `agent`, `agronome`, `admin`).
  2. Consentement explicite et paramétrage de confidentialité (photos, localisation facultative, partage avec agent/coopérative).
  3. Gestion Exploitations → Parcelles (sans GPS obligatoire, historique préservé) → Campagnes → Carnet d’événements (semis, désherbage, irrigation, intrants, récolte).
  4. Fiche d’observation structurée (partie de plante, symptômes guidés, étendue, durée, photo compressée sans EXIF GPS) avec distinction visuelle stricte **Constat ≠ Diagnostic**.
  5. Mode hors ligne robuste + file de synchronisation visible (`local`, `en attente`, `synchronisé`, `en échec`) et gestion non silencieuse des conflits.
  6. Circuit léger de soumission d’une observation à un agronome/agent habilité (statut « En attente d’avis humain » / « Avis expert daté et signé »).
- **Périmètre secondaire (inclus si validé en Phase 0/2)** :
  - Consultation météo par zone/localité avec affichage systématique de la **source**, du **fuseau horaire (WAT / UTC+1)**, de la **date de mise à jour**, de l’**horizon** et d’un **état indisponible/périmé honnête**.
  - Export résumé individuel (PDF/CSV) du carnet d’une parcelle par son propriétaire.
- **Liste explicite d’exclusions du MVP v1** :
  - ❌ Aucun diagnostic automatique par IA ni score de probabilité maladie en production.
  - ❌ Aucune recommandation ou dosage automatique de produits phytosanitaires.
  - ❌ Aucun calcul automatique de pH/composition du sol à partir d’une photo.
  - ❌ Aucune cartographie publique ni polygone SIG complexe obligatoire.
  - ❌ Aucune extension Cameroun/CEMAC dans le MVP v1 (mais configuration pays isolée dans l’architecture).
  - ❌ Aucune traduction automatique non relue par un humain.

### 4.2 Alternatives étudiées

| Alternative | Avantages | Limites & Risques | Coût / Complexité |
| :--- | :--- | :--- | :--- |
| **Option A (Recommandée)** : Carnet hors ligne + Observations/Photos + Escalade humaine + Météo sourcée | Utile immédiatement ; risque agronomique très faible ; prépare légalement le dataset local futur | Moins « spectaculaire » en démo qu’une IA photo immédiate | Faible à modéré |
| **Option B** : Prototype IA photo en premier (transfert sur PlantVillage/PlantDoc) | Démonstrateur visuel rapide | **Risque critique** : faux diagnostics sur variétés/éclairages tchadiens, violation des sections 15–18 et 72 | Modéré à élevé (validation agronomique coûteuse) |
| **Option C** : Bibliothèque agricole + Météo seule (lecture seule) | Très simple à développer | Faible différenciation et rétention ; ne collecte aucune donnée d’observation structurée | Très faible |

### 4.3 Critères objectifs de sortie du MVP (avant toute extension)
1. **Qualité logicielle** : 100 % des tests critiques passés (RBAC côté serveur, validation entrées, synchronisation hors ligne Annexe 6, sécurité Annexe 7).
2. **Performance terrain** : tâches clés (créer parcelle, enregistrer événement, saisir observation avec photo) réalisables hors ligne sur smartphone Android d’entrée de gamme et synchronisées sur réseau lent simulé sans perte ni doublon.
3. **Validation utilisateur (pilote restreint)** : taux de complétion des tâches prioritaires mesuré auprès d’utilisateurs réels sans assistance excessive ; compréhension vérifiée de la différence entre constat, météo et avis expert.
4. **Conformité & gouvernance** : audit Go/No-Go (Section 71) signé sans vulnérabilité critique ni traitement de données sans base légale.

---

## 5. Zones pilotes candidates au Tchad et critères de sélection (Section 50)

Aucune zone n’est figée avant décision du porteur de projet. Voici **3 zones candidates** à comparer selon des critères objectifs :

| Critère de sélection | Candidate 1 : **Ceinture maraîchère périurbaine de N’Djamena (Chari-Baguirmi / Mandelia)** | Candidate 2 : **Zone soudanienne (ex. Logone Occidental / Moyen-Chari — autour de Moundou ou Sarh)** | Candidate 3 : **Bassin sahélien / Lac ou Guéra (cultures pluviales + décrue *berbéré*)** |
| :--- | :--- | :--- | :--- |
| **Cultures typiques** *(à confirmer)* | Maraîchage (tomate, oignon, gombo, légumes feuilles) sur cycles courts | Sorgho, maïs, arachide, sésame, maraîchage de bas-fonds | Mil, sorgho pluvial, *berbéré*, maraîchage autour des wadis/cuvettes |
| **Avantage pour un 1er pilote** | Cycles courts (retours rapides en quelques semaines), proximité d’agronomes/institutions, coûts de déplacement réduits | Fort enjeu agricole vivrier et commercial, tissu coopératif actif | Forte pertinence climatique (variabilité pluies & décrue) |
| **Contraintes / Risques** | Moins représentatif des grandes cultures pluviales rurales | Logistique & déplacements plus coûteux si l’équipe est à N’Djamena | Connectivité très fragile, logistique et contexte sécuritaire à évaluer (`À CONFIRMER`) |

> **Recommandation de cadrage** : démarrer le **tout premier pilote technique et UX** dans une zone accessible à l’équipe porteuse (souvent une zone maraîchère périurbaine ou un périmètre coopératif où un agent de terrain est déjà disponible), afin d’itérer rapidement sur un cycle cultural court avant d’étendre à une grande zone pluviale.

---

## 6. Données, Sources et Licences (Annexe 2 — Fiches sources)

> **Règle Annexe 2** : toute information non vérifiée directement sur la documentation contractuelle officielle est marquée `À CONFIRMER`.

### Fiche Source S-01 : Open-Meteo (Prévisions météorologiques)
- **Organisme** : Open-Meteo (modèles globaux agrégés : ECMWF IFS, GFS, ICON).
- **URL officielle** : `https://open-meteo.com/` (consulté le 2026-11-26 via recherche web).
- **Licence & conditions commerciales** : CC-BY 4.0 gratuit (jusqu’à 10 000 appels/jour) **strictement limité à un usage non commercial** ; tout usage commercial/entreprise/abonnement requiert un plan payant dédié (`À CONFIRMER` : tarification exacte au moment du pilote).
- **Zone, résolution & période** : Couverture mondiale incluant le Tchad ; résolution issue de modèles globaux (ne pas prétendre à une précision à la parcelle).
- **Limites & hors ligne** : Aucun modèle local tchadien natif ; nécessite mise en cache serveur/client et affichage explicite de la date de collecte.

### Fiche Source S-02 : NASA POWER (Climatologie / Agrométéorologie historique)
- **Organisme** : NASA Langley Research Center (US Government).
- **URL officielle** : `https://power.larc.nasa.gov/` (consulté le 2026-11-26 via recherche web).
- **Licence & conditions commerciales** : Domaine public / Open Data (usage commercial et non commercial autorisé avec attribution recommandée ; `À CONFIRMER` sur les conditions API exactes avant intégration).
- **Zone & limites** : Grille mondiale couvrant le Tchad ; utile pour estimations historiques/tendances, **pas** pour des prévisions court terme à l’échelle de la parcelle.

### Fiche Source S-03 : CHIRPS (Estimations pluviométriques satellite + stations)
- **Organisme** : Climate Hazards Center (UC Santa Barbara).
- **URL officielle** : `https://www.chc.ucsb.edu/data/chirps` (consulté le 2026-11-26 via recherche web).
- **Licence & conditions commerciales** : Domaine public / CC-BY 4.0 (usage commercial et non commercial autorisé avec attribution).
- **Zone & limites** : Résolution spatiale 0,05° (~5 km), très utilisé pour le suivi pluviométrique en Afrique ; produit d’estimation rétrospective/quasi-temps réel, pas une prévision future.

### Fiche Source S-04 : ANAM / Météo Tchad (Source nationale de référence)
- **Organisme** : Agence Nationale de la Météorologie du Tchad.
- **URL officielle** : `https://meteotchad.org/` (consulté le 2026-11-26 via recherche web).
- **Licence & accès API** : `À CONFIRMER` (vérifier si des bulletins publics ou une convention d’accès technique existent).
- **Intérêt** : Seule autorité nationale produisant des bulletins agro-météorologiques locaux officiels au Tchad.

### Fiche Source S-05 : Jeux d’images publics (PlantVillage / PlantDoc) — *Évaluation uniquement, exclus du MVP*
- **PlantVillage** : Licence académique / CC-BY / CC0 selon distribution (`À CONFIRMER` sur le dépôt source exact) ; **limite critique** : photos de feuilles détachées en laboratoire sur fond uni → non représentatif des champs tchadiens.
- **PlantDoc** : Licence CC-BY 4.0 (GitHub IIT Gandhinagar) ; ~2 600 images issues du web, bruit d’annotation possible et faible volume par classe → insuffisant seul pour un déploiement fiable au Tchad.
- **Conclusion IA** : ces jeux peuvent servir uniquement de *baseline* de recherche en Phase 6, **jamais** de preuve de performance terrain au Tchad.

---

## 7. Architecture minimale recommandée (Section 27 — à valider en Phase 2)

Conformément à la section 27, l’architecture cible démarre par un **monolithe modulaire** pour maîtriser coûts, sécurité et maintenabilité :

```text
[Client Terrain Offline-First]  <--- HTTPS / JSON + File Sync --->  [API Monolithe Modulaire]
  (PWA ou App Android légère :                                         - Module Auth & RBAC
   Stockage local IndexedDB/SQLite                                     - Module Exploitations/Parcelles
   + Compression photo sans EXIF)                                      - Module Campagnes & Carnet
                                                                       - Module Observations & Revue Expert
                                                                       - Module Météo (adaptateur + cache)
                                                                       - Module Config Pays (TD par défaut)
                                                                            |            |
                                                                            v            v
                                                                     [PostgreSQL]  [Stockage Objet Privé]
                                                                     (Données &     (Photos chiffrées,
                                                                      historique)    URLs signées temporaires)
```

- **Option stack de référence** : Backend **Python + FastAPI** (ou alternative TypeScript/Node si l’équipe la maîtrise mieux), Base **PostgreSQL** (sans PostGIS tant que le SIG avancé n’est pas requis), Stockage média **compatible S3 privé** (ex. MinIO en dev / stockage objet sécurisé en prod), Client **PWA React/TypeScript** vs **Mobile dédié** (à trancher sur prototype réel sur smartphone modeste en Phase 2, section 31).
- **Séparation multi-pays dès le schéma** : une table/configuration `country_config` (`TD` par défaut) évite de coder en dur les fuseaux horaires (`Africa/Ndjamena`), unités ou règles locales tout en bloquant l’activation d’un autre pays sans validation.

---

## 8. Traitement des 4 questions de contrôle obligatoires (Section 72)

1. **Quelle preuve permet de justifier ce choix dans le contexte du Tchad ?**
   - Les cadres FAO/GIEWS et FEWS NET confirment la forte hétérogénéité agroécologique du Tchad (saharienne, sahélienne, soudanienne) et la dépendance aux pluies/décrue. La Loi n° 007/PR/2015 encadre les données personnelles via l’ANSICE. L’absence de jeu de données d’images phytosanitaires validé pour le Tchad justifie objectivement de reporter l’IA visuelle en Phase 6 et de sécuriser d’abord le carnet hors ligne, l’observation structurée et la météo sourcée.
2. **Quelles données ou compétences manquent encore, et comment les obtenir sans inventer ?**
   - Il manque : (a) des entretiens terrain sur les appareils, le réseau, les langues et les besoins réels de la zone pilote ; (b) un agronome local pour valider fiches culturales, glossaire et taxonomie de symptômes ; (c) un juriste local pour vérifier les formalités ANSICE ; (d) une vérification directe des conditions d’accès ANAM et du budget réel du porteur. Elles s’obtiennent par enquête terrain (Phase 1) et consultations ciblées.
3. **Quels sont les cas d’échec, les risques pour l’utilisateur et les limites à afficher ?**
   - Cas d’échec : perte de saisie hors ligne, confusion entre un constat utilisateur et un diagnostic officiel, météo périmée prise pour une prévision du jour, fuite de localisation d’une parcelle.
   - Limites à afficher dans l’interface : mention permanente « Constat non diagnostiqué — consulter un agronome en cas de doute », source/date/résolution de la météo, statut de synchronisation local/serveur, et absence d’IA diagnostique active en v1.
4. **Comment vérifier objectivement que la fonction est correcte avant de passer à l’étape suivante ?**
   - Pour cette Phase 0 : relecture et validation écrite par le porteur de projet des décisions structurantes ci-dessous, avant toute spécification détaillée (Phase 1), architecture (Phase 2) ou ligne de code (Phase 3).

---

## 9. Liste courte des décisions structurantes à confirmer par le porteur de projet

Pour avancer **du début jusqu’à la fin sans erreur**, merci de valider ou d’ajuster les points suivants :

1. **Validation du MVP v1 (`D-02`)** : Confirmez-vous de démarrer par le socle **Carnet de parcelle hors ligne + Observations/Photos (constat ≠ diagnostic) + Escalade vers agent/agronome + Météo sourcée**, en reportant le modèle de vision IA à la Phase 6 (une fois les données locales collectées et évaluées) ?
2. **Zone pilote & cultures initiales au Tchad (`D-01`)** : Quelle zone ciblez-vous en premier (ex. périurbain de N’Djamena en maraîchage, zone soudanienne au sud, ou autre région) ?
3. **Utilisateurs pilotes (`D-03`)** : Le premier pilote visera-t-il prioritairement des **agents de terrain / coopératives** accompagnant les producteurs, ou des **producteurs individuels** directement ?
4. **Équipe, budget et ressources disponibles (`D-07`, `D-08`)** : Travaillez-vous seul ou avec une équipe ? Avez-vous déjà accès à un agronome local / des contacts terrain au Tchad, et quel ordre de grandeur de budget d’exploitation mensuel envisagez-vous pour le pilote (ex. hébergement minimal) ?
5. **Préférence technique initiale (`D-05`, `D-06`)** : Validez-vous d’évaluer l’architecture **Monolithe modulaire Python/FastAPI + PostgreSQL + PWA offline-first** (avec comparaison PWA vs Android sur prototype en Phase 2) ?

---

## 10. Contrôle de conformité du fichier (Section 01)
- **Chemin** : `docs/00_cadrage/02_rapport_de_cadrage_section_72.md`
- **Fonction** : Rapport d’étude de cadrage initiale, matrice pondérée MVP (Annexe 1) et fiches sources de données (Annexe 2) répondant intégralement à la Section 72 et à l’Annexe 8.
- **Dépendances** : `AGROSMART_AI_PROMPT_70_PAGES_MINIMUM_VERSION_INTEGRALE.pdf`, `docs/00_cadrage/01_protocole_et_registre.md`.
- **Commande de vérification** : Relecture humaine et validation des décisions D-01 à D-08 par le porteur de projet.

