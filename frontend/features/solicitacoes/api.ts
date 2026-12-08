import 'server-only';

import {
  chamarApi,
  chamarApiDoPainel,
  falhaPorStatus,
} from '@/core/api/cliente';
import { falha, type Resultado, sucesso } from '@/core/lib/resultado';

import {
  type AndamentoCru,
  type ConsultaCru,
  type DecisaoCru,
  type DetalheCru,
  type NovaSolicitacaoCru,
  paraAndamento,
  paraDetalhe,
  paraResumo,
  type RegistradaCru,
  type ResumoCru,
} from './mapper';
import {
  type Andamento,
  type Decisao,
  type NovaSolicitacao,
  type PedidoRegistrado,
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

export async function revisarSolicitacao(
  protocolo: string,
  decisao: Decisao,
  justificativa: string | null,
): Promise<Resultado<void>> {
  if (!PROTOCOLO.test(protocolo)) return falha(falhaPorStatus(404));
  const corpo: DecisaoCru = { decisao, justificativa };
  const r = await chamarApiDoPainel<void>(
    `/solicitacoes/${protocolo}/revisao`,
    {
      method: 'POST',
      body: JSON.stringify(corpo),
    },
  );
  if (r.ok) return r;
  // A tela só oferece a cada perfil o que a API aceita: 409 e 403 são a ficha desatualizada.
  if (r.falha.tipo === 'conflito' || r.falha.tipo === 'sem_permissao')
    return falha({
      tipo: r.falha.tipo,
      mensagem:
        'Esta solicitação mudou desde que você abriu a ficha. Atualize a página.',
    });
  return r;
}

/** O andamento, se o código bate com o protocolo; a API entrega sem texto nem quem mexeu. */
export async function consultarAndamento(
  pedido: PedidoRegistrado,
): Promise<Resultado<Andamento>> {
  const corpo: ConsultaCru = pedido;
  const r = await chamarApi<AndamentoCru>('/solicitacoes/andamento', {
    method: 'POST',
    body: JSON.stringify(corpo),
  });
  return r.ok ? sucesso(paraAndamento(r.dados)) : r;
}

export async function enviarSolicitacao(
  nova: NovaSolicitacao,
  chaveIdempotencia: string,
): Promise<Resultado<PedidoRegistrado>> {
  const corpo: NovaSolicitacaoCru = { ...nova, canal: 'portal' };
  const r = await chamarApi<RegistradaCru>('/solicitacoes', {
    method: 'POST',
    body: JSON.stringify(corpo),
    headers: { 'chave-idempotencia': chaveIdempotencia },
  });
  return r.ok
    ? sucesso({
        protocolo: r.dados.protocolo,
        codigo: r.dados.codigo_acompanhamento,
      })
    : r;
}
