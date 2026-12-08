import 'server-only';

import {
  chamarApi,
  chamarApiDoPainel,
  falhaPorStatus,
} from '@/core/api/cliente';
import { falha, type Resultado, sucesso } from '@/core/lib/resultado';

import {
  type AndamentoCru,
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
  const r = await chamarApiDoPainel<ResumoCru[]>(`/solicitacoes?${consulta}`);
  return r.ok ? sucesso(r.dados.map(paraResumo)) : r;
}

export async function obterSolicitacao(
  protocolo: string,
): Promise<Resultado<SolicitacaoDetalhe>> {
  // Só protocolo bem formado entra no caminho da API.
  if (!PROTOCOLO.test(protocolo)) return falha(falhaPorStatus(404));
  const r = await chamarApiDoPainel<DetalheCru>(`/solicitacoes/${protocolo}`);
  return r.ok ? sucesso(paraDetalhe(r.dados)) : r;
}

/** O que o cidadão vê pelo protocolo; a API já entrega sem texto nem quem mexeu. */
export async function consultarAndamento(
  protocolo: string,
): Promise<Resultado<Andamento>> {
  if (!PROTOCOLO.test(protocolo)) return falha(falhaPorStatus(404));
  const r = await chamarApi<AndamentoCru>(
    `/solicitacoes/${protocolo}/andamento`,
  );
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
