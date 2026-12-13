# Evolve

| Dossier | Contenu |
|---|---|
| [backend/](backend/) | API Flask (Python) : agents disponibles par quart, réservation. Voir [backend/README.md](backend/README.md) |
| [frontend/](frontend/) | React + Vite : page de scénarios de test qui appelle l'API, servie par nginx en Docker |

Guide court pour les trois façons de démarrer : [GUIDE_DEMARRAGE.md](GUIDE_DEMARRAGE.md).

## Tout lancer avec Docker

```powershell
cd C:\dev\modernisation\Evolve
Copy-Item .env.example .env      # une seule fois, puis modifier .env au besoin
docker compose up --build        # ajouter -d pour rendre la main
```

- Interface : http://localhost:8080. L'en-tête affiche le stockage utilisé (fichier JSON ou base).
- API : http://localhost:5000/api/storage

Arrêter : `docker compose down`. Pour effacer aussi les données (volumes) : `docker compose down -v`.

## CI/CD sur Render

Le fichier [render.yaml](render.yaml) décrit la base PostgreSQL et les deux services Docker. Pour les créer, pousse ce dépôt sur GitHub, puis choisis **New → Blueprint** dans Render et connecte le dépôt. La base et les services sont configurés dans la région Ohio. Le frontend utilise l'URL publique HTTPS du backend, référencée par Render; c'est nécessaire avec le plan gratuit, qui ne reçoit pas les connexions du réseau privé Render.

Le workflow [ci.yml](.github/workflows/ci.yml) lance les tests backend (avec un PostgreSQL de test), le lint et le build frontend sur les push et pull requests vers `master`. Render utilise `autoDeployTrigger: checksPass` : il ne déploie qu'après la réussite des vérifications GitHub.

Le Blueprint utilise les plans gratuits pour une démo. Les services web peuvent s'endormir après inactivité et la base PostgreSQL gratuite expire après 30 jours; ce n'est pas adapté aux données à conserver. Les identifiants sont fournis par Render via `DATABASE_URL`, jamais par le `.env` local.

### Choisir le stockage : `STORAGE` dans `.env`

| `STORAGE` | Où sont les données | Conteneur démarré |
|---|---|---|
| `json` (défaut) | fichier `/data/data.json` (volume `backend-data`) | aucun |
| `postgres` | PostgreSQL 17 | `postgres` (port 5433 sur ta machine) |

`COMPOSE_PROFILES=${STORAGE}` (dans `.env`) démarre le conteneur PostgreSQL seulement si `STORAGE=postgres`.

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

## Hypothèses

- **Expiration** : une qualification est valide si `expiresOn` est le jour du **début** du quart ou après (date UTC, incluse), comme le dit l'énoncé. Un quart de nuit qui commence le 15 accepte une licence qui expire le 15, même s'il se termine le 16.
- **Chevauchement** : intervalles `[début, fin)`. Deux quarts qui se touchent seulement (l'un finit quand l'autre commence) ne se chevauchent pas. Les quarts de nuit sont gérés par les dates complètes, jamais par les heures seules.
- **Ordre des refus au POST** : 404 (quart ou agent inconnu), puis 409 (quart complet), puis 422 (agent non disponible). Un corps sans `agentId` texte → 400.
- **Pagination du GET** (ajoutée à l'itération 3) : au plus 100 agents par défaut. Sur les données de l'énoncé, la réponse est identique.
- **Ids** : les nouvelles affectations continuent la numérotation `asg_N` du fichier.

## Production : volume, performance et atomicité

**PostgreSQL (`STORAGE=postgres`) est le stockage de production** ([Storage/postgres_storage.py](backend/Storage/postgres_storage.py)). Les endpoints ne chargent jamais tout le planning : chaque appel fait une ou quelques requêtes indexées.
- **GET available-agents :** une seule requête.
  - Qualifications via l'index `qualifications (code, agent_id) INCLUDE (expires_on)`, parcouru dans l'ordre des id : la requête s'arrête dès que la page est pleine.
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

**Le stockage JSON** (itérations 1 et 2) charge tout en mémoire : développement et démos. Son atomicité repose sur un verrou du processus pris sans attente, donc une réservation concurrente échoue en 409, et il tourne avec un seul worker.

## Lancer sans Docker (deux terminaux)

```powershell
# Terminal 1 : API sur http://localhost:5000 (stockage : STORAGE dans backend/.env, json par défaut)
cd C:\dev\modernisation\Evolve\backend
python app.py

# Terminal 2 : interface sur http://localhost:5173
cd C:\dev\modernisation\Evolve\frontend
npm run dev
```

En mode `json`, rien d'autre n'est à installer. Pour PostgreSQL, il faut `pip install -r requirements.txt`, puis `python seed.py --file data.seed.json` pour la remplir.

## Tests

```powershell
cd C:\dev\modernisation\Evolve\backend
python -m pytest -v                       # JSON ; PostgreSQL aussi si TEST_POSTGRES_URL est défini
```

Les tests de contrat de stockage tournent aussi sur PostgreSQL si `TEST_POSTGRES_URL` est défini (terminal ou `backend/.env`). **Attention : ils effacent les données de la base visée** : utiliser une base de test.
```powershell
docker compose --profile postgres up -d --wait postgres
docker compose exec postgres psql -U evolve -d evolve -c "CREATE DATABASE evolve_test"    # une seule fois
$env:TEST_POSTGRES_URL = "postgresql+psycopg://evolve:evolve@localhost:5433/evolve_test"
cd backend; python -m pytest -v -m db
```

`tests/storage/test_concurrency.py` lance 20 réservations au même instant (barrière de threads) et vérifie qu'on ne dépasse jamais le nombre de places :
```powershell
python -m pytest -v tests/storage/test_concurrency.py
```
