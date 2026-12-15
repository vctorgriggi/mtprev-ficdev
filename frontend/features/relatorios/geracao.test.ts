import { describe, expect, it } from 'vitest';

import { GERACAO, novaGeracao } from './tipos';

describe('novaGeracao', () => {
  it('sai no formato que a API aceita, e cada uma é outra', () => {
    const a = novaGeracao();
    expect(a).toMatch(GERACAO);
    expect(novaGeracao()).not.toBe(a);
  });
});
