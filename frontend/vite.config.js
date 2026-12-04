import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

// https://vitejs.dev/config/
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    host: true,
    proxy: {
      '/auth': 'http://localhost:8000',
      '/exams': 'http://localhost:8000',
      '/submissions': 'http://localhost:8000',
      '/tasks': 'http://localhost:8000',
      '/classes': 'http://localhost:8000',
      '/patterns': 'http://localhost:8000',
      '/student': 'http://localhost:8000',
      '/students': 'http://localhost:8000',
      '/docs': 'http://localhost:8000',
      '/openapi.json': 'http://localhost:8000',
    },
  },
});
