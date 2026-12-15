import 'server-only';

import { chamarApiDoPainel, falhaPorStatus } from '@/core/api/cliente';
import { falha, type Resultado, sucesso } from '@/core/lib/resultado';
import { GERACAO, ID_RELATORIO } from '@/features/relatorios/tipos';
import { PROTOCOLO } from '@/features/solicitacoes/tipos';

import type { ExecucaoDoAgente } from './agente';
import {
  type ExecucaoCru,
  type ExecucaoDoAgenteCru,
  paraExecucao,
  paraExecucaoDoAgente,
} from './mapper';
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

/** Os passos do agente na última rodada do pedido; a ficha pergunta de novo enquanto ele trabalha. */
export async function acompanharAgente(
  protocolo: string,
): Promise<Resultado<ExecucaoDoAgente>> {
  if (!PROTOCOLO.test(protocolo)) return falha(falhaPorStatus(404));
  const r = await chamarApiDoPainel<ExecucaoDoAgenteCru>(
    `/solicitacoes/${protocolo}/agente`,
  );
  return r.ok ? sucesso(paraExecucaoDoAgente(r.dados)) : r;
}

/** A última geração do relatório, para a ficha reproduzir. */
export async function agenteDoRelatorio(
  id: string,
): Promise<Resultado<ExecucaoDoAgente>> {
  if (!ID_RELATORIO.test(id)) return falha(falhaPorStatus(404));
  const r = await chamarApiDoPainel<ExecucaoDoAgenteCru>(
    `/relatorios/${id}/agente`,
  );
  return r.ok ? sucesso(paraExecucaoDoAgente(r.dados)) : r;
}

/** A geração que o diálogo pediu, enquanto o relatório ainda não existe. */
export async function acompanharGeracao(
  geracao: string,
): Promise<Resultado<ExecucaoDoAgente>> {
  if (!GERACAO.test(geracao)) return falha(falhaPorStatus(404));
  const r = await chamarApiDoPainel<ExecucaoDoAgenteCru>(
    `/relatorios/geracoes/${geracao}/agente`,
  );
  return r.ok ? sucesso(paraExecucaoDoAgente(r.dados)) : r;
}
