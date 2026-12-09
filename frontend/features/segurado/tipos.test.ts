import { describe, expect, it } from 'vitest';

import { destinoNaArea } from './tipos';

describe('destinoNaArea', () => {
  it('volta ao pedido que a pessoa tinha aberto', () => {
    expect(destinoNaArea('/minha-area/pedidos/MTP-2026-000001')).toBe(
      '/minha-area/pedidos/MTP-2026-000001',
    );
  });

  it('sem link, fora da área ou na própria entrada, vai ao início da área', () => {
    expect(destinoNaArea(undefined)).toBe('/minha-area');
    expect(destinoNaArea('https://outro.site/minha-area/x')).toBe(
      '/minha-area',
    );
    expect(destinoNaArea('/painel/solicitacoes')).toBe('/minha-area');
    expect(destinoNaArea('/minha-area-falsa')).toBe('/minha-area');
    expect(destinoNaArea('/minha-area/entrar?volta=x')).toBe('/minha-area');
  });
});
