import type { Metadata } from 'next';

import { DocumentoPublico } from '@/core/publico/moldura';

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
  return <DocumentoPublico>{children}</DocumentoPublico>;
}
