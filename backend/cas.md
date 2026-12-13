# Commandes curl — `dataFer.json`

Les commandes sont prévues pour **PowerShell sous Windows** et testent les deux routes de `app.py` :

- `GET /api/shifts/{id}/available-agents`
- `POST /api/shifts/{id}/assignments`

## Préparer les données

Dans le premier terminal, depuis `backend` :

```powershell
cd C:\Users\huach\OneDrive\Desktop\projets\Evolve\backend
$env:DATA_FILE = "$PWD\dataFer-runtime.json"
python seed.py --file dataFer.json --mode always
python app.py
```

Dans le second terminal PowerShell, définir la même base URL :

```powershell
$api = "http://localhost:5000"
```

Les POST modifient `dataFer-runtime.json`. **Relancez le seed avant chaque cas** afin de repartir des données originales :

```powershell
cd C:\Users\huach\OneDrive\Desktop\projets\Evolve\backend
$env:DATA_FILE = "$PWD\dataFer-runtime.json"
python seed.py --file dataFer.json --mode always
```

Les payloads utilisent `{\"agentId\":\"...\"}` pour que les guillemets JSON soient conservés par PowerShell lorsqu’il appelle `curl.exe`.

## 1. Quart de nuit, 22 h à 6 h

Disponibilités attendues : `agt_1`, `agt_3`, `agt_4`.

```powershell
curl.exe -s "$api/api/shifts/shf_night_test/available-agents"
```

## 2. Qualification expirée avant le début

`agt_5` expire le 16 septembre; le quart commence le 17. GET : l’agent est absent. POST : `422`.

```powershell
curl.exe -s "$api/api/shifts/shf_night_test/available-agents"
curl.exe -s -w "`nHTTP %{http_code}`n" -X POST -H "Content-Type: application/json" -d '{\"agentId\":\"agt_5\"}' "$api/api/shifts/shf_night_test/assignments"
```

## 3. Qualification valide le jour du début

`agt_4` expire le 17 septembre, date du début du quart : POST `201`, puis il n’est plus disponible.

```powershell
curl.exe -s "$api/api/shifts/shf_night_test/available-agents"
curl.exe -s -w "`nHTTP %{http_code}`n" -X POST -H "Content-Type: application/json" -d '{\"agentId\":\"agt_4\"}' "$api/api/shifts/shf_night_test/assignments"
curl.exe -s "$api/api/shifts/shf_night_test/available-agents"
```

## 4. Qualification requise manquante

`agt_6` n’a pas `GUARD_LICENSE` : POST `422`.

```powershell
curl.exe -s "$api/api/shifts/shf_night_test/available-agents"
curl.exe -s -w "`nHTTP %{http_code}`n" -X POST -H "Content-Type: application/json" -d '{\"agentId\":\"agt_6\"}' "$api/api/shifts/shf_night_test/assignments"
```

## 5. Agent affecté à un quart qui chevauche

`agt_7` est affecté à `shf_overlap_night` (05 h–08 h), qui chevauche le quart de nuit : GET l’exclut et POST renvoie `422`.

```powershell
curl.exe -s "$api/api/shifts/shf_night_test/available-agents"
curl.exe -s -w "`nHTTP %{http_code}`n" -X POST -H "Content-Type: application/json" -d '{\"agentId\":\"agt_7\"}' "$api/api/shifts/shf_night_test/assignments"
```

## 6. Quart sans qualification requise

Les qualifications et leur expiration ne bloquent personne sur ce quart. GET doit inclure `agt_5` et `agt_6`. La réservation de `agt_6` réussit (`201`), puis le GET ne le retourne plus.

```powershell
curl.exe -s "$api/api/shifts/shf_no_qual_test/available-agents"
curl.exe -s -w "`nHTTP %{http_code}`n" -X POST -H "Content-Type: application/json" -d '{\"agentId\":\"agt_6\"}' "$api/api/shifts/shf_no_qual_test/assignments"
curl.exe -s "$api/api/shifts/shf_no_qual_test/available-agents"
```

