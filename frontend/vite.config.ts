import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

const proxy = {
  '/api/receipts': {
    target: process.env.RECEIPT_API_TARGET ?? 'http://127.0.0.1:8000',
    rewrite: (path: string) => path.replace(/^\/api/, ''),
  },
}

export default defineConfig({
  plugins: [react()],
  server: { proxy },
  preview: { proxy },
})
