# Présentation — commandes

## 0. Préparation
```powershell
cd C:\dev\modernisation\Evolve
docker compose --profile postgres up -d --wait postgres
cd backend
pip install -r requirements-dev.txt
$api = "http://localhost:5000"
```

## 1. Tests
```powershell
cd C:\dev\modernisation\Evolve\backend
python -m pytest --collect-only -q
python -m pytest -v tests/unit
python -m pytest -v -m integration
python -m pytest -v -m db
python -m pytest -v tests/storage/test_concurrency.py
python -m pytest -q
```

## 2. Itération 1 — disponibilités (JSON)
```powershell
cd C:\dev\modernisation\Evolve\backend
Copy-Item data.seed.json data.json -Force
$env:STORAGE = "json"; python app.py
```
```powershell
curl.exe -s "$api/api/storage"
curl.exe -s "$api/api/shifts/shf_2/available-agents"                                   # Marc
curl.exe -s "$api/api/shifts/shf_1/available-agents"                                   # Marc
curl.exe -s -w "`n-> HTTP %{http_code}`n" "$api/api/shifts/shf_999/available-agents"   # 404
```

## 3. Itération 2 — réservation (JSON)
```powershell
curl.exe -s -w "`n-> HTTP %{http_code}`n" -X POST -H "Content-Type: application/json" -d '{\"agentId\":\"agt_2\"}' "$api/api/shifts/shf_1/assignments"    # 422 expirée
curl.exe -s -w "`n-> HTTP %{http_code}`n" -X POST -H "Content-Type: application/json" -d '{\"agentId\":\"agt_99\"}' "$api/api/shifts/shf_2/assignments"   # 404
curl.exe -s -w "`n-> HTTP %{http_code}`n" -X POST -H "Content-Type: application/json" -d '{\"agentId\":\"agt_3\"}' "$api/api/shifts/shf_2/assignments"    # 201
curl.exe -s -w "`n-> HTTP %{http_code}`n" -X POST -H "Content-Type: application/json" -d '{\"agentId\":\"agt_3\"}' "$api/api/shifts/shf_2/assignments"    # 409
curl.exe -s "$api/api/shifts/shf_2/available-agents"                                   # []
curl.exe -s "$api/api/shifts/shf_1/available-agents"                                   # []
Select-String -Path data.json -Pattern "asg_"
```

## 4. Itération 3 — PostgreSQL
```powershell
cd C:\dev\modernisation\Evolve\backend
$env:STORAGE = "postgres"; $env:POSTGRES_PORT = "5433"
python seed.py --file data.seed.json --mode always
python app.py
```
```powershell
curl.exe -s "$api/api/storage"
curl.exe -s "$api/api/shifts/shf_2/available-agents"
curl.exe -s -w "`n-> HTTP %{http_code}`n" -X POST -H "Content-Type: application/json" -d '{\"agentId\":\"agt_3\"}' "$api/api/shifts/shf_2/assignments"    # 201
```
Redémarrage (Ctrl+C, puis) :
```powershell
python seed.py --file data.seed.json      # rien à faire
python app.py
curl.exe -s "$api/api/shifts/shf_2/available-agents"                                   # [] : persisté
```

### Concurrence
```powershell
python seed.py --file data.seed.json --mode always
$url = "$api/api/shifts/shf_2/assignments"
curl.exe -s --parallel --parallel-immediate -X POST -H "Content-Type: application/json" -d '{\"agentId\":\"agt_3\"}' -w "HTTP %{http_code}`n" -o NUL -o NUL $url $url
```

### Pagination
```powershell
curl.exe -s -w "`n-> HTTP %{http_code}  X-Next-Cursor: %header{x-next-cursor}`n" "$api/api/shifts/shf_1/available-agents?limit=1"
curl.exe -s -w "`n-> HTTP %{http_code}`n" "$api/api/shifts/shf_1/available-agents?limit=0"                # 400
```

### Base de données
```powershell
cd C:\dev\modernisation\Evolve
docker compose exec postgres psql -U evolve -d evolve -c "\dt"
docker compose exec postgres psql -U evolve -d evolve -c "\d assignments"
docker compose exec postgres psql -U evolve -d evolve -c "\d shifts"
docker compose exec postgres psql -U evolve -d evolve -c "SELECT * FROM assignments ORDER BY id"
docker compose exec postgres psql -U evolve -d evolve_perf -c "SELECT (SELECT count(*) FROM agents) agents, (SELECT count(*) FROM shifts) shifts, (SELECT count(*) FROM assignments) assignments"
```

### Performance (50k agents, 500k quarts, 3M affectations)

```powershell
cd C:\dev\modernisation\Evolve
docker compose --profile postgres up -d --wait postgres
cd backend
python tools/perf_pg.py postgresql+psycopg://evolve:evolve@localhost:5433/evolve --reuse
cd C:\dev\modernisation\Evolve\backend
python tools/perf_pg.py postgresql+psycopg://evolve:evolve@localhost:5433/evolve --reuse
python tools/perf_pg.py postgresql+psycopg://evolve:evolve@localhost:5433/evolve            # régénère (~5 min)
```
Via HTTP (terminal 1, puis terminal 2) :
```powershell
$env:STORAGE = "postgres"; $env:POSTGRES_PORT = "5433"; $env:POSTGRES_USER = "evolve"; $env:POSTGRES_PASSWORD = "evolve"; $env:POSTGRES_DB = "evolve_perf"; python app.py
```
```powershell
1..5 | % { curl.exe -s -o NUL -w "GET  %{http_code}  %{time_total}s`n" "$api/api/shifts/shf_$(Get-Random -Min 1 -Max 500000)/available-agents" }
1..5 | % { $b = '{\"agentId\":\"agt_' + (Get-Random -Min 1 -Max 50000) + '\"}'; curl.exe -s -o NUL -w "POST %{http_code}  %{time_total}s`n" -X POST -H "Content-Type: application/json" -d $b "$api/api/shifts/shf_$(Get-Random -Min 1 -Max 500000)/assignments" }
```

## 5. Docker compose (tout)
```powershell
cd C:\dev\modernisation\Evolve
$env:STORAGE = "postgres"; $env:COMPOSE_PROFILES = "postgres"
docker compose up -d --build --wait
docker compose ps
docker compose logs backend | Select-String "seed"
curl.exe -s http://localhost:8080/api/storage
start http://localhost:8080
docker compose exec backend python seed.py --mode always
docker compose down
```

## 6. Frontend local
```powershell
cd C:\dev\modernisation\Evolve\frontend
npm run dev
start http://localhost:5173
```
