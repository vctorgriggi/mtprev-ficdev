import { describe, expect, it } from 'vitest';

import { filtroDaUrl, urlDaFila } from './fila';

describe('filtroDaUrl', () => {
  it('sem nada na URL, abre na fila em aberto, da mais antiga para a mais nova', () => {
    expect(filtroDaUrl({})).toEqual({
      situacao: 'em_aberto',
      ordem: 'mais_antigas',
      protocolo: '',
      pagina: 1,
      porPagina: 25,
    });
  });

  it('respondidas e todas começam pelas mais recentes', () => {
    expect(filtroDaUrl({ situacao: 'respondida' }).ordem).toBe('mais_recentes');
    expect(filtroDaUrl({ situacao: 'todas' })).toMatchObject({
      situacao: null,
      ordem: 'mais_recentes',
    });
  });

  it('o que não reconhece volta ao padrão', () => {
    expect(
      filtroDaUrl({
        situacao: 'qualquer',
        ordem: 'aleatoria',
        pagina: '-2',
        por_pagina: '7',
        protocolo: "mtp-2026'; drop",
      }),
    ).toEqual({
      situacao: 'em_aberto',
      ordem: 'mais_antigas',
      protocolo: 'MTP-2026DROP',
      pagina: 1,
      porPagina: 25,
    });
  });
});

describe('urlDaFila', () => {
  it('ida e volta, só com o que foge do padrão', () => {
    expect(urlDaFila(filtroDaUrl({}))).toBe('/painel/solicitacoes');
    const filtro = filtroDaUrl({
      situacao: 'todas',
      ordem: 'mais_antigas',
      protocolo: '000013',
      pagina: '3',
      por_pagina: '50',
    });
    const url = urlDaFila(filtro);
    expect(url).toBe(
      '/painel/solicitacoes?situacao=todas&ordem=mais_antigas&protocolo=000013&pagina=3&por_pagina=50',
    );
    const params = Object.fromEntries(new URL(url, 'http://x').searchParams);
    expect(filtroDaUrl(params)).toEqual(filtro);
  });
});
