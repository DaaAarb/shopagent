import { defineConfig, loadEnv } from 'vite'
import react from '@vitejs/plugin-react'

// Proxy de /api/* al backend: un único origen, sin CORS.
// API_URL permite usar otro puerto (lo hace scripts/shopagent.ps1).
export default defineConfig(({ mode }) => {
  const { API_URL = 'http://localhost:8000' } = loadEnv(mode, '.', 'API_')

  return {
    plugins: [react()],
    server: {
      proxy: {
        '/api': {
          target: API_URL,
          changeOrigin: true,
          rewrite: (path) => path.replace(/^\/api/, ''),
        },
      },
    },
  }
})
