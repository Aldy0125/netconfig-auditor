import { defineConfig } from 'vite'
import { execFileSync } from 'node:child_process'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'

function checkoutRevision() {
  if (process.env.VITE_APP_MODE !== 'private') return ''
  try {
    const revision = execFileSync('git', ['rev-parse', 'HEAD'], { encoding: 'utf8', timeout: 3000, stdio: ['ignore', 'pipe', 'ignore'] }).trim()
    return /^[a-f0-9]{40}$/.test(revision) ? revision : ''
  } catch { return '' }
}

export default defineConfig({
  define: { __NCA_CHECKOUT_REVISION__: JSON.stringify(checkoutRevision()) },
  cacheDir: process.env.VITE_APP_MODE === 'private' ? 'node_modules/.vite-private' : 'node_modules/.vite-public',
  plugins: [
    react(),
    tailwindcss(),
  ],
  server: {
    host: '127.0.0.1',
    port: 5173,
    strictPort: true,
    proxy: {
      '/api': {
        target: 'http://127.0.0.1:8000',
        changeOrigin: true,
      },
      '/health': {
        target: 'http://127.0.0.1:8000',
        changeOrigin: true,
      },
    },
  },
})
