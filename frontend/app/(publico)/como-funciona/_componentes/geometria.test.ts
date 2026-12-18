import { describe, expect, it } from 'vitest';

import {
  caminhoArredondado,
  comprimento,
  encurtar,
  ponta,
  posicaoDoRotulo,
} from './geometria';

describe('geometria dos diagramas', () => {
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

  it('arredonda a quina sem passar da metade do trecho curto', () => {
    expect(
      caminhoArredondado(
        [
          [0, 0],
          [100, 0],
          [100, 100],
        ],
        10,
      ),
    ).toBe('M0,0 L90,0 Q100,0 100,10 L100,100');
    expect(
      caminhoArredondado(
        [
          [0, 0],
          [8, 0],
          [8, 100],
        ],
        10,
      ),
    ).toBe('M0,0 L4,0 Q8,0 8,4 L8,100');
  });

  it('põe o rótulo acima de trecho horizontal curto e sobre os outros', () => {
    expect(
      posicaoDoRotulo([
        [0, 50],
        [80, 50],
      ]),
    ).toEqual({ x: 40, y: 50, lado: 'acima' });
    expect(
      posicaoDoRotulo([
        [0, 0],
        [0, 60],
        [200, 60],
      ]),
    ).toEqual({
      x: 100,
      y: 60,
      lado: 'sobre',
    });
  });

  it('respeita trecho, lado e ponto escolhidos', () => {
    const pontos = [
      [0, 0],
      [0, 100],
      [50, 100],
    ] as const;
    expect(posicaoDoRotulo(pontos, { trecho: 1, lado: 'abaixo' })).toEqual({
      x: 25,
      y: 100,
      lado: 'abaixo',
    });
    expect(posicaoDoRotulo(pontos, { em: [7, 9], lado: 'direita' })).toEqual({
      x: 7,
      y: 9,
      lado: 'direita',
    });
  });
});