## 7. Le chevauchement bloque même sans qualification requise

`agt_9` est déjà affecté à un quart qui chevauche `shf_no_qual_test` : il est absent du GET et son POST renvoie `422`.

```powershell
curl.exe -s "$api/api/shifts/shf_no_qual_test/available-agents"
curl.exe -s -w "`nHTTP %{http_code}`n" -X POST -H "Content-Type: application/json" -d '{\"agentId\":\"agt_9\"}' "$api/api/shifts/shf_no_qual_test/assignments"
```

## 8. Quarts qui se touchent sans se chevaucher

`agt_8` est affecté à un quart qui commence exactement à la fin de `shf_no_qual_test`. Il reste disponible pour celui-ci. Le POST doit réussir (`201`).

```powershell
curl.exe -s "$api/api/shifts/shf_no_qual_test/available-agents"
curl.exe -s -w "`nHTTP %{http_code}`n" -X POST -H "Content-Type: application/json" -d '{\"agentId\":\"agt_8\"}' "$api/api/shifts/shf_no_qual_test/assignments"
curl.exe -s "$api/api/shifts/shf_no_qual_test/available-agents"
```

## 9. Réservation réussie et disponibilité mise à jour

`agt_10` est libre. Après le POST réussi (`201`), il disparaît du GET.

```powershell
curl.exe -s "$api/api/shifts/shf_no_qual_test/available-agents"
curl.exe -s -w "`nHTTP %{http_code}`n" -X POST -H "Content-Type: application/json" -d '{\"agentId\":\"agt_10\"}' "$api/api/shifts/shf_no_qual_test/assignments"
curl.exe -s "$api/api/shifts/shf_no_qual_test/available-agents"
```

## 10. Quart complet

Sur des données fraîches, `shf_no_qual_test` a deux places. Les deux premiers POST réussissent (`201`); le troisième renvoie `409`.

```powershell
curl.exe -s "$api/api/shifts/shf_no_qual_test/available-agents"
curl.exe -s -w "`nHTTP %{http_code}`n" -X POST -H "Content-Type: application/json" -d '{\"agentId\":\"agt_10\"}' "$api/api/shifts/shf_no_qual_test/assignments"
curl.exe -s -w "`nHTTP %{http_code}`n" -X POST -H "Content-Type: application/json" -d '{\"agentId\":\"agt_6\"}' "$api/api/shifts/shf_no_qual_test/assignments"
curl.exe -s "$api/api/shifts/shf_no_qual_test/available-agents"
curl.exe -s -w "`nHTTP %{http_code}`n" -X POST -H "Content-Type: application/json" -d '{\"agentId\":\"agt_1\"}' "$api/api/shifts/shf_no_qual_test/assignments"
```

## 11. Quart ou agent inexistant

GET avec un quart inexistant et POST avec un quart ou agent inexistant renvoient `404`.

```powershell
curl.exe -s -w "`nHTTP %{http_code}`n" "$api/api/shifts/shf_inconnu/available-agents"
curl.exe -s -w "`nHTTP %{http_code}`n" -X POST -H "Content-Type: application/json" -d '{\"agentId\":\"agt_1\"}' "$api/api/shifts/shf_inconnu/assignments"
curl.exe -s -w "`nHTTP %{http_code}`n" -X POST -H "Content-Type: application/json" -d '{\"agentId\":\"agt_inconnu\"}' "$api/api/shifts/shf_night_test/assignments"
```

## 12. Requête invalide

Un identifiant d’agent absent ou de mauvais type dans le JSON renvoie `400`. Un `limit` invalide au GET renvoie aussi `400`.

```powershell
curl.exe -s -w "`nHTTP %{http_code}`n" "$api/api/shifts/shf_night_test/available-agents?limit=0"
curl.exe -s -w "`nHTTP %{http_code}`n" -X POST -H "Content-Type: application/json" -d '{\"agentId\":3}' "$api/api/shifts/shf_night_test/assignments"
```
