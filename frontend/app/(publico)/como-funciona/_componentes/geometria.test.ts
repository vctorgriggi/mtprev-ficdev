import { describe, expect, it } from 'vitest';

import { agendar, comprimento, encurtar, ponta } from './geometria';

describe('geometria das setas', () => {
  it('mede o caminho somando os trechos', () => {
    expect(
      comprimento([
        [0, 0],
        [30, 0],
        [30, 40],
      ]),
    ).toBe(70);
  });

  it('recua só o último trecho', () => {
    expect(
      encurtar(
        [
          [0, 0],
          [30, 0],
          [30, 40],
        ],
        10,
      ),
    ).toEqual([
      [0, 0],
      [30, 0],
      [30, 30],
    ]);
  });

  it('aponta na direção do último trecho', () => {
    expect(
      ponta([
        [0, 0],
        [0, 50],
      ]),
    ).toEqual({ x: 0, y: 50, angulo: 90 });
    expect(
      ponta([
        [50, 0],
        [0, 0],
      ]).angulo,
    ).toBe(180);
  });

  it('desenha em sequência e o brilho começa depois do último desenho', () => {
    const { desenhos, pulsos } = agendar([100, 400]);
    expect(desenhos[1].atraso).toBeGreaterThan(desenhos[0].atraso);
    const fim = desenhos[1].atraso + desenhos[1].duracao;
    expect(pulsos[0].atraso).toBeGreaterThanOrEqual(fim);
    expect(pulsos[1].atraso).toBeCloseTo(pulsos[0].atraso + pulsos[0].duracao);
  });

  it('todas as ligações recomeçam o brilho no mesmo ciclo', () => {
    const { pulsos } = agendar([60, 250, 120]);
    const ciclos = pulsos.map((p) => p.duracao + p.intervalo);
    expect(new Set(ciclos.map((c) => c.toFixed(6))).size).toBe(1);
  });
});
