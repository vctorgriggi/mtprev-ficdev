import { describe, expect, it } from 'vitest';

import { paraOrientacao, type RespostaCru } from './mapper';

const fonte = {
  documento_id: 'MTPREV-DOC-35',
  titulo: 'Cartilha de pensão',
  versao: null,
  pagina: 2,
  secao: null,
  url: 'https://www.mtprev.mt.gov.br/cartilha.pdf',
  trecho: 'certidão de óbito',
};

const cru: RespostaCru = {
  situacao: 'respondida',
  resposta: 'Leve a certidão de óbito.',
  servico: { codigo: 'MTP03', nome: 'Pensão por morte' },
  fontes: [
    fonte,
    { ...fonte, trecho: 'documento de identificação' },
    { ...fonte, pagina: 3, trecho: 'laudo pericial' },
    {
      ...fonte,
      documento_id: 'MTPREV-DOC-13',
      titulo: 'Lei Complementar',
      pagina: null,
      secao: 'Art. 16',
    },
  ],
};

describe('mapper da orientação', () => {
  it('agrupa as fontes por documento, sem repetir o lugar', () => {
    const o = paraOrientacao(cru);
    expect(o.texto).toBe('Leve a certidão de óbito.');
    expect(o.fontes).toEqual([
      {
        documento: 'MTPREV-DOC-35',
        titulo: 'Cartilha de pensão',
        versao: null,
        url: 'https://www.mtprev.mt.gov.br/cartilha.pdf',
        lugares: ['p. 2', 'p. 3'],
        trechos: [
          { lugar: 'p. 2', texto: 'certidão de óbito' },
          { lugar: 'p. 2', texto: 'documento de identificação' },
          { lugar: 'p. 3', texto: 'laudo pericial' },
        ],
      },
      {
        documento: 'MTPREV-DOC-13',
        titulo: 'Lei Complementar',
        versao: null,
        url: 'https://www.mtprev.mt.gov.br/cartilha.pdf',
        lugares: ['Art. 16'],
        trechos: [{ lugar: 'Art. 16', texto: 'certidão de óbito' }],
      },
    ]);
  });
});
