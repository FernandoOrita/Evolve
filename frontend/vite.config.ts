import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  server: {
    // Le navigateur appelle /api/... sur Vite (port 5173), qui relaie vers Flask (port 5000) :
    // même origine pour le navigateur, donc pas besoin de CORS côté Flask.
    proxy: {
      '/api': 'http://127.0.0.1:5000',
    },
  },
})
