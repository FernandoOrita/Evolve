import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  server: {
    // Le navigateur appelle /api/... sur Vite (port 5173), qui relaie vers Flask (port 5000) :
    // même origine pour le navigateur, donc pas besoin de CORS côté Flask.
    proxy: {
      // API_PROXY_TARGET : pour viser un autre backend (ex. celui de docker compose sur un autre port)
      '/api': process.env.API_PROXY_TARGET ?? 'http://127.0.0.1:5000',
    },
  },
})
