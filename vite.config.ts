import { defineConfig } from 'vite';

export default defineConfig({
  root: 'client',
  build: { outDir: '../dist', emptyOutDir: true, assetsDir: 'build', target: 'es2022', assetsInlineLimit: 0, chunkSizeWarningLimit: 1200 },
  server: { proxy: { '/ws': { target: 'ws://localhost:8080', ws: true }, '/invite': 'http://localhost:8080' } },
});
