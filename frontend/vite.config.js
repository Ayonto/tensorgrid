import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// This copy's ports. The browser only talks to the UI port; /api/* is proxied
// to the FastAPI backend, so there are no CORS issues and no API URL to configure.
const FRONTEND_PORT = 5173
const BACKEND_PORT = 8000

export default defineConfig({
  plugins: [react()],
  server: {
    port: FRONTEND_PORT,
    strictPort: true,
    proxy: {
      '/api': {
        target: `http://127.0.0.1:${BACKEND_PORT}`,
        rewrite: (p) => p.replace(/^\/api/, ''),
      },
    },
  },
})
