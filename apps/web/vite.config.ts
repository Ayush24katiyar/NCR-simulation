import { fileURLToPath } from 'node:url';
import { defineConfig } from 'vite';

function fromHere(relativePath: string): string {
  return fileURLToPath(new URL(relativePath, import.meta.url));
}

export default defineConfig({
  base: './',
  resolve: {
    alias: {
      '@ncr/shared': fromHere('../../packages/shared/src/index.ts'),
      '@ncr/sim': fromHere('../../packages/sim/src/index.ts'),
      '@ncr/content': fromHere('../../packages/content/src/index.ts'),
    },
  },
  server: {
    port: 5173,
  },
  preview: {
    port: 4173,
  },
  build: {
    target: 'es2022',
  },
});
