# Démarrer Evolve

## 1. Utiliser le site déployé

Ouvrir [Evolve sur Render](https://evolve-frontend-stig.onrender.com/). Aucun logiciel ni configuration locale requis. C'est la version hébergée; les données ne sont pas celles de votre ordinateur. Sur le forfait gratuit, le site peut prendre un moment à se réveiller et la base peut expirer.

## 2. Tout lancer avec Docker Compose

**À installer :** [Docker Desktop](https://www.docker.com/products/docker-desktop/) (Docker Compose est inclus).

Dans PowerShell, à la racine du projet :

```powershell
Copy-Item .env.example .env
```

Dans `.env`, choisir `STORAGE=postgres` pour PostgreSQL, ou garder `STORAGE=json`. Puis :

```powershell
docker compose up --build
```

## 3. Frontend + backend avec PostgreSQL installé localement

**À installer (important) :**
- [Python 3.12](https://www.python.org/downloads/windows/) et cocher l'ajout au `PATH` pendant l'installation.
- [Node.js LTS](https://nodejs.org/) (npm est inclus).
- [PostgreSQL 17 pour Windows](https://www.postgresql.org/download/windows/), avec les outils en ligne de commande (`psql`). pgAdmin est facultatif.

Dans PostgreSQL, créer un utilisateur et une base (avec `psql -U postgres -h localhost -d postgres` ou pgAdmin) :

```sql
CREATE ROLE evolve WITH LOGIN PASSWORD 'change-moi';
CREATE DATABASE evolve OWNER evolve;
```

Dans `backend/.env`, mettre `STORAGE=postgres` et configurer `POSTGRES_HOST=localhost`, `POSTGRES_PORT=5432`, `POSTGRES_DB=evolve`, `POSTGRES_USER=evolve`, `POSTGRES_PASSWORD=change-moi`.

**Terminal 1 — backend :**

```powershell
cd backend
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python seed.py --file data.seed.json --mode if-empty
python app.py
```

**Terminal 2 — frontend :**

```powershell
cd frontend
npm install
npm run dev
```

Ouvrir <http://localhost:5173>. Vite relaie automatiquement les appels API au backend sur le port 5000.
