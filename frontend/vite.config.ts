import tailwindcss from '@tailwindcss/vite';
import react from '@vitejs/plugin-react';
import path from 'node:path';
import { defineConfig } from 'vite';

// Dev: `npm run dev` (3000) → API so‘rovlari Python serverga (8888) proksi qilinadi.
// Prod: `npm run build` → dist/ ni Python server o‘zi tarqatadi.
export default defineConfig({
  plugins: [react(), tailwindcss()],
  resolve: { alias: { '@': path.resolve(__dirname, 'src') } },
  server: {
    port: 3000,
    proxy: { '/api': { target: 'http://127.0.0.1:8888', changeOrigin: true } },
  },
  build: {
    chunkSizeWarningLimit: 700,
    rollupOptions: {
      output: { manualChunks: { react: ['react', 'react-dom'], icons: ['lucide-react'] } },
    },
  },
});
