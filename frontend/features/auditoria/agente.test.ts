import { describe, expect, it } from 'vitest';

import { type PassoDoAgente, tempoDaRodada, tempoNaReproducao } from './agente';
import { paraExecucaoDoAgente } from './mapper';

const passo = (inicio: string, fim: string): PassoDoAgente => ({
  tipo: 'ficha',
  titulo: 'Consultou a ficha do serviço MTP03',
  detalhe: null,
  fontes: [],
  inicio,
  fim,
  duracaoMs: Date.parse(fim) - Date.parse(inicio),
  ok: true,
  tentativa: 1,
  modelo: null,
});

describe('o agente na ficha', () => {
  it('a reprodução mostra o passo instantâneo e não espera a chamada longa', () => {
    expect(tempoNaReproducao(12)).toBe(600);
    expect(tempoNaReproducao(1800)).toBe(1800);
    expect(tempoNaReproducao(25_000)).toBe(4000);
  });

  it('a rodada vai do primeiro início ao último fim', () => {
    expect(tempoDaRodada([])).toBeNull();
    expect(
      tempoDaRodada([
        passo('2026-12-14T12:00:01Z', '2026-12-14T12:00:09Z'),
        passo('2026-12-14T12:00:00Z', '2026-12-14T12:00:02Z'),
      ]),
    ).toBe(9000);
  });

  it('o passo que não terminou bem chega marcado', () => {
    const execucao = paraExecucaoDoAgente({
      em_andamento: true,
      desde: '2026-12-14T12:00:00Z',
      agora: 'O agente está analisando o pedido',
      passos: [
        {
          tipo: 'erro',
          titulo: 'A proposta do agente falhou',
          detalhe: 'FalhaDoModelo',
          fontes: [],
          inicio: '2026-12-14T12:00:00Z',
          fim: '2026-12-14T12:00:01Z',
          duracao_ms: 1000,
          status: 'erro',
          tentativa: 1,
          modelo: null,
        },
      ],
    });
    expect(execucao.emAndamento).toBe(true);
    expect(execucao.passos[0]).toMatchObject({ ok: false, duracaoMs: 1000 });
  });
});
