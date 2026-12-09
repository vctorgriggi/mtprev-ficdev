/** Um filtro é um texto: '' é "sem filtro". */
export type ValoresFiltro<T> = { [K in keyof T]: string };

/** A chave da busca: fica à vista no celular, fora da contagem do botão "Filtros". */
export const BUSCA = 'busca';

/** Largura, em colunas de 12, da busca e de cada filtro, no computador e no tablet. */
export interface ColunasDosFiltros {
  busca: number;
  filtros: number[];
  tablet: { busca: number; filtros: number[] };
}

/**
 * Toda linha fecha cheia no computador: a busca é o campo mais largo e os outros dividem o
 * resto. Com 3 filtros, quatro campos iguais: a busca a 6 deixaria os selects estreitos
 * demais para "Todas as situações".
 */
function colunasNoComputador(n: number): { busca: number; filtros: number[] } {
  if (n <= 0) return { busca: 12, filtros: [] };
  if (n === 1) return { busca: 8, filtros: [4] };
  if (n === 2) return { busca: 6, filtros: [3, 3] };
  if (n === 3) return { busca: 3, filtros: [3, 3, 3] };
  const resto = n - 2;
  const linhas = Math.ceil(resto / 4);
  const base = Math.floor(resto / linhas);
  const sobra = resto % linhas;
  const filtros = [3, 3];
  for (let l = 0; l < linhas; l++) {
    const naLinha = base + (l < sobra ? 1 : 0);
    for (let i = 0; i < naLinha; i++) filtros.push(12 / naLinha);
  }
  return { busca: 6, filtros };
}

/** No tablet, a busca inteira e os filtros dois por linha; o que sobra sozinho ocupa a linha. */
const colunasNoTablet = (n: number): number[] =>
  Array.from({ length: Math.max(n, 0) }, (_, i) =>
    n % 2 === 1 && i === n - 1 ? 12 : 6,
  );

export const colunasDosFiltros = (n: number): ColunasDosFiltros => ({
  ...colunasNoComputador(n),
  tablet: { busca: 12, filtros: colunasNoTablet(n) },
});

/** Quantos filtros fogem do padrão; espaços nas pontas não contam. */
export function contarAtivos<T extends ValoresFiltro<T>>(
  valores: T,
  padrao: T,
  { semBusca = false }: { semBusca?: boolean } = {},
): number {
  return (Object.keys(padrao) as (keyof T & string)[]).filter(
    (k) => !(semBusca && k === BUSCA) && valores[k].trim() !== padrao[k].trim(),
  ).length;
}

/**
 * O que a barra mostra a partir do rascunho (os campos) e do aplicado (a lista):
 * - `ativos`: o número do botão "Filtros" no celular, sem a busca, que fica à vista;
 * - `algumAtivo`: há o que limpar, aplicado ou só marcado;
 * - `pendente`: o marcado ainda não foi aplicado.
 */
export function estadoDaBarra<T extends ValoresFiltro<T>>(
  rascunho: T,
  aplicados: T,
  padrao: T,
) {
  return {
    ativos: contarAtivos(aplicados, padrao, { semBusca: true }),
    algumAtivo:
      contarAtivos(aplicados, padrao) > 0 || contarAtivos(rascunho, padrao) > 0,
    pendente: contarAtivos(rascunho, aplicados) > 0,
  };
}
