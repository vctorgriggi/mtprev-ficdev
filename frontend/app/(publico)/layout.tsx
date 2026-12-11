import type { Metadata } from 'next';

import { DocumentoPublico } from '@/core/publico/moldura';

import { ProvedorAssistente } from './_componentes/assistente-do-site';
import { ChatDoSite } from './_componentes/chat-do-site';

import '@/core/publico/publico.css';

export const metadata: Metadata = {
  title: {
    default: 'MTPrev',
    template: '%s · MTPrev',
  },
  description:
    'Orientação sobre aposentadoria, pensão, certidões e o andamento do seu pedido no Mato Grosso Previdência.',
  // Protótipo: fora da busca, para ninguém chegar aqui procurando o MTPrev.
  robots: { index: false, follow: false },
};

export default function LayoutPublico({ children }: LayoutProps<'/'>) {
  return (
    <ProvedorAssistente>
      <DocumentoPublico flutuante={<ChatDoSite />}>{children}</DocumentoPublico>
    </ProvedorAssistente>
  );
}
