import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

const api = 'http://localhost:8765'
export default defineConfig({
  plugins: [react()],
  server: { proxy: Object.fromEntries(['/api', '/view', '/diff', '/page'].map(p => [p, { target: api, changeOrigin: true }])) },
})
