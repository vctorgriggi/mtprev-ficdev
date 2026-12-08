import { Suspense } from 'react';

import { MolduraPainel } from '@/core/painel/moldura';

import { ContaUsuario } from './_componentes/conta-usuario';

/** Área logada: a moldura com menu; a tela de entrada fica fora dela. */
export default function LayoutArea({ children }: LayoutProps<'/painel'>) {
  return (
    <MolduraPainel
      usuario={
        <Suspense fallback={null}>
          <ContaUsuario />
        </Suspense>
      }
    >
      {children}
    </MolduraPainel>
  );
}
