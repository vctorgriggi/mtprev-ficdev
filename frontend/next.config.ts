import type { NextConfig } from 'next';

const nextConfig: NextConfig = {
  cacheComponents: true,
  partialPrefetching: true,
  output: 'standalone',
  experimental: {
    globalNotFound: true,
    // O pedido leva até 5 anexos de 10 MB (`config.py` da API), mais o texto e as bordas
    // do multipart.
    serverActions: { bodySizeLimit: '51mb' },
  },
  turbopack: {
    rules: {
      '*.css': { loaders: ['@tailwindcss/turbopack'], as: '*.css' },
    },
  },
};

export default nextConfig;
