# Commandes utiles — Evolve

## 0. Installer les dépendances
pip install -r requirements-dev.txt
npm install

## 1. En local : frontend + backend sur ta machine, PostgreSQL seulement dans Docker

### 1.1 Démarrer PostgreSQL (seulement lui)
cd C:\dev\modernisation\Evolve
docker compose --profile postgres up -d --wait postgres
docker compose ps        

### 1.2 Configurer le backend : `backend/.env`

### 1.3 Backend (terminal 1)
cd C:\dev\modernisation\Evolve\backend
python seed.py --mode always
python app.py 

### 1.4 Frontend (terminal 2)
cd C:\dev\modernisation\Evolve\frontend
npm run dev 

### 1.5 Arrêter
docker compose --profile postgres stop postgres #garde les données
docker compose --profile postgres down -v # efface

### Variante : mode JSON (sans aucune base)
Copy-Item data.seed.json data.json -Force 

## 2. Tester l'API avec curl
$api = "http://localhost:5000"
curl.exe -s -w "`n-> HTTP %{http_code}  X-Next-Cursor: %header{x-next-cursor}`n" "$api/api/shifts/shf_1/available-agents?limit=1"
curl.exe -s -w "  -> HTTP %{http_code}`n" "$api/api/shifts/shf_1/available-agents?limit=0"      # 400
curl.exe -s -w "  -> HTTP %{http_code}`n" -X POST -H "Content-Type: application/json" `
  -d '{\"agentId\":\"agt_3\"}' "$api/api/shifts/shf_2/assignments"

### Atomicité : deux POST au même instant
$url = "$api/api/shifts/shf_2/assignments"
curl.exe -s --parallel --parallel-immediate -X POST -H "Content-Type: application/json" `
  -d '{\"agentId\":\"agt_3\"}' -w "HTTP %{http_code}`n" -o NUL -o NUL $url $url

### Équivalent PowerShell (sans curl)
Invoke-RestMethod "$api/api/shifts/shf_2/available-agents"
Invoke-RestMethod "$api/api/shifts/shf_2/assignments" -Method Post -ContentType "application/json" -Body '{"agentId":"agt_3"}'

### Postman

## 3. Tests pytest
python -m pytest -v 
python -m pytest -v -m "not integration"  
python -m pytest -v -m integration     
python -m pytest -v tests/unit                       # un dossier
python -m pytest -v tests/unit/test_booking.py       # un fichier
python -m pytest -v "tests/unit/test_availability.py::TestScenarioEnonce"     # une classe
python -m pytest -v "tests/unit/test_availability.py::TestScenarioEnonce::test_shf_2_seul_marc_a_les_deux_qualifications"
python -m pytest -v -k "booking and not complet"  
python -m pytest --collect-only -q   
python -m pytest -x   
python -m pytest --lf   
python -m pytest -q --durations=5

### Tests sur un vrai PostgreSQL (contrat de stockage + concurrence)
cd C:\dev\modernisation\Evolve
docker compose --profile postgres up -d --wait postgres
docker compose exec postgres psql -U evolve -d evolve -c "CREATE DATABASE evolve_test"    # une seule fois

cd backend
$env:TEST_POSTGRES_URL = "postgresql+psycopg://evolve:evolve@localhost:5433/evolve_test"
python -m pytest -v -m db # seulement les tests sur PostgreSQL
python -m pytest -v tests/storage/test_concurrency.py # 20 
python -m pytest -v # tout, PostgreSQL compris
Remove-Item Env:TEST_POSTGRES_URL # revenir au mode sans base

## 4. Tester toute la pile Docker (frontend + backend + base)

### 4.1 Mode JSON
$env:STORAGE = "json"; $env:COMPOSE_PROFILES = "json"
docker compose up -d --build --wait          # construit et attend que tout soit sain
docker compose ps
curl.exe -s http://localhost:8080/api/storage  
curl.exe -s http://localhost:8080/api/shifts/shf_2/available-agents
start http://localhost:8080 


### 4.2 Mode PostgreSQL
$env:STORAGE = "postgres"; $env:COMPOSE_PROFILES = "postgres"
docker compose up -d --build --wait
curl.exe -s http://localhost:8080/api/storage
docker compose logs backend | Select-String "seed"

### 4.3 Initialiser avec un autre fichier JSON
$env:SEED_FILE = "C:\chemin\vers\mon-planning.json"; $env:SEED_MODE = "always"
docker compose up -d --force-recreate backend

### 4.4 Remettre les données d'origine
docker compose exec backend python seed.py --mode always
# ou tout effacer (volumes) puis redémarrer :
docker compose down -v; docker compose up -d --wait

### 4.5 Arrêter et nettoyer
docker compose down   
docker compose down -v 
Remove-Item Env:STORAGE, Env:COMPOSE_PROFILES, Env:SEED_FILE, Env:SEED_MODE -ErrorAction SilentlyContinue

## 5. Autres commandes utiles

### Docker
docker compose logs -f backend
docker compose logs --tail 50 frontend
docker compose up -d --build frontend   
docker compose restart backend
docker compose exec backend sh 
docker compose exec backend cat /data/data.json 
docker compose config --services 
docker compose config        
docker system df    

### PostgreSQL (conteneur)
docker compose exec postgres psql -U evolve -d evolve 
docker compose exec postgres psql -U evolve -d evolve -c "\dt" 
docker compose exec postgres psql -U evolve -d evolve -c "\d assignments" 
docker compose exec postgres psql -U evolve -d evolve -c "SELECT id, headcount, assigned_count FROM shifts"
docker compose exec postgres psql -U evolve -d evolve -c "SELECT * FROM assignments ORDER BY id"
docker compose exec postgres psql -U evolve -l    
docker compose exec postgres psql -U evolve -d evolve -c "DROP DATABASE IF EXISTS evolve_perf"   
docker compose exec postgres psql -U evolve -d evolve -c "DROP SCHEMA public CASCADE; CREATE SCHEMA public;"

### Frontend
cd C:\dev\modernisation\Evolve\frontend
npx tsc -b              # vérification TypeScript
npm run lint            # oxlint
npm run build           # build de production dans dist/
npm run preview         # sert dist/ sur http://localhost:4173 

### Diagnostic
Get-NetTCPConnection -LocalPort 5000,5173,5433,8080 -State Listen -ErrorAction SilentlyContinue |
  Select-Object LocalPort, OwningProcess, @{n='Programme';e={(Get-Process -Id $_.OwningProcess).ProcessName}}

### Git
git status -sb
git switch --no-track -c ma-branche origin/master     # nouvelle branche qui ne suit PAS master
git push -u origin ma-branche                         # publier la branche
git log --oneline --graph -10 --all
