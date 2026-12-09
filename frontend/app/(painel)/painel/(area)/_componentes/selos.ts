import 'server-only';

import type { Selos } from '@/core/painel/menu';
import { areasDaSessao } from '@/features/autenticacao/api';
import { contarEmAberto } from '@/features/solicitacoes/api';

const SOLICITACOES = '/painel/solicitacoes';

/** Onde o menu busca os selos de novo; a rota fica em `(area)/selos/route.ts`. */
export const FONTE_DOS_SELOS = '/painel/selos';

/** O selo de "Solicitações", só para quem abre a fila. */
export async function selosDaSessao(): Promise<Selos> {
  if (!(await areasDaSessao()).includes(SOLICITACOES)) return {};
  const r = await contarEmAberto();
  return r.ok ? { [SOLICITACOES]: r.dados } : {};
}
