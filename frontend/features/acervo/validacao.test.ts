import { readFileSync } from 'node:fs';

import { describe, expect, it } from 'vitest';

import { filtrar, FILTRO_PADRAO, filtroDaUrl, urlDaLista } from './lista';
import { estadoDe, type EstadoNoIndice } from './tipos';
import {
  ARQUIVO_MAXIMO_BYTES,
  ARQUIVO_MAXIMO_MB,
  erroNoArquivo,
  erroNoMotivo,
  MOTIVO_MAXIMO,
  MOTIVO_MINIMO,
} from './validacao';

describe('erroNoMotivo', () => {
  it('exige um motivo e conta sem os espaços das pontas', () => {
    expect(erroNoMotivo('  ab  ')).toBeDefined();
    expect(erroNoMotivo('  Norma revogada  ')).toBeUndefined();
    expect(erroNoMotivo('x'.repeat(MOTIVO_MAXIMO + 1))).toBeDefined();
  });

  it('usa os limites do esquema Suspensao da API', () => {
    const contrato = JSON.parse(
      readFileSync(
        new URL('../../../backend/openapi.json', import.meta.url),
        'utf8',
      ),
    );
    const motivo = contrato.components.schemas.Suspensao.properties.motivo;
    expect([motivo.minLength, motivo.maxLength]).toEqual([
      MOTIVO_MINIMO,
      MOTIVO_MAXIMO,
    ]);
  });
});

describe('erroNoArquivo', () => {
  it('usa o limite da rota de envio da API', () => {
    const contrato = JSON.parse(
      readFileSync(
        new URL('../../../backend/openapi.json', import.meta.url),
        'utf8',
      ),
    );
    const { description } =
      contrato.paths['/acervo/{identificador}/arquivo'].post.responses['413'];
    expect(description).toBe(`Arquivo maior que ${ARQUIVO_MAXIMO_MB} MB`);
  });

  it('recusa vazio e maior que o limite', () => {
    expect(erroNoArquivo({ size: 0 })).toBeDefined();
    expect(erroNoArquivo({ size: ARQUIVO_MAXIMO_BYTES + 1 })).toBeDefined();
    expect(erroNoArquivo({ size: 1024 })).toBeUndefined();
  });
});

describe('estadoDe', () => {
  const base: EstadoNoIndice = {
    situacao: 'indexado',
    motivo: null,
    paginas: 3,
    trechos: 9,
    suspenso: false,
    foraDeVigencia: false,
    naFila: false,
    arquivo: 'MTPREV-DOC-02.pdf',
    coletadoEm: null,
    indexadoEm: null,
  };

  it('mostra a suspensão antes da fila e a fila antes do índice', () => {
    expect(estadoDe(base)).toBe('na_busca');
    expect(estadoDe({ ...base, naFila: true })).toBe('na_fila');
    expect(estadoDe({ ...base, naFila: true, suspenso: true })).toBe(
      'suspenso',
    );
    expect(estadoDe({ ...base, situacao: 'pendente' })).toBe('pendente');
  });

  it('documento indexado e revogado não aparece como na busca', () => {
    const fora = { ...base, foraDeVigencia: true };
    expect(estadoDe(fora)).toBe('sem_vigencia');
    expect(estadoDe({ ...fora, naFila: true })).toBe('sem_vigencia');
    expect(estadoDe({ ...fora, suspenso: true })).toBe('suspenso');
  });
});

describe('filtro da lista', () => {
  const doc = (identificador: string, titulo: string, suspenso = false) => ({
    documento: {
      identificador,
      titulo,
      orgao: 'MTPrev',
      tipo: 'Portaria',
      formato: 'pdf',
      url: 'https://www.mtprev.mt.gov.br',
      dataPublicacao: null,
      dataAcesso: '2026-05-01',
      versao: null,
      vigencia: null,
      servicosRelacionados: [],
      finalidade: 'Teste',
    },
    estado: {
      situacao: 'indexado' as const,
      motivo: null,
      paginas: 1,
      trechos: 1,
      suspenso,
      foraDeVigencia: false,
      naFila: false,
      arquivo: null,
      coletadoEm: null,
      indexadoEm: null,
    },
    pendenteNaCuradoria: null,
    recorte: false,
    recebeArquivo: true,
  });

  it('busca sem acento no título e filtra pelo estado', () => {
    const docs = [
      doc('MTPREV-DOC-02', 'Pensão por morte'),
      doc('MTPREV-DOC-03', 'Aposentadoria', true),
    ];
    const f = filtroDaUrl({ busca: 'pensao' });
    expect(filtrar(docs, f).map((d) => d.documento.identificador)).toEqual([
      'MTPREV-DOC-02',
    ]);
    expect(
      filtrar(docs, filtroDaUrl({ estado: 'suspenso' })).map(
        (d) => d.documento.identificador,
      ),
    ).toEqual(['MTPREV-DOC-03']);
  });

  it('volta ao padrão com o que não reconhece e a URL só leva o que foge dele', () => {
    const f = filtroDaUrl({
      estado: 'qualquer',
      pagina: '-2',
      por_pagina: '7',
    });
    expect(f).toEqual(FILTRO_PADRAO);
    expect(urlDaLista(f)).toBe('/painel/acervo');
    expect(urlDaLista({ ...f, estado: 'pendente', pagina: 2 })).toBe(
      '/painel/acervo?estado=pendente&pagina=2',
    );
  });
});
