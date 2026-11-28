# Phase 1.1 — Vision produit, Objectifs mesurables, Personas et Parcours terrain

> **Sections PDF couvertes** : 02 (Identité, vision et objectifs mesurables), 03 (Recherche terrain), 05 (Segmentation et personas), 06 (Parcours producteurs et expérience terrain)  
> **Statut** : Spécification Phase 1 — **Aucun code généré à ce stade**. Les personas et hypothèses terrain sont explicitement marqués `HYPOTHÈSE À VALIDER SUR TERRAIN`.

---

## 1. Identité, Vision, Mission et Proposition de valeur (Section 02)

### 1.1 Identité & Mission initiale (Tchad d’abord)
- **Nom du produit** : **AGROSMART AI**
- **Mission initiale (MVP v1 — Tchad)** : fournir aux producteurs, agents de terrain, agronomes et coopératives au Tchad un outil numérique sobre, utilisable hors ligne et sécurisé pour structurer le suivi des exploitations et parcelles, consigner des observations factuelles (texte + photos contrôlées), consulter une météo sourcée et solliciter un avis agronomique humain de manière traçable.
- **Vision à moyen/long terme** : intégrer progressivement, uniquement après collecte et validation locale rigoureuse, une pré-analyse visuelle prudente par IA (avec abstention) et rendre la plateforme adaptable pays par pays au Cameroun puis dans la zone CEMAC après étude et pilote indépendants.

### 1.2 Proposition de valeur courte par profil d’utilisateur

| Profil | Proposition de valeur (courte, sans promesse marketing non prouvée) | Résultat attendu concret |
| :--- | :--- | :--- |
| **Producteur / Exploitation familiale / Maraîcher** | Garder un historique simple et privé de ses parcelles et interventions même sans réseau, et documenter clairement un problème au champ pour demander un avis fiable. | Retrouver ses dates/opérations passées ; transmettre un constat exploitable plutôt qu’une description orale incomplète. |
| **Agent de terrain** | Organiser ses visites sur les exploitations qui lui sont attribuées, enregistrer des constats hors ligne et escalader les cas douteux vers un agronome. | Réduire les pertes de notes papier ; fiabiliser la remontée d’informations vers les experts. |
| **Agronome** | Recevoir des observations structurées (culture, stade, partie de plante, symptômes, photo nette, historique) et rendre un avis daté, sourcé et séparé du constat initial. | Gagner en clarté sur le contexte avant de formuler des hypothèses ou demander une visite sur place. |
| **Responsable de coopérative** | Disposer d’une vue agrégée des campagnes et alertes des membres ayant explicitement consenti au partage, sans exposer leurs données privées. | Mieux coordonner l’accompagnement collectif et le suivi des agents. |

### 1.3 Objectifs mesurables (séparation stricte : Usage vs Qualité vs Impact agricole)

> **Règle Section 02 & 46** : aucune promesse de hausse de rendement ou de revenu n’est formulée sans protocole d’évaluation scientifique approprié.

| Catégorie | Objectif | Indicateur mesurable | Méthode de collecte | Cible pilote *(hypothèse à ajuster)* |
| :--- | :--- | :--- | :--- | :--- |
| **Usage application** | Adoption des tâches essentielles hors ligne | Part d’utilisateurs pilotes ayant créé ≥ 1 parcelle et ≥ 3 événements/observations sur 4 semaines | Journaux techniques anonymisés (sync) | À fixer dans le protocole pilote (Phase 4) |
| **Utilisabilité UX** | Réalisation autonome des tâches clés | Taux de complétion sans aide directe et temps médian pour saisir une observation hors ligne | Grille de test utilisateur (Annexe 4) | ≥ 80 % de complétion sur tâches clés (`HYPOTHÈSE`) |
| **Fiabilité technique** | Zéro perte de données hors ligne | Taux de synchronisation réussie sans perte ni doublon après coupure réseau | Tests automatisés (Annexe 6) + logs sync | 100 % en pré-production ; ≥ 99 % en pilote |
| **Sécurité agronomique** | Compréhension de la limite « Constat ≠ Diagnostic » | Part d’utilisateurs pilotes sachant expliquer qu’une observation/pré-analyse ne remplace pas un agronome | Questionnaire post-test / post-formation | ≥ 90 % (`HYPOTHÈSE`) |
| **Impact agricole** *(séparé)* | Utilité perçue dans la prise de décision | Part d’observations escaladées ayant reçu un avis humain documenté dans un délai défini | Suivi des dossiers d’escalade + entretiens fin de campagne | Mesure descriptive uniquement en v1 (pas d’attribution rendement) |

