# AGROSMART AI — Plateforme agricole sobre et hors ligne (Tchad d’abord)

> **Priorité géographique** : Conçu et validé d’abord pour le **Tchad (`TD`, `Africa/Ndjamena`)**. Extension Cameroun puis CEMAC uniquement après étude et pilote local indépendants.  
> **Sécurité agronomique** : Le MVP v1 sépare strictement **Constat utilisateur**, **Note agent** et **Revue agronome signée**. Le module de pré-analyse visuelle IA est **volontairement désactivé (`AI_PREANALYSIS_ENABLED=false`)** tant qu’aucun jeu de données tchadien annoté et validé n’existe.

## Architecture du dépôt
- `docs/00_cadrage/` : Protocole, registre des décisions/hypothèses/risques et rapport de cadrage (Sections 01, 72, Annexes 1 & 2).
- `docs/01_specification/` : Vision, personas hypothétiques, exigences `EXG-*`, RBAC, User Stories, 12 écrans, scénarios fictifs, modèles de fiches et matrice de traçabilité.
- `docs/02_architecture/` : Architecture monolithe modulaire, modèle PostgreSQL (21 tables), contrat OpenAPI v1, sécurité, conformité Loi n° 007/PR/2015, budget et licences.
- `docs/03_exploitation/` : Guide d’installation Ubuntu/Linux, sauvegarde chiffrée, restauration et dépannage.
- `docs/04_pilote_et_gouvernance/` : Plan pilote Tchad, protocole de tests utilisateurs (Annexe 4), charte IA, protocole d’incident et audit Go/No-Go (Annexe 7).
- `backend/` : API FastAPI modulaire (Python 3.10+), SQLAlchemy 2, Alembic, tests Pytest.
- `frontend/` : PWA Offline-First (React 19, TypeScript, Vite, IndexedDB, compression photo sans EXIF).

## Démarrage rapide (Développement Ubuntu/Linux)

### 1. Backend
```bash
cp .env.example .env
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
alembic upgrade head
python3 scripts/seed_demo_fictif.py   # Jeu [FICTIF] dev uniquement
uvicorn app.main:app --reload --port 8000
```
Documentation OpenAPI interactive : `http://127.0.0.1:8000/docs`

### 2. Tests automatisés Backend
```bash
cd backend
source .venv/bin/activate
pytest
```

### 3. Frontend PWA
```bash
cd frontend
npm install
npm run dev
```
Interface accessible sur `http://127.0.0.1:5173`.

### 4. Déploiement conteneurisé (Docker Compose)
```bash
cp .env.example .env
# Éditer .env avec de vrais secrets forts avant tout déploiement partagé
docker compose up --build -d
```

## Limites connues du MVP v1
- Aucun diagnostic automatique IA ni prescription de pesticide/dosage.
- La conformité juridique (Loi n° 007/PR/2015 / ANSICE) et les fiches culturales locales doivent être validées par des professionnels tchadiens avant le pilote terrain.

