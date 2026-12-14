# Hypothèses

## Contexte de production et volumétrie

- **Multi-tenant** : l'environnement de production est multi-tenant, un schéma PostgreSQL par client dans une même base. Nous testons avec 1 à 3 tenants (`DB_SCHEMAS=tenant1,tenant2,tenant3`).
- **Volumétrie** : dans chaque schéma, chaque table compte moins de 1 million de lignes. À ce volume, PostgreSQL suffit, à condition d'avoir des index adaptés et un pool de connexions bien réglé ; ni partitionnement ni sharding ne sont nécessaires. Les mesures (`backend/tools/perf_pg.py`) ont été faites avec une marge : 50 000 agents, 500 000 quarts et environ 3 millions d'affectations.
- **Un schéma par tenant** : avec PostgreSQL, l'API sélectionne le schéma de chaque requête à partir du header `X-Tenant-ID`. Les valeurs doivent être configurées dans `DB_SCHEMAS` ou `DB_SCHEMA`; sans header, le défaut est `DB_SCHEMA`, puis le premier `DB_SCHEMAS`, puis `public`.
- **Connexions** : le total `workers × (DB_POOL_SIZE + DB_MAX_OVERFLOW)` de toutes les instances doit rester sous le `max_connections` de PostgreSQL. Au-delà, on ajoute PgBouncer.

## Choix d'architecture

- **Base relationnelle** : agents, qualifications, quarts et affectations sont étroitement liés (clés étrangères, unicité, chevauchement de périodes). Une base relationnelle est donc préférable à un stockage de documents ou clé-valeur.
- **Monolithe modulaire** : une seule application découpée en couches (`routes`, `services`, `repositories`, `models`, `database`, `migrations`). Cela réduit l'effort de développement et d'exploitation, et l'architecture reste simple. Il n'y a ni microservices ni bus de messages : rien dans le volume ni dans l'organisation ne le justifie aujourd'hui. Les couches permettraient d'extraire un module plus tard si nécessaire.
- **Concurrence et atomicité gérées par PostgreSQL** :
  - une réservation est une transaction qui verrouille les lignes du quart et de l'agent (`FOR UPDATE NOWAIT`) ;
  - les règles sont garanties par la base même si on y écrit sans passer par l'API : `CHECK` (jamais plus d'agents que de places), `EXCLUDE USING gist` (pas deux quarts qui se chevauchent pour un agent) et `UNIQUE` (pas deux fois le même agent sur un quart) ;
  - une réservation concurrente reçoit tout de suite un **409**, et c'est au client de réessayer.
- **Le schéma vient des migrations** : il est créé et modifié par des migrations Alembic versionnées (`python -m database.migrate`), jamais au démarrage de l'API. Chaque schéma de tenant a sa propre version.
- **Le stockage JSON sert au développement et aux démonstrations** : il charge tout en mémoire et ne fonctionne qu'avec un seul processus. PostgreSQL est le stockage de production.

# Démarrage de l'application
## Option 1 : aller au site web déployé en ligne
Ouvrir [Evolve sur Render](https://evolve-frontend-stig.onrender.com/). Aucun logiciel ni configuration locale requis. C'est la version hébergée; les données ne sont pas celles de votre ordinateur. Sur le forfait gratuit, le site peut prendre un moment à se réveiller et la base peut expirer.

## Option 2 : tout lancer avec Docker Compose

```bash
cp .env.example .env          # à la racine ; choisir STORAGE=json ou STORAGE=postgres
docker compose up --build
```

- Frontend : http://localhost:8080
- API : http://localhost:5000

## Option 3 : lancer en local

### Backend, stockage JSON

```bash
cd backend
py -0p
py -3.10 -m venv .venv
source .venv/bin/activate       # Windows : .venv\Scripts\activate
pip install -r requirements-dev.txt
cp .env.example .env            # STORAGE=json, DATA_FILE=data.json
python seed.py --file data.seed.json --mode always
python app.py                   # http://localhost:5000
```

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
   python seed.py --file data.seed.json # insertion de données à partir du fichier .json
   python app.py
   ```

### Frontend optionnel

```bash
cd frontend
npm install
npm run dev                     # http://localhost:5173
```