### 1.4 Théorie du changement (avec hypothèses et conditions externes)

```text
[Intrants]
Application sobre hors ligne + Formation courte + Réseau d’agents/agronomes locaux + Sources météo vérifiées
    │
    ▼  (Hypothèse A : les utilisateurs disposent d’un smartphone compatible ou d’un agent équipé)
[Activités]
Enregistrement régulier des parcelles/opérations + Constats structurés avec photos + Consultation météo sourcée
    │
    ▼  (Hypothèse B : les informations sont comprises, fiables et les producteurs font confiance à la confidentialité)
[Effets intermédiaires]
Meilleure mémoire de campagne + Constats plus précis transmis aux agents/agronomes + Prévention des erreurs d’interprétation
    │
    ▼  (Conditions externes critiques : disponibilité réelle d’agronomes, accès à l’eau/intrants, stabilité climatique, marchés)
[Impact visé à long terme]
Décisions culturales mieux informées et plus prudentes (à évaluer rigoureusement sur plusieurs campagnes, sans garantie automatique)
```

---

## 2. Segmentation des utilisateurs, Rôles économiques et Personas (Section 05)

### 2.1 Distinction Utilisateur / Bénéficiaire / Prescripteur / Payeur

| Rôle dans l’écosystème | Acteurs possibles au Tchad *(à confirmer sur le terrain)* |
| :--- | :--- |
| **Utilisateur direct** | Producteur/maraîcher (si smartphone), agent de terrain, agronome, responsable de coopérative |
| **Bénéficiaire final** | Exploitation familiale / producteur (même lorsqu’il n’a pas de smartphone et passe par un agent) |
| **Prescripteur** | Coopératives, services de vulgarisation (ex. réseau ANADER — piste non contactée), ONG, projets agricoles |
| **Payeur potentiel** | Coopératives, ONG, institutions, programmes de développement, services premium/formation *(à tester en Phase 5 — Section 42)* |

### 2.2 Fiches Personas provisoires (`HYPOTHÈSES À VALIDER PAR ENTRETIENS TERRAIN`)

> **Avertissement Section 05** : les profils ci-dessous sont des **hypothèses de conception** destinées à structurer les entretiens terrain. Ils ne doivent pas être traités comme des faits établis tant qu’ils n’ont pas été confrontés à plusieurs personnes réelles au Tchad.

#### Persona P1 — Producteur / Maraîcher (exploitation familiale) — `HYPOTHÈSE`
- **Objectifs** : suivre ses semis, arrosages et dépenses/intrants sans tout garder de tête ; comprendre quand un problème apparaît sur ses plants ; protéger ses informations.
- **Tâches principales** : créer 1 à 4 parcelles, noter un semis/arrosage/récolte, prendre une photo d’une feuille ou d’un plant anormal, vérifier la pluie prévue.
- **Contraintes** : smartphone Android d’entrée de gamme (stockage et RAM limités), soleil fort sur l’écran, mains poussiéreuses, connexion mobile intermittente et coûteuse, temps limité au champ ; **ne pas supposer une lecture aisée de longs textes ni l’habitude des cartes SIG**.
- **Solutions actuelles probables** : mémoire orale, cahier papier, appels téléphoniques ou photos envoyées sur WhatsApp à un proche/agent (`À CONFIRMER`).
- **Obstacles à l’adoption** : peur du coût internet, méfiance vis-à-vis du partage de la localisation/surface, formulaires trop longs.

#### Persona P2 — Agent de terrain / Animateur coopératif — `HYPOTHÈSE`
- **Objectifs** : suivre efficacement un portefeuille d’exploitations attribuées, enregistrer des constats fiables hors ligne lors de ses tournées, obtenir rapidement l’avis d’un agronome sur les cas complexes.
- **Tâches principales** : saisir des événements/observations pour des producteurs attribués (avec leur consentement), suivre sa file de synchronisation au retour en zone couverte, consulter les réponses des agronomes.
- **Contraintes** : déplacements en zones blanches (sans réseau pendant des heures ou jours), batterie limitée, besoin de distinguer clairement à quelle exploitation appartient chaque note.

