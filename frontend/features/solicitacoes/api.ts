import 'server-only';

import { chamarApi, falhaPorStatus } from '@/core/api/cliente';
import { falha, type Resultado, sucesso } from '@/core/lib/resultado';

import {
  type DetalheCru,
  type NovaSolicitacaoCru,
  paraAndamento,
  paraDetalhe,
  paraResumo,
  type ResumoCru,
} from './mapper';
import {
  type Andamento,
  type NovaSolicitacao,
  PROTOCOLO,
  type Situacao,
  type SolicitacaoDetalhe,
  type SolicitacaoResumo,
} from './tipos';

export async function listarSolicitacoes(
  situacao?: Situacao,
): Promise<Resultado<SolicitacaoResumo[]>> {
  const consulta = new URLSearchParams({ limite: '200' });
  if (situacao) consulta.set('situacao', situacao);
  const r = await chamarApi<ResumoCru[]>(`/solicitacoes?${consulta}`);
  return r.ok ? sucesso(r.dados.map(paraResumo)) : r;
}

async function buscarDetalhe(
  protocolo: string,
): Promise<Resultado<DetalheCru>> {
  // Só protocolo bem formado entra no caminho da API.
  if (!PROTOCOLO.test(protocolo)) return falha(falhaPorStatus(404));
  return chamarApi<DetalheCru>(`/solicitacoes/${protocolo}`);
}

export async function obterSolicitacao(
  protocolo: string,
): Promise<Resultado<SolicitacaoDetalhe>> {
  const r = await buscarDetalhe(protocolo);
  return r.ok ? sucesso(paraDetalhe(r.dados)) : r;
}

export async function consultarAndamento(
  protocolo: string,
): Promise<Resultado<Andamento>> {
  const r = await buscarDetalhe(protocolo);
  return r.ok ? sucesso(paraAndamento(r.dados)) : r;
}

export async function enviarSolicitacao(
  nova: NovaSolicitacao,
  chaveIdempotencia: string,
): Promise<Resultado<string>> {
  const corpo: NovaSolicitacaoCru = { ...nova, canal: 'portal' };
  const r = await chamarApi<DetalheCru>('/solicitacoes', {
    method: 'POST',
    body: JSON.stringify(corpo),
    headers: { 'chave-idempotencia': chaveIdempotencia },
  });
  return r.ok ? sucesso(r.dados.protocolo) : r;
}
