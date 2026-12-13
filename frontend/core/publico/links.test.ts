import { describe, expect, it } from 'vitest';

import { destinoDoPedido } from './links';

describe('destinoDoPedido', () => {
  it('dentro da área, o pedido é o da conta', () => {
    expect(destinoDoPedido('/minha-area')).toBe('/minha-area/novo-pedido');
    expect(destinoDoPedido('/minha-area/pedidos/MTP-2026-000001')).toBe(
      '/minha-area/novo-pedido',
    );
  });

  it('fora da área, na entrada dela ou sem rota, é o pedido do site', () => {
    expect(destinoDoPedido('/')).toBe('/solicitar');
    expect(destinoDoPedido('/minha-area/entrar')).toBe('/solicitar');
    expect(destinoDoPedido(null)).toBe('/solicitar');
  });
});
