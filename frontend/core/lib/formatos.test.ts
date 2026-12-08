import { describe, expect, it } from 'vitest';

import { dataHora, ouTraco, TRACO } from './formatos';

describe('formatos', () => {
  it('mostra a hora de Cuiabá, não a do servidor', () => {
    expect(dataHora('2026-12-08T03:30:00Z')).toBe('07/12/2026, 23:30');
  });

  it('troca vazio por traço', () => {
    expect(ouTraco(null)).toBe(TRACO);
    expect(ouTraco('  ')).toBe(TRACO);
    expect(ouTraco(0)).toBe('0');
  });
});
