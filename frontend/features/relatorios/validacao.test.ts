import { describe, expect, it } from 'vitest';

import {
  erroNaJustificativa,
  erroNoTexto,
  periodoDoFormulario,
} from './validacao';

describe('decisão sobre o relatório', () => {
  it('aprovar dispensa justificativa', () => {
    expect(erroNaJustificativa('aprovar', '')).toBeNull();
  });

  it('reprovar e pedir correção exigem o motivo, como a API', () => {
    expect(erroNaJustificativa('reprovar', '   ')).toMatch(/motivo/);
    expect(erroNaJustificativa('solicitar_correcao', '')).toMatch(/corrigir/);
    expect(erroNaJustificativa('reprovar', 'x'.repeat(2001))).toMatch(/2.000/);
    expect(erroNaJustificativa('reprovar', 'Falta a satisfação.')).toBeNull();
  });
});

describe('texto editado', () => {
  it('recusa vazio e o que passa do limite da API', () => {
    expect(erroNoTexto('  ')).not.toBeNull();
    expect(erroNoTexto('x'.repeat(8001))).toMatch(/8.000/);
    expect(erroNoTexto('## Escopo')).toBeNull();
  });
});

describe('período do formulário', () => {
  it('vira o primeiro dia de cada mês, e vazio é sem limite', () => {
    expect(periodoDoFormulario('2026-07', '2026-08')).toEqual({
      ok: true,
      de: '2026-07-01',
      ate: '2026-08-01',
    });
    expect(periodoDoFormulario('', '')).toEqual({
      ok: true,
      de: null,
      ate: null,
    });
  });

  it('recusa mês invertido ou inválido', () => {
    expect(periodoDoFormulario('2026-09', '2026-08')).toMatchObject({
      ok: false,
    });
    expect(periodoDoFormulario('2026-13', '')).toMatchObject({ ok: false });
  });
});
