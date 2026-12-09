import 'server-only';

import { cache } from 'react';

import {
  baixarDoPainel,
  chamarApi,
  chamarApiDoPainel,
  falhaPorStatus,
} from '@/core/api/cliente';
import { falha, type Resultado, sucesso } from '@/core/lib/resultado';

import type { AnexoRecusado } from './anexos';
import {
  type FiltroFila,
  filtroPadrao,
  ORDEM_DA_ABA,
  type PaginaFila,
} from './fila';
import {
  type AndamentoCru,
  type ComplementacaoCru,
  type ConsultaCru,
  type DecisaoCru,
  type DetalheCru,
  type EdicaoCru,
  type NovaSolicitacaoCru,
  type PaginaCru,
  paraAndamento,
  paraDetalhe,
  paraRecusas,
  paraResumo,
  type RegistradaCru,
} from './mapper';
import {
  type Andamento,
  type Decisao,
  type NovaComplementacao,
  type NovaSolicitacao,
  type PedidoRegistrado,
  PROTOCOLO,
  type SolicitacaoDetalhe,
} from './tipos';

export async function listarSolicitacoes(
  filtro: FiltroFila,
): Promise<Resultado<PaginaFila>> {
  const consulta = new URLSearchParams({
    ordem: ORDEM_DA_ABA[filtro.aba],
    pagina: String(filtro.pagina),
    por_pagina: String(filtro.porPagina),
  });
  if (filtro.aba === 'respondidas') consulta.set('situacao', 'respondida');
  else {
    consulta.set('em_aberto', 'true');
    if (filtro.situacao) consulta.set('situacao', filtro.situacao);
  }
  if (filtro.servico) consulta.set('servico', filtro.servico);
  if (filtro.protocolo) consulta.set('protocolo', filtro.protocolo);
  const r = await chamarApiDoPainel<PaginaCru>(`/solicitacoes?${consulta}`);
  return r.ok
    ? sucesso({ itens: r.dados.itens.map(paraResumo), total: r.dados.total })
    : r;
}

/**
 * Quantas esperam resposta, sem filtro: o número da aba "Em aberto" e do menu. Uma consulta
 * por requisição, mesmo com a página e o layout pedindo.
 */
export const contarEmAberto = cache(async (): Promise<Resultado<number>> => {
  const r = await listarSolicitacoes({
    ...filtroPadrao('em_aberto'),
    porPagina: 1,
  });
  return r.ok ? sucesso(r.dados.total) : r;
});

export async function obterSolicitacao(
  protocolo: string,
): Promise<Resultado<SolicitacaoDetalhe>> {
  // Só protocolo bem formado entra no caminho da API.
  if (!PROTOCOLO.test(protocolo)) return falha(falhaPorStatus(404));
  const r = await chamarApiDoPainel<DetalheCru>(`/solicitacoes/${protocolo}`);
  return r.ok ? sucesso(paraDetalhe(r.dados)) : r;
}

const FICHA_DESATUALIZADA =
  'Esta solicitação mudou desde que você abriu a ficha. Atualize a página.';

// A tela só oferece a cada perfil o que a API aceita, sobre a versão que mostrou:
// 409 e 403 aqui são a ficha desatualizada.
function seDesatualizada(r: Resultado<void>): Resultado<void> {
  if (r.ok) return r;
  if (r.falha.tipo === 'conflito' || r.falha.tipo === 'sem_permissao')
    return falha({ tipo: r.falha.tipo, mensagem: FICHA_DESATUALIZADA });
  return r;
}

export async function revisarSolicitacao(
  protocolo: string,
  versao: number,
  decisao: Decisao,
  justificativa: string | null,
  pendencias: string[],
): Promise<Resultado<void>> {
  if (!PROTOCOLO.test(protocolo)) return falha(falhaPorStatus(404));
  const corpo: DecisaoCru = { decisao, justificativa, versao, pendencias };
  return seDesatualizada(
    await chamarApiDoPainel<void>(`/solicitacoes/${protocolo}/revisao`, {
      method: 'POST',
      body: JSON.stringify(corpo),
    }),
  );
}

