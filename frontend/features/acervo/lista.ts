import { POR_PAGINA } from '@/core/painel/paginacao';

import {
  type DocumentoNoAcervo,
  type Estado,
  estadoDe,
  ESTADOS,
} from './tipos';

/** O que a lista mostra; vive na URL, para o voltar do navegador e o link copiado. */
export interface FiltroAcervo {
  busca: string;
  /** '' é "todos". */
  estado: Estado | '';
  pagina: number;
  porPagina: number;
}

export const FILTRO_PADRAO: FiltroAcervo = {
  busca: '',
  estado: '',
  pagina: 1,
  porPagina: POR_PAGINA[0],
};

const um = (v: string | string[] | undefined): string =>
  (Array.isArray(v) ? v[0] : v) ?? '';

const ehEstado = (v: string): v is Estado =>
  (ESTADOS as readonly string[]).includes(v);

/** Lê a URL; o que não se reconhece volta ao padrão, nunca vira erro. */
export function filtroDaUrl(
  params: Record<string, string | string[] | undefined>,
): FiltroAcervo {
  const estado = um(params.estado);
  const pagina = Number.parseInt(um(params.pagina), 10);
  const porPagina = Number(um(params.por_pagina));
  return {
    busca: um(params.busca).slice(0, 80),
    estado: ehEstado(estado) ? estado : '',
    pagina: Number.isInteger(pagina) && pagina >= 1 ? pagina : 1,
    porPagina: (POR_PAGINA as readonly number[]).includes(porPagina)
      ? porPagina
      : POR_PAGINA[0],
  };
}

/** A URL da lista, só com o que foge do padrão. */
export function urlDaLista(filtro: FiltroAcervo): string {
  const p = new URLSearchParams();
  if (filtro.busca) p.set('busca', filtro.busca);
  if (filtro.estado) p.set('estado', filtro.estado);
  if (filtro.pagina > 1) p.set('pagina', String(filtro.pagina));
  if (filtro.porPagina !== FILTRO_PADRAO.porPagina)
    p.set('por_pagina', String(filtro.porPagina));
  const consulta = p.toString();
  return consulta ? `/painel/acervo?${consulta}` : '/painel/acervo';
}

const semAcento = (t: string) =>
  t
    .normalize('NFD')
    .replace(/\p{Diacritic}/gu, '')
    .toLowerCase();

/** O acervo inteiro cabe numa resposta: o filtro corre aqui, na ordem do manifesto. */
export function filtrar(
  documentos: readonly DocumentoNoAcervo[],
  filtro: FiltroAcervo,
): DocumentoNoAcervo[] {
  const busca = semAcento(filtro.busca.trim());
  return documentos.filter(
    (d) =>
      (!filtro.estado || estadoDe(d.estado) === filtro.estado) &&
      (!busca ||
        semAcento(
          `${d.documento.identificador} ${d.documento.titulo} ${d.documento.tipo}`,
        ).includes(busca)),
  );
}
