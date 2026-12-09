import { describe, expect, it } from 'vitest';

import { filtroDaUrl, filtroPadrao, urlDaFila } from './fila';

describe('filtroDaUrl', () => {
  it('sem nada na URL, abre na aba "Em aberto", sem filtro, na primeira página', () => {
    expect(filtroDaUrl({})).toEqual(filtroPadrao('em_aberto'));
  });

  it('o que não reconhece volta ao padrão', () => {
    expect(
      filtroDaUrl({
        aba: 'lixeira',
        situacao: 'qualquer',
        servico: 'MTP99',
        pagina: '-2',
        por_pagina: '7',
        protocolo: "mtp-2026'; drop",
      }),
    ).toEqual({ ...filtroPadrao('em_aberto'), protocolo: 'MTP-2026DROP' });
  });

  it('a situação só filtra na aba "Em aberto", e nunca por "respondida"', () => {
    expect(filtroDaUrl({ situacao: 'respondida' }).situacao).toBe('');
    expect(
      filtroDaUrl({ aba: 'respondidas', situacao: 'recebida' }).situacao,
    ).toBe('');
    expect(filtroDaUrl({ situacao: 'recebida' }).situacao).toBe('recebida');
  });
});

describe('urlDaFila', () => {
  it('ida e volta, só com o que foge do padrão', () => {
    expect(urlDaFila(filtroDaUrl({}))).toBe('/painel/solicitacoes');
    const filtro = filtroDaUrl({
      aba: 'respondidas',
      servico: 'MTP01',
      protocolo: '000013',
      pagina: '3',
      por_pagina: '50',
    });
    const url = urlDaFila(filtro);
    expect(url).toBe(
      '/painel/solicitacoes?aba=respondidas&servico=MTP01&protocolo=000013&pagina=3&por_pagina=50',
    );
    const params = Object.fromEntries(new URL(url, 'http://x').searchParams);
    expect(filtroDaUrl(params)).toEqual(filtro);
  });
});