#### Persona P3 — Agronome conseil / Référent technique — `HYPOTHÈSE`
- **Objectifs** : examiner les observations escaladées avec assez de contexte (culture, stade, photo exploitable, historique), éviter tout conseil dangereux si le contexte manque, valider les fiches culturales locales.
- **Tâches principales** : filtrer la file d’observations soumises, demander un complément d’information si la photo est insuffisante, publier un avis structuré (hypothèses + précautions + limites) ou recommander une visite physique.
- **Contraintes** : temps contraint, responsabilité professionnelle (refuse d’être associé à des conseils non vérifiés).

#### Persona P4 — Responsable de coopérative — `HYPOTHÈSE`
- **Objectifs** : inviter des membres et agents, suivre l’activité globale de la campagne (agrégats), gérer les entrées/sorties de membres proprement.
- **Contraintes** : doit respecter la vie privée des membres ; ne doit voir que ce qui est explicitement consenti.

### 2.3 Guide d’entretien terrain minimal (pour valider P1–P4 avant le pilote — Sections 03 & 05)
1. Quelles cultures et variétés pratiquez-vous cette saison, et à quelles dates réelles ?
2. Quels sont les 3 problèmes les plus fréquents ou les plus coûteux rencontrés sur vos parcelles ?
3. Quel téléphone utilisez-vous (modèle, Android, stockage libre) et quand avez-vous du réseau/de l’électricité ?
4. Comment notez-vous actuellement vos activités agricoles et à qui demandez-vous conseil en cas de problème ?
5. En quelle langue êtes-vous le plus à l’aise pour lire des instructions courtes ?
6. Quelles informations accepteriez-vous — ou refuseriez-vous — de partager avec un agent ou une coopérative (surface, localisation GPS, photos, récolte) ?

---

## 3. Parcours producteurs et expérience terrain (Section 06)

### 3.1 Parcours 1 : Première inscription et consentement explicite
1. L’utilisateur ouvre l’application (`SCR-02`) → choix de langue initial (`Français simple`).
2. Création de compte minimale : nom/prénom ou pseudonyme, moyen de contact (téléphone ou email), mot de passe sécurisé, rôle demandé (`Producteur` par défaut ; les rôles `Agent`/`Agronome` nécessitent validation administrative).
3. **Écran de consentement granulaire** (cases séparées, non pré-cochées pour les usages optionnels) :
   - Obligatoire : Conditions d’utilisation & Politique de confidentialité résumée en langage clair.
   - Optionnel : Autorisation d’enregistrement de photos d’observations.
   - Optionnel : Autorisation de localisation approximative ou GPS sur une parcelle.
   - Optionnel : Partage avec une coopérative / un agent nommément identifié.
4. Confirmation horodatée stockée en base (`consent_records`) + accès immédiat à l’accueil (`SCR-01`).

### 3.2 Parcours 2 : Création d’une exploitation puis d’une parcelle (sans GPS obligatoire)
1. Depuis `SCR-01` → bouton principal « Nouvelle exploitation » (`SCR-03`) : nom, localité/zone administrative (liste Tchad configurable), sauvegarde possible hors ligne.
2. Ajout d’une parcelle dans l’exploitation : nom (ex. *Parcelle Sud*), code court généré automatiquement, superficie + unité (`ha`, `m²`, ou unité locale documentée), mode de localisation :
   - **Par défaut** : aucune coordonnée GPS (localité/repère texte facultatif).
   - **Facultatif** : point approximatif ou GPS avec explication claire du bénéfice (météo locale) et de la confidentialité.
3. Validation → la parcelle apparaît immédiatement avec son badge de synchronisation (`Enregistré sur ce téléphone` puis `Synchronisé`).