export async function reprocessarSolicitacao(
  protocolo: string,
): Promise<Resultado<void>> {
  if (!PROTOCOLO.test(protocolo)) return falha(falhaPorStatus(404));
  return seDesatualizada(
    await chamarApiDoPainel<void>(
      `/solicitacoes/${protocolo}/reprocessamento`,
      {
        method: 'POST',
      },
    ),
  );
}

export async function editarMinuta(
  protocolo: string,
  versao: number,
  texto: string,
): Promise<Resultado<void>> {
  if (!PROTOCOLO.test(protocolo)) return falha(falhaPorStatus(404));
  const corpo: EdicaoCru = { versao, texto };
  return seDesatualizada(
    await chamarApiDoPainel<void>(`/solicitacoes/${protocolo}/minuta`, {
      method: 'PUT',
      body: JSON.stringify(corpo),
    }),
  );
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

export type FalhaNoEnvio =
  | { tipo: 'anexos'; recusas: AnexoRecusado[] }
  | { tipo: 'outra'; mensagem: string };

export async function enviarSolicitacao(
  nova: NovaSolicitacao,
  chaveIdempotencia: string,
): Promise<
  { ok: true; dados: PedidoRegistrado } | { ok: false; falha: FalhaNoEnvio }
> {
  const campos: Omit<NovaSolicitacaoCru, 'arquivos'> = {
    servico: nova.servico,
    texto: nova.texto,
    cpf: nova.cpf,
    canal: 'portal',
  };
  const corpo = new FormData();
  for (const [nome, valor] of Object.entries(campos))
    if (valor != null) corpo.append(nome, valor);
  for (const anexo of nova.anexos) corpo.append('arquivos', anexo, anexo.name);

  const r = await chamarApi<RegistradaCru>('/solicitacoes', {
    method: 'POST',
    body: corpo,
    headers: { 'chave-idempotencia': chaveIdempotencia },
  });
  if (r.ok)
    return {
      ok: true,
      dados: {
        protocolo: r.dados.protocolo,
        codigo: r.dados.codigo_acompanhamento,
      },
    };
  const recusas =
    r.falha.tipo === 'invalido' ? paraRecusas(r.falha.detalhe) : null;
  return {
    ok: false,
    falha: recusas
      ? { tipo: 'anexos', recusas }
      : { tipo: 'outra', mensagem: r.falha.mensagem },
  };
}

/** Responde às pendências; protocolo e código vão no corpo, como na consulta. */
export async function enviarComplementacao(
  pedido: PedidoRegistrado,
  nova: NovaComplementacao,
): Promise<{ ok: true } | { ok: false; falha: FalhaNoEnvio }> {
  const campos: Omit<ComplementacaoCru, 'arquivos'> = {
    protocolo: pedido.protocolo,
    codigo: pedido.codigo,
    texto: nova.texto,
  };
  const corpo = new FormData();
  for (const [nome, valor] of Object.entries(campos))
    if (valor != null) corpo.append(nome, valor);
  for (const anexo of nova.anexos) corpo.append('arquivos', anexo, anexo.name);

  const r = await chamarApi<void>('/solicitacoes/complementacao', {
    method: 'POST',
    body: corpo,
  });
  if (r.ok) return { ok: true };
  const recusas =
    r.falha.tipo === 'invalido' ? paraRecusas(r.falha.detalhe) : null;
  return {
    ok: false,
    falha: recusas
      ? { tipo: 'anexos', recusas }
      : {
          tipo: 'outra',
          // 409: alguém já respondeu, ou o pedido andou desde que a página abriu.
          mensagem:
            r.falha.tipo === 'conflito'
              ? 'Este pedido não está mais esperando complementação. Atualize a página.'
              : r.falha.mensagem,
        },
  };
}

/** O original de um anexo, para o painel repassar ao navegador. */
export async function baixarAnexo(
  protocolo: string,
  id: string,
): Promise<Resultado<Response>> {
  if (!PROTOCOLO.test(protocolo) || !/^\d+$/.test(id))
    return falha(falhaPorStatus(404));
  return baixarDoPainel(`/solicitacoes/${protocolo}/arquivos/${id}`);
}
