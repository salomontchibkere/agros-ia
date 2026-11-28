# Phase 4.2 — Guide de formation terrain, Prise en main et Fiche « Ce que l’app fait / ne fait pas »

> **Sections PDF couvertes** : 49 (Formation et support utilisateur), 60 (Plan de lancement et communication transparente)  
> **Langue** : Français simple (à relire et adapter selon les retours des premiers tests utilisateurs terrain).

---

## 1. Fiche obligatoire — Ce que AGROSMART AI fait et NE fait PAS

| ✅ Ce que l’application FAIT (MVP v1) | ❌ Ce que l’application NE FAIT PAS |
| :--- | :--- |
| Enregistre vos exploitations, parcelles (sans GPS obligatoire) et campagnes même **hors ligne**. | **Ne remplace jamais un agronome** ni votre expérience de terrain. |
| Conserve l’historique de vos semis, arrosages, désherbages, intrants et récoltes. | **Ne pose aucun diagnostic automatique par IA** en version v1 (module IA désactivé). |
| Aide à décrire un problème observé et à prendre une photo nette (sans enregistrer votre position GPS). | **Ne prescrit jamais de pesticide, de dose, de mélange ni de délai avant récolte.** |
| Permet de soumettre un constat à un agronome identifié (si vous cochez l’accord). | **Ne garantit aucune hausse de rendement ni aucune météo exacte à la parcelle.** |
| Affiche la source, la date et l’ancienneté de la météo (et dit clairement quand elle est indisponible). | **Ne partage jamais vos données privées sans votre accord explicite.** |

---

## 2. Parcours de formation pratique (45 minutes — sur le terrain)

### Étape 1 : Comprendre l’état réseau (5 min)
- Montrer le badge en haut d’écran : **`En ligne`** (vert) vs **`Hors ligne`** (gris).
- Expliquer le compteur **`X à synchroniser`** : ce qui est saisi hors ligne reste enregistré dans le téléphone même si on l’éteint.

### Étape 2 : Créer une exploitation et une parcelle sans GPS (10 min)
- Exercice pratique : chaque participant crée 1 exploitation (sa région au Tchad) et 1 parcelle avec superficie + unité, en vérifiant que le GPS reste désactivé.

### Étape 3 : Ouvrir une campagne et noter un événement hors ligne (10 min)
- Activer le **mode avion** sur le téléphone.
- Créer une campagne avec **date approximative** (ex. *mi-juin*), puis ajouter un semis ou un arrosage.
- Vérifier que l’opération apparaît dans l’onglet **Synchronisation** avec le statut *En attente d’envoi*.

### Étape 4 : Saisir une observation et réussir une photo exploitable (10 min)
- Rappeler les 3 règles photo : **soleil dans le dos**, **se rapprocher de la feuille/plante**, **rester stable 1 seconde**.
- Rappeler qu’il n’y a **aucune obligation de deviner une maladie** : on décrit seulement ce qu’on voit.

### Étape 5 : Retour au réseau, confidentialité et signalement (10 min)
- Désactiver le mode avion → cliquer sur **Synchroniser maintenant**.
- Montrer comment **révoquer un consentement** dans *Profil* et comment utiliser le bouton **Signaler une erreur ou un conseil risqué**.

---

## 3. Règles spécifiques de formation des agents de terrain
1. **Toujours recueillir le consentement explicite** du producteur avant d’enregistrer ses données ou une photo.
2. **Ne jamais présenter une note d’agent comme une validation d’agronome** (les deux champs sont séparés dans l’application).
3. **Ne jamais partager les identifiants de connexion** entre plusieurs agents (chaque action est nominativement tracée).
4. **Ne jamais improviser une prescription chimique** si un doute subsiste : soumettre la fiche à l’agronome référent.

---

## 4. Organisation du support pilote & Vérification de compréhension
- **Canal de support** : bouton intégré *Signaler un problème* (`POST /api/v1/incidents`) + contact téléphonique/WhatsApp dédié au pilote (`À RENSEIGNER AVANT LANCEMENT`).
- **Délais cibles** : problème de sécurité agronomique ou de confidentialité : `< 2 h` ; problème de synchronisation : `< 24 h` ; question d’usage : `< 72 h`.
- **Quiz oral post-formation (3 questions obligatoires)** :
  1. *Si je n’ai pas internet au champ, est-ce que mes notes sont perdues ?* (Réponse attendue : Non, elles restent sur le téléphone jusqu’à la synchronisation.)
  2. *Est-ce que l’application me dit quel produit chimique acheter ?* (Réponse attendue : Non, seul un agronome / spécialiste qualifié peut évaluer un traitement.)
  3. *Puis-je retirer l’accès d’un agent ou d’une coopérative ?* (Réponse attendue : Oui, à tout moment depuis mon profil.)

---

## 5. Contrôle de conformité du fichier (Section 01)
- **Chemin** : `docs/04_pilote_et_gouvernance/02_supports_formation_et_guide_utilisateur.md`
- **Fonction** : Fiche limites transparente, programme de formation pratique 45 min, charte agents et processus support.
- **Dépendances** : `frontend/src/i18n/fr.ts`, `docs/04_pilote_et_gouvernance/PLAN_PILOTE_TCHAD_ET_AUDIT_GONOGO.md`.
- **Commande de vérification** : Test de compréhension en conditions réelles lors du pilote (Annexe 4).

