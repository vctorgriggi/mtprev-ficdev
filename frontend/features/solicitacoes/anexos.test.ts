import { describe, expect, it } from 'vitest';

import {
  ANEXO_MAX_BYTES,
  arquivosEscolhidos,
  fraseDaRecusa,
  juntarArquivos,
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

  it('a gravação, que vai antes no formulário, ocupa um lugar', () => {
    const cinco = Array.from({ length: 5 }, (_, i) => arquivo(`doc${i}.pdf`));
    expect(recusasNaEscolha(cinco, 1)).toEqual([
      { nome: 'doc4.pdf', motivo: 'muitos_arquivos' },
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

describe('arquivosEscolhidos', () => {
  it('ignora o campo sem escolha, como o navegador e o servidor de actions o mandam', () => {
    const form = new FormData();
    form.append('texto', 'Segue.');
    form.append('arquivos', new File([], ''));
    form.append('arquivos', new File([], 'undefined'));
    expect(arquivosEscolhidos(form)).toEqual([]);
  });

  it('mantém o arquivo escolhido, mesmo vazio, para a recusa dizer qual é', () => {
    const form = new FormData();
    form.append('arquivos', new File(['%PDF'], 'certidao.pdf'));
    form.append('arquivos', new File([], 'vazio.pdf'));
    expect(arquivosEscolhidos(form).map((a) => a.name)).toEqual([
      'certidao.pdf',
      'vazio.pdf',
    ]);
  });
});

describe('juntarArquivos', () => {
  const a = { name: 'a.pdf', size: 10, lastModified: 1 };
  const b = { name: 'b.pdf', size: 20, lastModified: 2 };

  it('soma a escolha nova à anterior, na ordem', () => {
    expect(juntarArquivos([a], [b])).toEqual([a, b]);
  });

  it('o mesmo arquivo escolhido duas vezes entra uma vez', () => {
    expect(juntarArquivos([a, b], [{ ...a }])).toEqual([a, b]);
  });

  it('mesmo nome com outro conteúdo é outro arquivo', () => {
    expect(juntarArquivos([a], [{ ...a, size: 11 }])).toHaveLength(2);
  });
});
