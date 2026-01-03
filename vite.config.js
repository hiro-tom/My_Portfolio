import react from '@vitejs/plugin-react';
import { defineConfig } from 'vite';
import path from 'path';

export default defineConfig({
  plugins: [react()],
  build: {
    outDir: 'static/dist',
    emptyOutDir: true,
    minify: 'terser',
    sourcemap: true,
    rollupOptions: {
      input: path.resolve(__dirname, 'static/webmail-app.jsx'),
      output: {
        dir: 'static/dist',
        entryFileNames: 'webmail.js',
        format: 'iife',
        name: 'WebMailApp',
      },
    },
  },
});
