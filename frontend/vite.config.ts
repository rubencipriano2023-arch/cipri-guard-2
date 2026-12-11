import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// Em desenvolvimento, os pedidos a /api vão para o backend FastAPI.
// Assim o browser fala sempre com a mesma origem e não há problemas de CORS.
const apiTarget = process.env.API_PROXY_TARGET ?? 'http://localhost:8000'

export default defineConfig({
  plugins: [react()],
  server: {
    host: true,
    proxy: { '/api': apiTarget },
  },
})
