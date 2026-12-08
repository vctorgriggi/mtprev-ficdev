import { getRewrittenUrl, isRewrite } from 'next/experimental/testing/server';
import { NextRequest } from 'next/server';
import { describe, expect, it } from 'vitest';

import { proxy } from './proxy';

const pedir = (caminho: string) =>
  proxy(new NextRequest(`http://localhost${caminho}`));

describe('proxy de /servicos/:codigo', () => {
  it('deixa passar código do catálogo', () => {
    expect(isRewrite(pedir('/servicos/MTP03'))).toBe(false);
  });

  it('manda código desconhecido para a 404', () => {
    const resposta = pedir('/servicos/XYZ');
    expect(isRewrite(resposta)).toBe(true);
    expect(getRewrittenUrl(resposta)).toBe('http://localhost/_not-found');
  });

  it('não aceita código em minúsculas', () => {
    expect(isRewrite(pedir('/servicos/mtp03'))).toBe(true);
  });
});
