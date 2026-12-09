import { describe, expect, it } from 'vitest';

import { validarEntrada } from './validacao';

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
