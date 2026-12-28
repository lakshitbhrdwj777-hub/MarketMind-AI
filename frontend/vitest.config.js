import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { defineConfig } from 'vitest/config';
import react from '@vitejs/plugin-react';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const nm = (pkg) => path.resolve(__dirname, 'node_modules', pkg);

export default defineConfig({
  plugins: [react()],
  resolve: {
    alias: {
      react: nm('react'),
      'react-dom': nm('react-dom'),
      'react-router-dom': nm('react-router-dom'),
      '@testing-library/react': nm('@testing-library/react'),
      '@testing-library/jest-dom': nm('@testing-library/jest-dom'),
      '@testing-library/user-event': nm('@testing-library/user-event'),
      vitest: nm('vitest'),
      recharts: nm('recharts'),
      'lucide-react': nm('lucide-react'),
    },
  },
  server: {
    fs: {
      allow: [path.resolve(__dirname, '..')],
    },
  },
  test: {
    globals: true,
    environment: 'jsdom',
    setupFiles: [path.resolve(__dirname, '../tests/frontend/setup.js')],
    include: ['../tests/frontend/**/*.test.{js,jsx}'],
    css: true,
  },
});
