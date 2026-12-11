import { beforeEach, describe, expect, it, vi } from 'vitest';

const { lerConsulta, enviarComplementacao } = vi.hoisted(() => ({
  lerConsulta: vi.fn(),
  enviarComplementacao: vi.fn(),
}));

vi.mock('next/cache', () => ({ refresh: vi.fn() }));
vi.mock('next/headers', () => ({ headers: vi.fn() }));
vi.mock('next/navigation', () => ({ redirect: vi.fn() }));
vi.mock('./acompanhamento', () => ({
  lerConsulta,
  gravarConsulta: vi.fn(),
  apagarConsulta: vi.fn(),
}));
vi.mock('./api', () => ({ enviarComplementacao }));

const { complementarPedidoNaConversa } = await import('./acoes');

const resposta = (campos: Record<string, string>) => {
  const form = new FormData();
  form.set(
    'texto',
    'Trabalhei na Seduc de 2001 a 2015, no cargo de professor.',
  );
  for (const [nome, valor] of Object.entries(campos)) form.set(nome, valor);
  return form;
};

describe('complementarPedidoNaConversa', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    // O cookie da consulta só vale em /acompanhar: a conversa não pode depender dele.
    lerConsulta.mockResolvedValue(null);
    enviarComplementacao.mockResolvedValue({ ok: true, dados: undefined });
  });

  it('envia com o protocolo e o código da consulta feita na conversa', async () => {
    expect(
      await complementarPedidoNaConversa(
        {},
        resposta({ protocolo: 'MTP-2026-000024', codigo: 'ZRBH-92AV' }),
      ),
    ).toEqual({ enviada: true });
    expect(enviarComplementacao).toHaveBeenCalledWith(
      { protocolo: 'MTP-2026-000024', codigo: 'ZRBH-92AV' },
      expect.objectContaining({ anexos: [] }),
    );
  });

  it('sem protocolo e código válidos, não envia e devolve o texto', async () => {
    const estado = await complementarPedidoNaConversa(
      {},
      resposta({ protocolo: 'MTP-2026-000024' }),
    );
    expect(estado.enviada).toBeUndefined();
    expect(estado.erro).toMatch(/consulte o pedido de novo/);
    expect(estado.texto).toMatch(/Seduc/);
    expect(enviarComplementacao).not.toHaveBeenCalled();
  });
});
