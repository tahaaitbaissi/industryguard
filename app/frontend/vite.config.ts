import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

// The gateway's default CORS policy only allows http://localhost:5173, so keep the
// dev server on that port. Override the API origin with VITE_API_URL when needed.
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    strictPort: true,
    fs: {
      allow: ['..', '../..'],
    },
  },
  preview: {
    port: 4173,
    strictPort: true,
  },
});
