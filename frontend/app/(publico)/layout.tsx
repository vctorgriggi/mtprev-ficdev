import type { Metadata } from 'next';
import { ViewTransition } from 'react';

import { rawline } from '@/core/fontes/rawline';
import { BarraProgresso } from '@/core/navegacao/barra-progresso';
import { BarraTopo, Rodape, SCRIPT_PREFERENCIAS } from '@/core/publico/moldura';

import '@/core/publico/publico.css';

export const metadata: Metadata = {
  title: {
    default: 'MTPrev',
    template: '%s · MTPrev',
  },
  description:
    'Orientação sobre aposentadoria, pensão, certidões e o andamento do seu pedido no Mato Grosso Previdência.',
};

export default function LayoutPublico({ children }: LayoutProps<'/'>) {
  return (
    <html lang="pt-BR" className={rawline.variable} suppressHydrationWarning>
      <head>
        <script dangerouslySetInnerHTML={{ __html: SCRIPT_PREFERENCIAS }} />
      </head>
      <body className="flex min-h-screen flex-col font-sans antialiased">
        <BarraProgresso />
        <a className="skip-link" href="#conteudo">
          Pular para o conteúdo
        </a>
        <BarraTopo />
        <main id="conteudo" tabIndex={-1} className="flex-1">
          <ViewTransition>{children}</ViewTransition>
        </main>
        <Rodape />
      </body>
    </html>
  );
}