### 3.3 Parcours 3 : Démarrer une campagne et enregistrer un semis / événement
1. Depuis la fiche parcelle (`SCR-04`) → « Nouvelle campagne » : choix culture (liste Tchad configurable + option « Autre »), variété (facultative), date de début (`exacte`, `approximative` — ex. *mi-juin* — ou `inconnue`).
2. Ajout rapide d’un événement (`SCR-05`) : choix par grands boutons icône + texte (`Semis`, `Désherbage`, `Irrigation`, `Apport d’intrant`, `Visite`, `Intervention`, `Récolte`), date (pré-remplie à aujourd’hui, modifiable), champs courts adaptés au type, note facultative.
3. Enregistrement en ≤ 30 secondes en mode hors ligne ; toute modification ultérieure crée une trace dans l’historique sans écraser l’original.

### 3.4 Parcours 4 : Enregistrer une observation & prendre une photo guidée
1. Depuis une parcelle/campagne → « Signaler une observation » (`SCR-06`).
2. Bandeau permanent en haut : **« Vous enregistrez un constat. Ce formulaire n’est pas un diagnostic automatique. »**
3. Sélection guidée : partie de plante (`Feuille`, `Tige`, `Fruit/Épi`, `Racine`, `Plante entière`, `Sol/Eau`), symptômes visuels simples (choix multiples + texte libre), étendue (`Quelques plants`, `Une zone`, `Toute la parcelle`), durée et évolution (`Stable`, `S’aggrave`, `S’améliore`). *Aucune obligation de choisir une maladie.*
4. Prise de photo (facultative) avec **conseils visuels simples avant déclenchement** :
   - « Évitez le contre-jour (soleil dans le dos) », « Approchez-vous pour bien voir le symptôme », « Tenez le téléphone stable ».
   - Vérification locale basique : format valide, poids compressé, netteté/taille minimale (si photo trop floue ou sombre → message bienveillant proposant de reprendre ou de continuer sans photo).
   - Suppression automatique des métadonnées EXIF GPS avant envoi serveur.
5. Option explicite : « Garder privé » ou « Demander l’avis d’un agent / agronome » (uniquement si un référent est rattaché).

### 3.5 Parcours 5 : Fonctionnement hors ligne et retour à la connexion
1. Indicateur discret mais permanent en haut d’écran : `Hors ligne — vos saisies sont enregistrées sur le téléphone` (ou `En ligne`).
2. Chaque action créée hors ligne reçoit un **UUID local** et entre dans la file (`SCR-09`) avec le statut `En attente`.
3. Au retour du réseau : synchronisation automatique des données texte légères ; pour les photos, option « Envoyer maintenant » ou « Uniquement en Wi-Fi / réseau correct » afin de ménager le forfait mobile.
4. En cas de modification concurrente (ex. agent et producteur ont modifié la même parcelle hors ligne) : **jamais d’écrasement silencieux** → état `Conflit à vérifier` dans `SCR-09` montrant les deux versions côte à côte pour arbitrage.

---

## 4. Questions de contrôle (Sections 02, 03, 05, 06)
1. **Preuve contexte Tchad** : Les parcours intègrent explicitement le mode hors ligne, la faible bande passante, les appareils modestes, le GPS facultatif et l’absence de présupposé de maîtrise des cartes ou de longs textes, conformément au cahier des charges Tchad.
2. **Données/compétences manquantes** : Validation des personas P1–P4 par entretiens réels (minimum 10–15 personnes dans la zone pilote) et validation du glossaire de symptômes par un agronome tchadien.
3. **Cas d’échec & limites** : Utilisateur confondant saisie d’observation et diagnostic garanti ; abandon si le formulaire est trop long ; confusion sur l’état synchronisé. Limites affichées en permanence sur `SCR-06`, `SCR-07` et `SCR-09`.
4. **Vérification objective** : Tests utilisateurs sur maquettes cliquables puis sur prototype en conditions dégradées selon la grille de l’Annexe 4 (temps, erreurs, compréhension).

---

## 5. Contrôle de conformité du fichier (Section 01)
- **Chemin** : `docs/01_specification/01_vision_personas_et_parcours.md`
- **Fonction** : Vision produit, objectifs mesurables, théorie du changement, personas hypothétiques, guide d’entretien terrain et 5 parcours utilisateurs terrain (Sections 02, 03, 05, 06).
- **Dépendances** : `docs/00_cadrage/01_protocole_et_registre.md`, `docs/00_cadrage/02_rapport_de_cadrage_section_72.md`.
- **Commande de vérification** : Relecture humaine + vérification de cohérence des IDs dans `docs/01_specification/04_modeles_fiches_et_tracabilite.md`.

