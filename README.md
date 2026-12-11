# Evolve

| Dossier | Contenu |
|---|---|
| [backend/](backend/) | API Flask (Python) : agents disponibles par quart. Voir [backend/README.md](backend/README.md) |
| [frontend/](frontend/) | React + Vite : page de scénarios de test qui appelle l'API |

## Lancer le projet (deux terminaux)

```powershell
# Terminal 1 : API sur http://localhost:5000
cd C:\dev\modernisation\Evolve\backend
python app.py

# Terminal 2 : interface sur http://localhost:5173
cd C:\dev\modernisation\Evolve\frontend
npm run dev
```

Vite relaie `/api/...` vers Flask (proxy dans `frontend/vite.config.ts`) : aucune config CORS n'est nécessaire.
