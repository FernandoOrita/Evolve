# Evolve

API de planification d'agents de sécurité (Flask), avec une page React de démonstration.
Deux stockages, choisis par la variable `STORAGE` : un fichier JSON (`json`, par défaut) ou PostgreSQL (`postgres`).

## Prérequis

- Python 3.10 ou plus récent
- Node.js 20 ou plus récent (frontend)
- Docker et Docker Compose (pour PostgreSQL, ou pour tout lancer en conteneurs)

## Option 1 : tout lancer avec Docker Compose

```bash
cp .env.example .env          # à la racine ; choisir STORAGE=json ou STORAGE=postgres
docker compose up --build
```

- Frontend : http://localhost:8080
- API : http://localhost:5000

Au démarrage, le conteneur du backend applique les migrations (PostgreSQL seulement),
charge `backend/data.seed.json` si le stockage est vide, puis démarre gunicorn.
Avec `STORAGE=postgres`, le conteneur PostgreSQL démarre aussi (port 5433 sur ta machine).

Pour repartir de zéro : `docker compose down -v`.

## Option 2 : lancer en local

### Backend, stockage JSON

```bash
cd backend
python -m venv .venv
source .venv/bin/activate       # Windows : .venv\Scripts\activate
pip install -r requirements-dev.txt
cp .env.example .env            # STORAGE=json, DATA_FILE=data.json
python app.py                   # http://localhost:5000
```

`data.json` est lu et écrit directement. Pour revenir aux données de départ :
`python seed.py --file data.seed.json --mode always`.

### Backend, stockage PostgreSQL

1. Démarrer une base, par exemple celle de Docker Compose (à la racine) :
   ```bash
   docker compose --profile postgres up -d postgres
   ```
2. Dans `backend/.env` : `STORAGE=postgres` et les variables `POSTGRES_*`
   (avec la base de Docker Compose : `POSTGRES_PORT=5433`, utilisateur, mot de passe et base `evolve`).
3. Créer le schéma, charger les données, démarrer l'API :
   ```bash
   cd backend
   python -m database.migrate      # migrations Alembic (équivaut à : alembic upgrade head)
   python seed.py --file data.seed.json
   python app.py
   ```

L'API ne crée pas le schéma elle-même : sans migrations, elle refuse de démarrer et indique la commande à lancer.

### Frontend

```bash
cd frontend
npm install
npm run dev                     # http://localhost:5173
```

Vite relaie les appels `/api` vers le backend sur le port 5000
(variable `API_PROXY_TARGET` pour viser un autre backend).

## Endpoints

| Méthode | Route | Réponse |
|---|---|---|
| GET | `/api/shifts/{shiftId}/available-agents?limit=100&cursor=…` | Agents disponibles, triés par id ; page suivante dans l'en-tête `X-Next-Cursor` |
| POST | `/api/shifts/{shiftId}/assignments` avec `{"agentId": "agt_3"}` | 201 et l'affectation créée ; 400, 404, 409 ou 422 sinon |
| GET | `/api/storage` | Stockage utilisé (affiché par le frontend) |

```bash
curl -s http://localhost:5000/api/shifts/shf_1/available-agents
curl -s -X POST -H "Content-Type: application/json" -d '{"agentId":"agt_3"}' \
     http://localhost:5000/api/shifts/shf_1/assignments
```

## Tests

```bash
cd backend
python -m pytest
```

Les tests PostgreSQL sont ignorés tant que `TEST_POSTGRES_URL` n'est pas défini.
Pour les lancer, créer une base de test séparée (elle est vidée par les tests) :

```bash
docker compose exec postgres psql -U evolve -d evolve -c "CREATE DATABASE evolve_test"
# puis, dans backend/.env :
# TEST_POSTGRES_URL=postgresql+psycopg://evolve:evolve@localhost:5433/evolve_test
```

## Migrations

```bash
cd backend
alembic current                 # version appliquée
alembic history                 # liste des migrations
alembic upgrade head            # appliquer
alembic downgrade -1            # annuler la dernière
alembic revision -m "..."       # nouvelle migration dans migrations/versions/
```

## Structure du backend

```
backend/
  app.py           création de l'application Flask
  routes/          HTTP : lecture de la requête, codes de statut
  services/        cas d'usage : validation, orchestration
  repositories/    lecture et écriture : JSON ou PostgreSQL
  models/          domaine : agents, quarts, affectations, règles de disponibilité
  database/        connexion, fichier JSON, exécution des migrations
  migrations/      migrations Alembic du schéma PostgreSQL
  seed.py          import d'un fichier JSON dans le stockage choisi
  tools/perf_pg.py mesure des performances sur un gros volume PostgreSQL
```
