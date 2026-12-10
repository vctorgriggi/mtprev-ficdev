import { POR_PAGINA } from '@/core/painel/paginacao';

import {
  type ResumoRelatorio,
  type SituacaoRelatorio,
  SITUACOES_DO_RELATORIO,
} from './tipos';

/** O que a lista mostra; vive na URL, para o voltar do navegador e o link copiado. */
export interface FiltroRelatorios {
  /** '' é "todas". */
  situacao: SituacaoRelatorio | '';
  pagina: number;
  porPagina: number;
}

export const FILTRO_PADRAO: FiltroRelatorios = {
  situacao: '',
  pagina: 1,
  porPagina: POR_PAGINA[0],
};

const um = (v: string | string[] | undefined): string =>
  (Array.isArray(v) ? v[0] : v) ?? '';

const ehSituacao = (v: string): v is SituacaoRelatorio =>
  (SITUACOES_DO_RELATORIO as readonly string[]).includes(v);

/** Lê a URL; o que não se reconhece volta ao padrão, nunca vira erro. */
export function filtroDaUrl(
  params: Record<string, string | string[] | undefined>,
): FiltroRelatorios {
  const situacao = um(params.situacao);
  const pagina = Number.parseInt(um(params.pagina), 10);
  const porPagina = Number(um(params.por_pagina));
  return {
    situacao: ehSituacao(situacao) ? situacao : '',
    pagina: Number.isInteger(pagina) && pagina >= 1 ? pagina : 1,
    porPagina: (POR_PAGINA as readonly number[]).includes(porPagina)
      ? porPagina
      : POR_PAGINA[0],
  };
}

/** A URL da lista, só com o que foge do padrão. */
export function urlDaLista(filtro: FiltroRelatorios): string {
  const p = new URLSearchParams();
  if (filtro.situacao) p.set('situacao', filtro.situacao);
  if (filtro.pagina > 1) p.set('pagina', String(filtro.pagina));
  if (filtro.porPagina !== FILTRO_PADRAO.porPagina)
    p.set('por_pagina', String(filtro.porPagina));
  const consulta = p.toString();
  return consulta ? `/painel/relatorios?${consulta}` : '/painel/relatorios';
}

export const filtrar = (
  relatorios: readonly ResumoRelatorio[],
  filtro: FiltroRelatorios,
): ResumoRelatorio[] =>
  relatorios.filter((r) => !filtro.situacao || r.situacao === filtro.situacao);

/** Os que esperam o analista: a fila de trabalho do RF09. */
export const aguardamRevisao = (relatorios: readonly ResumoRelatorio[]) =>
  relatorios.filter(
    (r) => r.situacao === 'em_revisao' || r.situacao === 'em_correcao',
  ).length;
