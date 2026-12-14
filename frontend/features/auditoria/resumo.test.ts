import { describe, expect, it } from 'vitest';

import { dolares, duracao, resumir } from './resumo';
import type { Execucao } from './tipos';

const execucao = (mudancas: Partial<Execucao>): Execucao => ({
  id: 1,
  etapa: 'agente.propor',
  ferramenta: null,
  ator: 'agente',
  responsavel: null,
  modelo: null,
  versaoPrompt: null,
  fontes: [],
  inicio: '2026-12-10T12:00:00Z',
  duracaoMs: 1000,
  tentativa: 1,
  status: 'ok',
  erro: null,
  tokensEntrada: null,
  tokensSaida: null,
  custoUsd: null,
  hashEntrada: null,
  hashSaida: null,
  ...mudancas,
});

describe('resumo da trilha', () => {
  it('soma tokens e custo e conta o que não terminou bem', () => {
    const r = resumir([
      execucao({ tokensEntrada: 9000, tokensSaida: 700, custoUsd: '0.0120' }),
      execucao({ status: 'erro', tokensEntrada: 1000, custoUsd: '0.0030' }),
      execucao({ status: 'abortado', etapa: 'worker.entregar' }),
    ]);
    expect(r).toEqual({
      execucoes: 3,
      semSucesso: 2,
      tokensEntrada: 10_000,
      tokensSaida: 700,
      custoUsd: expect.closeTo(0.015, 6) as number,
    });
  });

  it('sem custo registrado, o custo é nulo, não zero', () => {
    expect(resumir([execucao({})]).custoUsd).toBeNull();
    expect(resumir([]).execucoes).toBe(0);
  });
});

describe('formatos da trilha', () => {
  it('duração na unidade que se lê', () => {
    expect(duracao(850)).toBe('850 ms');
    expect(duracao(12_340)).toBe('12,3 s');
    expect(duracao(125_000)).toBe('2 min 05 s');
  });

  it('custo em dólar com frações de centavo', () => {
    expect(dolares(0.0123).replace(/\s/g, ' ')).toBe('US$ 0,0123');
    expect(dolares(1.5).replace(/\s/g, ' ')).toBe('US$ 1,50');
  });
});
