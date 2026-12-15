import { describe, expect, it } from 'vitest';

import {
  decodificar,
  formatoLegivel,
  jsonLegivel,
  previaDe,
  tabelaCsv,
  tipoDoArquivo,
} from './previa';

const bytes = (valores: number[]) => new Uint8Array(valores).buffer;

describe('previaDe', () => {
  it('PDF, áudio, CSV e JSON têm prévia; Word e Excel não', () => {
    expect(previaDe('application/pdf')).toBe('pdf');
    expect(previaDe('audio/ogg')).toBe('audio');
    expect(previaDe('text/csv')).toBe('tabela');
    expect(previaDe('application/json')).toBe('json');
    expect(
      previaDe(
        'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
      ),
    ).toBeNull();
  });

  it('o formato sai em palavra que o servidor entende', () => {
    expect(formatoLegivel('audio/mpeg')).toBe('Áudio');
    expect(formatoLegivel('application/pdf')).toBe('PDF');
  });
});

describe('decodificar', () => {
  it('UTF-8, sem o BOM', () => {
    expect(
      decodificar(bytes([0xef, 0xbb, 0xbf, 0x63, 0xc3, 0xb4, 0x6e, 0x6a])),
    ).toBe('cônj');
  });

  it('cai para Windows-1252 quando não é UTF-8', () => {
    expect(decodificar(bytes([0x63, 0xf4, 0x6e, 0x6a]))).toBe('cônj');
  });
});

describe('tabelaCsv', () => {
  it('detecta ponto e vírgula e respeita aspas', () => {
    const r = tabelaCsv('nome;obs\n"Fulana; de Tal";"disse ""sim"""\n\n', 10);
    expect(r).toEqual({
      linhas: [
        ['nome', 'obs'],
        ['Fulana; de Tal', 'disse "sim"'],
      ],
      total: 2,
    });
  });

  it('corta no máximo e diz o total', () => {
    const r = tabelaCsv('a,b\n1,2\n3,4\n5,6', 2);
    expect(r.linhas).toEqual([
      ['a', 'b'],
      ['1', '2'],
    ]);
    expect(r.total).toBe(4);
  });
});

it('JSON indentado, ou o texto como veio', () => {
  expect(jsonLegivel('{"a":1}')).toBe('{\n  "a": 1\n}');
  expect(jsonLegivel('{quebrado')).toBe('{quebrado');
});

describe('tipoDoArquivo', () => {
  it('sai da extensão, em qualquer caixa', () => {
    expect(tipoDoArquivo('Certidão.PDF')).toBe('application/pdf');
    expect(tipoDoArquivo('proventos.csv')).toBe('text/csv');
    expect(previaDe(tipoDoArquivo('recado.ogg') ?? '')).toBe('audio');
  });

  it('formato que o site não aceita não tem tipo', () => {
    expect(tipoDoArquivo('foto.png')).toBeNull();
    expect(tipoDoArquivo('sem-extensao')).toBeNull();
  });
});
