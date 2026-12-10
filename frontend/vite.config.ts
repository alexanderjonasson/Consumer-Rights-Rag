import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// In dev, /api goes to FastAPI on :8000, so the browser sees one origin and needs no CORS
export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      '/api': {
        target: 'http://localhost:8000',
        rewrite: (path) => path.replace(/^\/api/, ''),
      },
    },
  },
})
