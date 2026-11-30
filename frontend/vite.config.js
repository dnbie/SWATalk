import { defineConfig } from 'vite';
import tailwind from 'tailwindcss';

export default defineConfig({
  css: { postcss: { plugins: [tailwind()] } },
  server: { port: 5173, strictPort: true, proxy: { '/api': 'http://127.0.0.1:8000' } },
});
