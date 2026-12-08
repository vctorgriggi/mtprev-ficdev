import { describe, expect, it } from 'vitest';

import {
  ANEXO_MAX_BYTES,
  fraseDaRecusa,
  recusasNaEscolha,
  tamanhoLegivel,
} from './anexos';

const arquivo = (name: string, size = 100) => ({ name, size });

describe('recusasNaEscolha', () => {
  it('aceita os formatos da API, em maiúsculas também', () => {
    expect(
      recusasNaEscolha([
        arquivo('certidao.PDF'),
        arquivo('planilha.xlsx'),
        arquivo('audio.ogg'),
      ]),
    ).toEqual([]);
  });

  it('diz o motivo de cada arquivo recusado', () => {
    expect(
      recusasNaEscolha([
        arquivo('foto.jpg'),
        arquivo('sem_extensao'),
        arquivo('vazio.pdf', 0),
        arquivo('grande.pdf', ANEXO_MAX_BYTES + 1),
        arquivo('certo.pdf'),
      ]),
    ).toEqual([
      { nome: 'foto.jpg', motivo: 'formato_nao_aceito' },
      { nome: 'sem_extensao', motivo: 'formato_nao_aceito' },
      { nome: 'vazio.pdf', motivo: 'vazio' },
      { nome: 'grande.pdf', motivo: 'grande_demais' },
    ]);
  });

  it('recusa o que passa do limite de arquivos', () => {
    const seis = Array.from({ length: 6 }, (_, i) => arquivo(`doc${i}.pdf`));
    expect(recusasNaEscolha(seis)).toEqual([
      { nome: 'doc5.pdf', motivo: 'muitos_arquivos' },
    ]);
  });
});

it('a frase leva o nome do arquivo', () => {
  expect(
    fraseDaRecusa({ nome: 'senha.pdf', motivo: 'protegido_por_senha' }),
  ).toBe('senha.pdf: o arquivo tem senha. Envie uma cópia sem senha.');
});

it('tamanho legível', () => {
  expect(tamanhoLegivel(512)).toBe('512 B');
  expect(tamanhoLegivel(2048)).toBe('2 KB');
  expect(tamanhoLegivel(1.5 * 1024 * 1024)).toBe('1,5 MB');
});
