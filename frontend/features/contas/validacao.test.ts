import { describe, expect, it } from 'vitest';

import { validarConta } from './validacao';

describe('validarConta', () => {
  it('normaliza o login para minúsculas', () => {
    expect(
      validarConta({
        nome: ' Maria Fictícia ',
        login: ' Maria.Silva ',
        perfil: 'atendente',
      }),
    ).toEqual({
      ok: true,
      dados: {
        nome: 'Maria Fictícia',
        login: 'maria.silva',
        perfil: 'atendente',
      },
    });
  });

  it('recusa login com acento ou espaço e perfil que não existe', () => {
    const r = validarConta({
      nome: 'Jo',
      login: 'joão silva',
      perfil: 'chefe',
    });
    expect(!r.ok && Object.keys(r.erros).sort()).toEqual([
      'login',
      'nome',
      'perfil',
    ]);
  });
});
