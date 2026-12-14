import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// Khi chạy dev (npm run dev), mọi request /api chuyển sang API Gateway ở cổng 8000.
export default defineConfig({
  plugins: [react()],
  server: {
    proxy: { '/api': 'http://127.0.0.1:8000' },
  },
})
