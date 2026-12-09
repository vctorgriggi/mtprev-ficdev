import { afterEach, describe, expect, it, vi } from 'vitest';

import { chamarApi, ESPERA_MAXIMA_MS } from './cliente';

afterEach(() => {
  vi.unstubAllGlobals();
});

describe('chamarApi', () => {
  it('corpo que não é JSON vira falha, não exceção', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn(
        async () => new Response('<html>Bad Gateway</html>', { status: 200 }),
      ),
    );
    const r = await chamarApi('/servicos');
    expect(r).toEqual({
      ok: false,
      falha: expect.objectContaining({ tipo: 'indisponivel' }),
    });
  });

  it('API que não responde é abandonada no limite e vira falha', async () => {
    vi.useFakeTimers({ toFake: ['setTimeout'] });
    const espera = vi.fn(
      (_: string, init?: RequestInit) =>
        new Promise<Response>((_, rejeitar) =>
          init?.signal?.addEventListener('abort', () =>
            rejeitar(init.signal?.reason),
          ),
        ),
    );
    vi.stubGlobal('fetch', espera);
    const timeout = vi
      .spyOn(AbortSignal, 'timeout')
      .mockImplementation((ms: number) => {
        const c = new AbortController();
        setTimeout(
          () => c.abort(new DOMException('tempo', 'TimeoutError')),
          ms,
        );
        return c.signal;
      });
    const pendente = chamarApi('/orientacao');
    await vi.advanceTimersByTimeAsync(ESPERA_MAXIMA_MS);
    expect(await pendente).toEqual({
      ok: false,
      falha: expect.objectContaining({ tipo: 'indisponivel' }),
    });
    timeout.mockRestore();
    vi.useRealTimers();
  });
});
