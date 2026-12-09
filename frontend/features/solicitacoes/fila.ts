import { POR_PAGINA } from '@/core/painel/paginacao';
import { type CodigoServico, ehCodigoServico } from '@/features/servicos/tipos';

import {
  ehSituacao,
  type Situacao,
  SITUACOES,
  type SolicitacaoResumo,
} from './tipos';

/**
 * As abas da fila: o que ainda espera resposta e o que já foi respondido. Cada aba tem a sua
 * ordem: em aberto, quem espera há mais tempo vem primeiro, porque o prazo corre desde a
 * abertura; respondidas, a mais recente primeiro.
 */
export const ABAS = ['em_aberto', 'respondidas'] as const;
export type Aba = (typeof ABAS)[number];

export const ROTULO_ABA: Record<Aba, string> = {
  em_aberto: 'Em aberto',
  respondidas: 'Respondidas',
};

export const ORDEM_DA_ABA = {
  em_aberto: 'mais_antigas',
  respondidas: 'mais_recentes',
} as const satisfies Record<Aba, 'mais_antigas' | 'mais_recentes'>;

/** As situações que o filtro da aba "Em aberto" oferece. */
export const SITUACOES_EM_ABERTO = SITUACOES.filter((s) => s !== 'respondida');

/** O que a fila mostra; vive na URL, para o voltar do navegador e o link copiado. */
export interface FiltroFila {
  aba: Aba;
  /** '' é "todas"; só vale na aba "Em aberto". */
  situacao: Situacao | '';
  servico: CodigoServico | '';
  protocolo: string;
  pagina: number;
  porPagina: number;
}

export interface PaginaFila {
  itens: SolicitacaoResumo[];
  total: number;
}

export const filtroPadrao = (aba: Aba): FiltroFila => ({
  aba,
  situacao: '',
  servico: '',
  protocolo: '',
  pagina: 1,
  porPagina: POR_PAGINA[0],
});

/** O protocolo como a busca o aceita: maiúsculas, letras, dígitos e hífen. */
export const limparProtocolo = (texto: string): string =>
  texto
    .toUpperCase()
    .replace(/[^A-Z0-9-]/g, '')
    .slice(0, 20);

const um = (v: string | string[] | undefined): string =>
  (Array.isArray(v) ? v[0] : v) ?? '';

/** Lê a URL; o que não se reconhece volta ao padrão, nunca vira erro. */
export function filtroDaUrl(
  params: Record<string, string | string[] | undefined>,
): FiltroFila {
  const aba: Aba =
    um(params.aba) === 'respondidas' ? 'respondidas' : 'em_aberto';
  const s = um(params.situacao);
  const servico = um(params.servico);
  const pagina = Number.parseInt(um(params.pagina), 10);
  const porPagina = Number(um(params.por_pagina));
  return {
    aba,
    situacao:
      aba === 'em_aberto' && ehSituacao(s) && s !== 'respondida' ? s : '',
    servico: ehCodigoServico(servico) ? servico : '',
    protocolo: limparProtocolo(um(params.protocolo)),
    pagina: Number.isInteger(pagina) && pagina >= 1 ? pagina : 1,
    porPagina: (POR_PAGINA as readonly number[]).includes(porPagina)
      ? porPagina
      : POR_PAGINA[0],
  };
}

/** A URL da fila, só com o que foge do padrão. */
export function urlDaFila(filtro: FiltroFila): string {
  const padrao = filtroPadrao('em_aberto');
  const p = new URLSearchParams();
  if (filtro.aba !== padrao.aba) p.set('aba', filtro.aba);
  if (filtro.situacao) p.set('situacao', filtro.situacao);
  if (filtro.servico) p.set('servico', filtro.servico);
  if (filtro.protocolo) p.set('protocolo', filtro.protocolo);
  if (filtro.pagina > 1) p.set('pagina', String(filtro.pagina));
  if (filtro.porPagina !== padrao.porPagina)
    p.set('por_pagina', String(filtro.porPagina));
  const consulta = p.toString();
  return consulta ? `/painel/solicitacoes?${consulta}` : '/painel/solicitacoes';
}
