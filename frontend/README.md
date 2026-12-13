# Frontend Evolve

React 19 + TypeScript + Vite : page de scénarios de test qui appelle l'API Flask du dossier `backend/`.

```powershell
npm install
npm run dev      # http://localhost:5173 ; /api est relayé vers http://127.0.0.1:5000 (vite.config.ts)
npm run build    # vérification TypeScript + build dans dist/
npm run lint     # oxlint
```

Pour viser un autre backend en développement : `$env:API_PROXY_TARGET = "http://localhost:5001"; npm run dev`.

En Docker, nginx sert `dist/` et relaie `/api` vers `BACKEND_URL` (voir `nginx.conf.template` et le README à la racine).

## Organisation

| Dossier | Contenu |
|---|---|
| `src/api/` | appels HTTP (`http.ts`, `shiftsApi.ts`, `storageApi.ts`) |
| `src/features/` | les scénarios de test de la page d'accueil |
| `src/components/` | composants réutilisables (modales, sélecteurs, cartes) |
| `src/pages/` | accueil et pages d'erreur (`/400`, `/404`, `/409`, `/422`…) |
| `src/hooks/`, `src/data/`, `src/utils/` | appel API avec redirection, contexte du stockage, données des scénarios |
