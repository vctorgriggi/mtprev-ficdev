import path from 'node:path';

import { defineConfig } from 'vitest/config';

export default defineConfig({
  resolve: {
    alias: {
      '@': path.resolve(import.meta.dirname),
      // `server-only` lança fora do bundle RSC; o Next o troca pelo módulo vazio, aqui também.
      'server-only': path.resolve(
        import.meta.dirname,
        'node_modules/server-only/empty.js',
      ),
    },
  },
  test: {
    include: ['**/*.test.ts'],
    exclude: ['node_modules/**', '.next/**'],
    environment: 'node',
  },
});
