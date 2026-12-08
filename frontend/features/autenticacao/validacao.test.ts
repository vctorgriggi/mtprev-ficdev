import { describe, expect, it } from 'vitest';

import { validarTrocaSenha } from './validacao';

describe('validarTrocaSenha', () => {
  it('aceita senha nova longa, diferente e confirmada', () => {
    expect(
      validarTrocaSenha({
        atual: 'ABCD-EFGH-JKMN-PQRS',
        nova: 'uma-senha-bem-longa',
        confirmacao: 'uma-senha-bem-longa',
      }),
    ).toEqual({ ok: true });
  });

  it('aponta cada problema no seu campo', () => {
    const r = validarTrocaSenha({ atual: '', nova: 'curta', confirmacao: 'x' });
    expect(!r.ok && Object.keys(r.erros).sort()).toEqual([
      'atual',
      'confirmacao',
      'nova',
    ]);
  });

  it('recusa repetir a senha atual', () => {
    const r = validarTrocaSenha({
      atual: 'mesma-senha-longa',
      nova: 'mesma-senha-longa',
      confirmacao: 'mesma-senha-longa',
    });
    expect(!r.ok && r.erros.nova).toMatch(/diferente/);
  });
});
