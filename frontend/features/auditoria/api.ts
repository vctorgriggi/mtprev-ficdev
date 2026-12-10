import 'server-only';

import { chamarApiDoPainel, falhaPorStatus } from '@/core/api/cliente';
import { falha, type Resultado, sucesso } from '@/core/lib/resultado';
import { PROTOCOLO } from '@/features/solicitacoes/tipos';

import { type ExecucaoCru, paraExecucao } from './mapper';
import type { Execucao } from './tipos';

/** As execuções registradas para um protocolo, na ordem em que começaram. */
export async function trilhaDoProtocolo(
  protocolo: string,
): Promise<Resultado<Execucao[]>> {
  // Só protocolo bem formado entra na consulta à API.
  if (!PROTOCOLO.test(protocolo)) return falha(falhaPorStatus(404));
  const consulta = new URLSearchParams({ protocolo });
  const r = await chamarApiDoPainel<ExecucaoCru[]>(`/auditoria?${consulta}`);
  return r.ok ? sucesso(r.dados.map(paraExecucao)) : r;
}
