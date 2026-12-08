import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  server: {
    // The dev server must forward API calls to the Flask backend.
    // Without this proxy, fetch('/api/...') from the dev origin hits Vite
    // itself, which answers 404 with an EMPTY body — the browser then fails
    // with "Failed to execute 'json' on 'Response': Unexpected end of JSON input".
    proxy: {
      '/api': {
        target: 'http://127.0.0.1:5000',
        changeOrigin: true,
      },
    },
  },
})
