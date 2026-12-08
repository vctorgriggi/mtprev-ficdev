import InitColorSchemeScript from '@mui/material/InitColorSchemeScript';
import { AppRouterCacheProvider } from '@mui/material-nextjs/v16-appRouter';
import type { Metadata } from 'next';

import { rawline } from '@/core/fontes/rawline';
import { CHAVE_TEMA } from '@/core/lib/preferencias';
import { BarraProgresso } from '@/core/navegacao/barra-progresso';
import { MolduraPainel } from '@/core/painel/moldura';
import { ProvedorTema } from '@/core/painel/provedor-tema';

export const metadata: Metadata = {
  title: {
    default: 'Painel · MTPrev',
    template: '%s · Painel MTPrev',
  },
  // Painel interno: nunca em busca.
  robots: { index: false, follow: false },
};

export default function LayoutPainel({ children }: LayoutProps<'/painel'>) {
  return (
    <html lang="pt-BR" className={rawline.variable} suppressHydrationWarning>
      <body>
        <BarraProgresso />
        <InitColorSchemeScript
          attribute="data-mui-color-scheme"
          defaultMode="system"
          modeStorageKey={CHAVE_TEMA}
        />
        <AppRouterCacheProvider>
          <ProvedorTema>
            <MolduraPainel>{children}</MolduraPainel>
          </ProvedorTema>
        </AppRouterCacheProvider>
      </body>
    </html>
  );
}
