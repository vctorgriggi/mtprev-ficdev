import { describe, expect, it } from 'vitest';

import { destinoAposEntrar } from './tipos';

describe('destinoAposEntrar', () => {
  it('volta ao link aberto, com a busca', () => {
    expect(
      destinoAposEntrar('/painel/solicitacoes?aba=respondidas', 'atendente'),
    ).toBe('/painel/solicitacoes?aba=respondidas');
    expect(
      destinoAposEntrar('/painel/solicitacoes/MTP-2026-000001', 'auditor'),
    ).toBe('/painel/solicitacoes/MTP-2026-000001');
  });

  it('Minha conta vale para todo perfil', () => {
    expect(destinoAposEntrar('/painel/conta', 'gestor')).toBe('/painel/conta');
  });

  it('sem link, vai ao início do perfil', () => {
    expect(destinoAposEntrar(undefined, 'admin')).toBe('/painel/contas');
    expect(destinoAposEntrar('', 'admin')).toBe('/painel/contas');
  });

  it('área de outro perfil leva ao início', () => {
    expect(destinoAposEntrar('/painel/contas', 'atendente')).toBe(
      '/painel/solicitacoes',
    );
    expect(destinoAposEntrar('/painel/contas-x', 'admin')).toBe(
      '/painel/contas',
    );
  });

  it('nada fora do painel', () => {
    expect(destinoAposEntrar('https://exemplo.com/painel/', 'admin')).toBe(
      '/painel/contas',
    );
    expect(destinoAposEntrar('//exemplo.com/painel/contas', 'admin')).toBe(
      '/painel/contas',
    );
    expect(destinoAposEntrar('/servicos', 'atendente')).toBe(
      '/painel/solicitacoes',
    );
  });
});
