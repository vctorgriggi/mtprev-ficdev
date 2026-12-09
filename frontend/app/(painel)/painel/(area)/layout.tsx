import { Suspense } from 'react';

import type { Selos } from '@/core/painel/menu';
import { MolduraPainel } from '@/core/painel/moldura';
import { areasDaSessao } from '@/features/autenticacao/api';
import { contarEmAberto } from '@/features/solicitacoes/api';

import { ContaUsuario } from './_componentes/conta-usuario';

const SOLICITACOES = '/painel/solicitacoes';

/** O selo de "Solicitações", só para quem abre a fila; as decisões chamam `refresh()`. */
async function selosDo(areas: Promise<readonly string[]>): Promise<Selos> {
  if (!(await areas).includes(SOLICITACOES)) return {};
  const r = await contarEmAberto();
  return r.ok ? { [SOLICITACOES]: r.dados } : {};
}

/** Área logada: a moldura com menu; a tela de entrada fica fora dela. */
export default function LayoutArea({ children }: LayoutProps<'/painel'>) {
  const areas = areasDaSessao();
  return (
    <MolduraPainel
      areas={areas}
      selos={selosDo(areas)}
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
