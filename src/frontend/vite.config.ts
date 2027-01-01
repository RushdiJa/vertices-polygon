import react from '@vitejs/plugin-react';
import { defineConfig } from 'vitest/config';

// The SPA always calls relative /api URLs. In development Vite forwards them
// unchanged to the local ASP.NET Core API; no browser-facing API config exists.
const apiProxyTarget = 'http://127.0.0.1:5080';

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    strictPort: true,
    proxy: {
      '/api': {
        target: apiProxyTarget,
      },
    },
  },
  test: {
    environment: 'node',
    include: ['src/**/*.test.{ts,tsx}'],
    exclude: ['src/**/*.browser.test.tsx'],
  },
});
