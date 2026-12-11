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
