import localFont from 'next/font/local';

/** Rawline, a fonte do padrão gov.br que o portal.mt.gov.br segue; a mesma no site e no painel. */
export const rawline = localFont({
  src: [
    { path: './rawline-400.woff2', weight: '400' },
    { path: './rawline-500.woff2', weight: '500' },
    { path: './rawline-600.woff2', weight: '600' },
    { path: './rawline-700.woff2', weight: '700' },
  ],
  variable: '--font-rawline',
  display: 'swap',
});
