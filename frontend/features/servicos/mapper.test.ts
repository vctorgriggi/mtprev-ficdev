import { describe, expect, it } from 'vitest';

import { paraServico, type ServicoCru } from './mapper';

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
