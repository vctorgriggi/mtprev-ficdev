import { describe, expect, it } from 'vitest';

import { FLUXOS } from './dados';
import { passoVisivel } from './reproducao';

describe('passoVisivel', () => {
  it('volta ao primeiro passo na troca de fluxo', () => {
    expect(passoVisivel(7, 5, true)).toBe(0);
  });

  it('nunca passa do último passo do fluxo', () => {
    expect(passoVisivel(7, 5, false)).toBe(4);
  });

  it('do último passo do fluxo mais longo, cai num passo que existe no mais curto', () => {
    const longo = Math.max(...FLUXOS.map((f) => f.passos.length));
    for (const f of FLUXOS) {
      const p = passoVisivel(longo - 1, f.passos.length, false);
      expect(f.passos[p], f.id).toBeDefined();
    }
  });
});
