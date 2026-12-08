import 'server-only';

import { chamarApi } from '@/core/api/cliente';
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
