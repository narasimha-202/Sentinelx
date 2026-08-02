import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],
  server: {
    host: true, // bind 0.0.0.0 so it's reachable via Codespaces/container port forwarding
    port: 5173,
  },
})
