import { describe, expect, it } from 'vitest';

import { colunasDosFiltros, contarAtivos, estadoDaBarra } from './filtros';

const soma = (ns: number[]) => ns.reduce((a, b) => a + b, 0);

describe('colunasDosFiltros', () => {
  it('a busca é o campo mais largo e a primeira linha fecha cheia', () => {
    expect(colunasDosFiltros(0)).toMatchObject({ busca: 12, filtros: [] });
    expect(colunasDosFiltros(1)).toMatchObject({ busca: 8, filtros: [4] });
    expect(colunasDosFiltros(2)).toMatchObject({ busca: 6, filtros: [3, 3] });
    expect(colunasDosFiltros(3)).toMatchObject({
      busca: 3,
      filtros: [3, 3, 3],
    });
  });

  it('com muitos filtros, toda linha fecha em 12', () => {
    const { busca, filtros } = colunasDosFiltros(5);
    expect(busca + filtros[0] + filtros[1]).toBe(12);
    expect(soma(filtros.slice(2))).toBe(12);
  });

  it('no tablet, dois por linha e o que sobra ocupa a linha', () => {
    expect(colunasDosFiltros(3).tablet).toEqual({
      busca: 12,
      filtros: [6, 6, 12],
    });
  });
});

describe('estado da barra', () => {
  const padrao = { busca: '', situacao: '', servico: '' };

  it('conta o que foge do padrão, sem espaços e, se pedido, sem a busca', () => {
    const v = { busca: ' 13 ', situacao: 'recebida', servico: '' };
    expect(contarAtivos(v, padrao)).toBe(2);
    expect(contarAtivos(v, padrao, { semBusca: true })).toBe(1);
    expect(contarAtivos({ ...padrao, busca: '   ' }, padrao)).toBe(0);
  });

  it('marcado e não aplicado fica pendente e já pode ser limpo', () => {
    const rascunho = { ...padrao, servico: 'MTP01' };
    expect(estadoDaBarra(rascunho, padrao, padrao)).toEqual({
      ativos: 0,
      algumAtivo: true,
      pendente: true,
    });
    expect(estadoDaBarra(rascunho, rascunho, padrao)).toEqual({
      ativos: 1,
      algumAtivo: true,
      pendente: false,
    });
  });
});
