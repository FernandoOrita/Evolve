# Evolve

| Dossier | Contenu |
|---|---|
| [backend/](backend/) | API Flask (Python) : agents disponibles par quart, réservation. Voir [backend/README.md](backend/README.md) |
| [frontend/](frontend/) | React + Vite : page de scénarios de test qui appelle l'API, servie par nginx en Docker |

## Tout lancer avec Docker

```powershell
cd C:\dev\modernisation\Evolve
Copy-Item .env.example .env      # une seule fois, puis modifier .env au besoin
docker compose up --build        # ajouter -d pour rendre la main
```

- Interface : http://localhost:8080. L'en-tête affiche le stockage utilisé (fichier JSON ou base).
- API : http://localhost:5000/api/storage

Arrêter : `docker compose down`. Pour effacer aussi les données (volumes) : `docker compose down -v`.

### Choisir le stockage : `STORAGE` dans `.env`

| `STORAGE` | Où sont les données | Conteneur démarré |
|---|---|---|
| `json` (défaut) | fichier `/data/data.json` (volume `backend-data`) | aucun |
| `sqlite` | fichier `/data/evolve.db` (volume `backend-data`) | aucun |
| `postgres` | PostgreSQL 17 | `postgres` (port 5433 sur ta machine) |
| `mysql` | MySQL 8.4 | `mysql` (port 3306) |
| `mongodb` | MongoDB 8 | `mongodb` (port 27017) |
| `dynamodb` | DynamoDB Local | `dynamodb` (port 8000) |

`COMPOSE_PROFILES=${STORAGE}` (dans `.env`) démarre seulement la base choisie.

Pour changer de stockage sans modifier `.env` :
```powershell
$env:STORAGE = "postgres"; $env:COMPOSE_PROFILES = "postgres"
docker compose up --build -d
```

### Initialiser avec le JSON de ton choix

| Variable | Rôle |
|---|---|
| `SEED_FILE` | fichier JSON sur ta machine (même format que `data.json`). Défaut : `./backend/data.seed.json` |
| `SEED_MODE=if-empty` | importe seulement si le stockage est vide : les réservations sont gardées d'un démarrage à l'autre |
| `SEED_MODE=always` | réimporte à chaque démarrage : repart de zéro |
| `SEED_MODE=never` | n'importe jamais |

Repartir des données d'origine sans tout effacer :
```powershell
$env:SEED_MODE = "always"; docker compose up -d --force-recreate backend
```

## Production : volume, performance et atomicité

**PostgreSQL (`STORAGE=postgres`) est le stockage de production** ([Storage/postgres_storage.py](backend/Storage/postgres_storage.py)). Les endpoints ne chargent jamais tout le planning : chaque appel fait une ou quelques requêtes indexées.
- **GET available-agents :** une seule requête.
  - Qualifications via l'index `qualifications (code, expires_on, agent_id)`.
  - Chevauchement via l'index GiST `assignments (agent_id, period)`, où `period` est une copie de la plage horaire du quart.
- **Pagination :** au plus `limit` agents (défaut 100, max 1000), triés par id. S'il y a une suite, les en-têtes `X-Next-Cursor` et `Link: <…>; rel="next"` sont présents. La page suivante s'obtient avec `?cursor=<X-Next-Cursor>`.
- **Plusieurs workers :** gunicorn en lance plusieurs ([gunicorn.conf.py](backend/gunicorn.conf.py)), puisque l'atomicité est garantie par la base.

**Atomicité d'une réservation**, en une transaction :
1. `SELECT … FROM shifts WHERE id = :shift FOR UPDATE NOWAIT` : verrou de la ligne du quart. Si une autre réservation le tient, **échec immédiat en 409**, sans attente.
2. `SELECT … FROM agents WHERE id = :agent FOR UPDATE NOWAIT` : même chose pour l'agent, ce qui couvre deux quarts qui se chevauchent réservés en même temps.
3. Vérifications : places → 409, qualifications ou chevauchement → 422.
4. `UPDATE shifts SET assigned_count = assigned_count + 1 WHERE … AND assigned_count < headcount` : écriture conditionnelle.
5. `INSERT INTO assignments … RETURNING id`, où l'id vient d'une séquence.

**Filets de sécurité dans le schéma** (ils tiennent même pour une écriture faite hors de l'API) :
- `CHECK (assigned_count <= headcount)` ;
- `EXCLUDE USING gist (agent_id WITH =, period WITH &&)` : pas de chevauchement pour un agent ;
- `UNIQUE (shift_id, agent_id)`.

Les réservations sur d'autres quarts et d'autres agents passent en parallèle. Le compromis : deux requêtes simultanées sur le même quart reçoivent un 409 même s'il reste deux places. Le client réessaie.

**Les autres stockages** (JSON, SQLite, MySQL, MongoDB, DynamoDB) chargent tout en mémoire et sont réservés au développement et aux démos. Leur atomicité repose sur un verrou du processus pris sans attente, donc une réservation concurrente échoue en 409, et ils tournent avec un seul worker.

## Lancer sans Docker (deux terminaux)

```powershell
# Terminal 1 : API sur http://localhost:5000 (stockage : STORAGE dans backend/.env, json par défaut)
cd C:\dev\modernisation\Evolve\backend
python app.py

# Terminal 2 : interface sur http://localhost:5173
cd C:\dev\modernisation\Evolve\frontend
npm run dev
```

En mode `json`, rien d'autre n'est à installer. Pour une base, il faut `pip install -r requirements.txt`, puis `python seed.py --file data.seed.json` pour la remplir.

## Tests

```powershell
cd C:\dev\modernisation\Evolve\backend
python -m pytest -v                       # JSON + SQLite (SQLite demande sqlalchemy)
```

Les tests de contrat de stockage tournent aussi sur les vraies bases si les variables `TEST_*` sont définies. **Attention : ils effacent les données de la base visée.**
```powershell
docker compose --profile postgres --profile mysql --profile mongodb --profile dynamodb up -d --wait postgres mysql mongodb dynamodb
$env:TEST_POSTGRES_URL = "postgresql+psycopg://evolve:evolve@localhost:5433/evolve"
$env:TEST_MYSQL_URL = "mysql+pymysql://evolve:evolve@localhost:3306/evolve"
$env:TEST_MONGO_URL = "mongodb://localhost:27017"
$env:TEST_DYNAMODB_ENDPOINT = "http://localhost:8000"
cd backend; python -m pytest -v -m db
```

`tests/storage/test_concurrency.py` lance 20 réservations au même instant (barrière de threads) et vérifie qu'on ne dépasse jamais le nombre de places :
```powershell
python -m pytest -v tests/storage/test_concurrency.py
```
