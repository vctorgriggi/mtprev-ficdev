import {
  getRedirectUrl,
  getRewrittenUrl,
  isRewrite,
} from 'next/experimental/testing/server';
import { NextRequest } from 'next/server';
import { describe, expect, it } from 'vitest';

import { proxy } from './proxy';

const pedir = (caminho: string, cookie?: string) =>
  proxy(
    new NextRequest(`http://localhost${caminho}`, {
      headers: cookie ? { cookie } : {},
    }),
  );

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

describe('proxy do painel', () => {
  it('sem cookie de sessão, manda para a entrada', () => {
    expect(getRedirectUrl(pedir('/painel'))).toBe(
      'http://localhost/painel/entrar',
    );
    expect(getRedirectUrl(pedir('/painel/solicitacoes/MTP-2026-000001'))).toBe(
      'http://localhost/painel/entrar?volta=%2Fpainel%2Fsolicitacoes%2FMTP-2026-000001',
    );
  });

  it('guarda a busca do link aberto', () => {
    expect(getRedirectUrl(pedir('/painel/solicitacoes?aba=respondidas'))).toBe(
      'http://localhost/painel/entrar?volta=%2Fpainel%2Fsolicitacoes%3Faba%3Drespondidas',
    );
  });

  it('a entrada abre sem sessão', () => {
    expect(getRedirectUrl(pedir('/painel/entrar'))).toBeNull();
  });

  it('com cookie, segue; quem valida a sessão é a API', () => {
    expect(
      getRedirectUrl(pedir('/painel', 'mtprev_sessao=qualquer')),
    ).toBeNull();
  });
});
