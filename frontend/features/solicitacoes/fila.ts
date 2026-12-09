import { ehSituacao, type Situacao, type SolicitacaoResumo } from './tipos';

/** O que a fila do painel mostra; vive na URL, para o voltar do navegador e o link copiado. */
export interface FiltroFila {
  /** `null`: todas; `'em_aberto'`: todas menos as respondidas. */
  situacao: Situacao | 'em_aberto' | null;
  ordem: Ordem;
  protocolo: string;
  pagina: number;
  porPagina: number;
}

export const ORDENS = ['mais_antigas', 'mais_recentes'] as const;
export type Ordem = (typeof ORDENS)[number];

export const ROTULO_ORDEM: Record<Ordem, string> = {
  mais_antigas: 'Mais antigas primeiro',
  mais_recentes: 'Mais recentes primeiro',
};

export const POR_PAGINA = [25, 50, 100] as const;

export interface PaginaFila {
  itens: SolicitacaoResumo[];
  total: number;
}

/** Quem espera há mais tempo vem primeiro, porque o prazo corre desde a abertura; o que já
 * foi respondido não tem prazo, e ali interessa o mais recente. */
export const ordemPadrao = (situacao: FiltroFila['situacao']): Ordem =>
  situacao === null || situacao === 'respondida'
    ? 'mais_recentes'
    : 'mais_antigas';

const TODAS = 'todas';

const um = (v: string | string[] | undefined): string =>
  (Array.isArray(v) ? v[0] : v) ?? '';

/** Lê a URL; o que não se reconhece volta ao padrão, nunca vira erro. */
export function filtroDaUrl(
  params: Record<string, string | string[] | undefined>,
): FiltroFila {
  const s = um(params.situacao);
  const situacao = s === TODAS ? null : ehSituacao(s) ? s : 'em_aberto';
  const o = um(params.ordem);
  const ordem = (ORDENS as readonly string[]).includes(o)
    ? (o as Ordem)
    : ordemPadrao(situacao);
  const pagina = Number.parseInt(um(params.pagina), 10);
  const porPagina = Number(um(params.por_pagina));
  return {
    situacao,
    ordem,
    protocolo: um(params.protocolo)
      .toUpperCase()
      .replace(/[^A-Z0-9-]/g, '')
      .slice(0, 20),
    pagina: Number.isInteger(pagina) && pagina >= 1 ? pagina : 1,
    porPagina: (POR_PAGINA as readonly number[]).includes(porPagina)
      ? porPagina
      : POR_PAGINA[0],
  };
}

/** A URL da fila, só com o que foge do padrão. */
export function urlDaFila(filtro: FiltroFila): string {
  const p = new URLSearchParams();
  if (filtro.situacao !== 'em_aberto')
    p.set('situacao', filtro.situacao ?? TODAS);
  if (filtro.ordem !== ordemPadrao(filtro.situacao))
    p.set('ordem', filtro.ordem);
  if (filtro.protocolo) p.set('protocolo', filtro.protocolo);
  if (filtro.pagina > 1) p.set('pagina', String(filtro.pagina));
  if (filtro.porPagina !== POR_PAGINA[0])
    p.set('por_pagina', String(filtro.porPagina));
  const consulta = p.toString();
  return consulta ? `/painel/solicitacoes?${consulta}` : '/painel/solicitacoes';
}
