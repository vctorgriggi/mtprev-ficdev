import { describe, expect, it } from 'vitest';

import { paraServico, type ServicoCru } from './mapper';
import { servicosDoPedido } from './tipos';

const cru: ServicoCru = {
  codigo: 'MTP04',
  nome: 'Averbação',
  pergunta_exemplo: 'Como averbar?',
  quem_pode: 'Servidores efetivos',
  documentos: ['CTC original'],
  como_pedir: ['Portal do Segurado'],
  prazo: null,
  canais: ['Portal do Segurado'],
  urls: ['https://www.mtprev.mt.gov.br/'],
  cobertura: 'parcial',
};

describe('paraServico', () => {
  it('traduz para o domínio e dá lista vazia quando a API omite lacunas', () => {
    const servico = paraServico(cru);
    expect(servico.perguntaExemplo).toBe('Como averbar?');
    expect(servico.fontes).toEqual(['https://www.mtprev.mt.gov.br/']);
    expect(servico.lacunas).toEqual([]);
    expect(servico.prazo).toBeNull();
  });
});

describe('servicosDoPedido', () => {
  it('a conversa oferece só o que vira pedido, com nome e documentos', () => {
    const base = {
      perguntaExemplo: '',
      quemPode: null,
      comoPedir: [],
      prazo: null,
      canais: [],
      fontes: [],
      cobertura: 'completa' as const,
      lacunas: [],
    };
    expect(
      servicosDoPedido([
        {
          ...base,
          codigo: 'MTP03',
          nome: 'Pensão',
          documentos: ['Certidão de óbito'],
        },
        { ...base, codigo: 'MTP10', nome: 'Andamento', documentos: [] },
        { ...base, codigo: 'OUTROS', nome: 'Outros', documentos: [] },
      ]),
    ).toEqual([
      { codigo: 'MTP03', nome: 'Pensão', documentos: ['Certidão de óbito'] },
    ]);
  });
});
