import type { Metadata } from 'next';

import { DocumentoPublico } from '@/core/publico/moldura';

import NaoEncontrado from './(publico)/not-found';

import '@/core/publico/publico.css';

export const metadata: Metadata = {
  title: 'Página não encontrada · MTPrev',
};

/** Endereço que nenhuma rota atende; com dois layouts raiz, não há `app/not-found` que o cubra. */
export default function NaoEncontradoGlobal() {
  return (
    <DocumentoPublico>
      <NaoEncontrado />
    </DocumentoPublico>
  );
}
