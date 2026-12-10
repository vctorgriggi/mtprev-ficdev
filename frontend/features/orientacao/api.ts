import 'server-only';

import { chamarApi, chamarApiDoPainel } from '@/core/api/cliente';
import { type Resultado, sucesso } from '@/core/lib/resultado';

import { type ConsultaCru, paraOrientacao, type RespostaCru } from './mapper';
import type { Orientacao, Turno } from './tipos';

export async function perguntarAoAssistente(
  pergunta: string,
  historico: Turno[],
  cliente: string | null,
): Promise<Resultado<Orientacao>> {
  const corpo: ConsultaCru = { pergunta, historico };
  const r = await chamarApi<RespostaCru>('/orientacao', {
    method: 'POST',
    body: JSON.stringify(corpo),
    // A API conta as perguntas por quem pergunta; sem isto, contaria todas como do Next.
    headers: cliente ? { 'x-forwarded-for': cliente } : undefined,
  });
  return r.ok ? sucesso(paraOrientacao(r.dados)) : r;
}

/** O assistente de consulta do painel: a API conta as perguntas pela conta de quem pergunta. */
export async function consultarAssistenteDoPainel(
  pergunta: string,
  historico: Turno[],
): Promise<Resultado<Orientacao>> {
  const corpo: ConsultaCru = { pergunta, historico };
  const r = await chamarApiDoPainel<RespostaCru>('/orientacao/painel', {
    method: 'POST',
    body: JSON.stringify(corpo),
  });
  return r.ok ? sucesso(paraOrientacao(r.dados)) : r;
}
