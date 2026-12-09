import { readFileSync } from 'node:fs';

import { describe, expect, it } from 'vitest';

import {
  COMENTARIO_MAXIMO,
  erroNaAvaliacao,
  validarEntrada,
} from './validacao';

describe('validarEntrada', () => {
  it('aceita o CPF com pontos e traço e manda só os números', () => {
    expect(validarEntrada({ cpf: '000.000.001-01', senha: 'x' })).toEqual({
      ok: true,
      dados: { cpf: '00000000101', senha: 'x' },
    });
  });

  it('recusa CPF incompleto ou senha vazia', () => {
    expect(validarEntrada({ cpf: '000.000.001', senha: 'x' }).ok).toBe(false);
    expect(validarEntrada({ cpf: '00000000101', senha: '' }).ok).toBe(false);
  });
});

describe('erroNaAvaliacao', () => {
  it('exige uma nota da escala', () => {
    expect(erroNaAvaliacao('', '')).not.toBeNull();
    expect(erroNaAvaliacao('10', '')).not.toBeNull();
    expect(erroNaAvaliacao('bom', '')).toBeNull();
  });

  it('limita o comentário como o esquema NovaAvaliacao da API', () => {
    const contrato = JSON.parse(
      readFileSync(
        new URL('../../../backend/openapi.json', import.meta.url),
        'utf8',
      ),
    );
    const campo =
      contrato.components.schemas.NovaAvaliacao.properties.comentario;
    const maximo = campo.anyOf.find(
      (t: { type: string }) => t.type === 'string',
    ).maxLength;
    expect(maximo).toBe(COMENTARIO_MAXIMO);
    expect(erroNaAvaliacao('bom', 'a'.repeat(COMENTARIO_MAXIMO))).toBeNull();
    expect(
      erroNaAvaliacao('bom', 'a'.repeat(COMENTARIO_MAXIMO + 1)),
    ).not.toBeNull();
  });
});
