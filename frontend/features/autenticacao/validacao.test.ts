import { readFileSync } from 'node:fs';

import { describe, expect, it } from 'vitest';

import {
  erroNoNome,
  SENHA_MAXIMA,
  SENHA_MINIMA,
  validarTrocaSenha,
} from './validacao';

describe('limites da senha', () => {
  // `trocarSenha` lê todo 422 da API como "senha atual errada": vale só enquanto a tela barra
  // antes tudo o que o esquema da API recusa.
  it('são os do esquema TrocaSenha da API', () => {
    const contrato = JSON.parse(
      readFileSync(
        new URL('../../../backend/openapi.json', import.meta.url),
        'utf8',
      ),
    );
    const nova = contrato.components.schemas.TrocaSenha.properties.nova;
    expect([nova.minLength, nova.maxLength]).toEqual([
      SENHA_MINIMA,
      SENHA_MAXIMA,
    ]);
  });

  it('recusa senha nova acima do máximo', () => {
    const longa = 'x'.repeat(SENHA_MAXIMA + 1);
    expect(
      validarTrocaSenha({ atual: 'a-atual', nova: longa, confirmacao: longa }),
    ).toEqual({ ok: false, erros: { nova: 'Use no máximo 200 caracteres.' } });
  });
});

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

describe('erroNoNome', () => {
  it('aceita nome com espaços em volta e recusa curto ou longo demais', () => {
    expect(erroNoNome('  Ana Fictícia  ')).toBeNull();
    expect(erroNoNome(' A ')).toMatch(/completo/);
    expect(erroNoNome('a'.repeat(121))).toMatch(/120/);
  });
});
