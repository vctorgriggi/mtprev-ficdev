import type { MetadataRoute } from 'next';

// Protótipo: nenhuma página entra em busca (o `noindex` dos layouts cobre quem não lê este arquivo).
export default function robots(): MetadataRoute.Robots {
  return { rules: { userAgent: '*', disallow: '/' } };
}
