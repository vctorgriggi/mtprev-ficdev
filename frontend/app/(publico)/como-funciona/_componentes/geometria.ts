import type { Ponto } from './dados';

/** Contas dos diagramas: comprimento, ponta da seta, cantos arredondados e onde vai o rótulo. */

export function comprimento(pontos: readonly Ponto[]): number {
  let total = 0;
  for (let i = 1; i < pontos.length; i++) {
    total += Math.hypot(
      pontos[i][0] - pontos[i - 1][0],
      pontos[i][1] - pontos[i - 1][1],
    );
  }
  return total;
}

/** Recua o fim do caminho, para a linha não passar da ponta da seta. */
export function encurtar(pontos: readonly Ponto[], recuo: number): Ponto[] {
  const n = pontos.length;
  const [x0, y0] = pontos[n - 2];
  const [x1, y1] = pontos[n - 1];
  const segmento = Math.hypot(x1 - x0, y1 - y0);
  if (segmento <= recuo) return [...pontos];
  const t = (segmento - recuo) / segmento;
  return [...pontos.slice(0, -1), [x0 + (x1 - x0) * t, y0 + (y1 - y0) * t]];
}

/** Onde a seta aponta: o último ponto e o ângulo do último trecho, em graus. */
export function ponta(pontos: readonly Ponto[]): {
  x: number;
  y: number;
  angulo: number;
} {
  const [x0, y0] = pontos[pontos.length - 2];
  const [x, y] = pontos[pontos.length - 1];
  return { x, y, angulo: (Math.atan2(y - y0, x - x0) * 180) / Math.PI };
}

/** Caminho SVG com as quinas arredondadas; o raio encolhe em trecho curto. */
export function caminhoArredondado(
  pontos: readonly Ponto[],
  raio = 10,
): string {
  const partes = [`M${pontos[0][0]},${pontos[0][1]}`];
  for (let i = 1; i < pontos.length - 1; i++) {
    const [ax, ay] = pontos[i - 1];
    const [bx, by] = pontos[i];
    const [cx, cy] = pontos[i + 1];
    const antes = Math.hypot(bx - ax, by - ay);
    const depois = Math.hypot(cx - bx, cy - by);
    const r = Math.min(raio, antes / 2, depois / 2);
    const x1 = bx - ((bx - ax) / antes) * r;
    const y1 = by - ((by - ay) / antes) * r;
    const x2 = bx + ((cx - bx) / depois) * r;
    const y2 = by + ((cy - by) / depois) * r;
    partes.push(`L${x1},${y1}`, `Q${bx},${by} ${x2},${y2}`);
  }
  const [xf, yf] = pontos[pontos.length - 1];
  partes.push(`L${xf},${yf}`);
  return partes.join(' ');
}

export type Lado = 'acima' | 'abaixo' | 'esquerda' | 'direita' | 'sobre';
export type PosicaoDoRotulo = { trecho?: number; lado?: Lado; em?: Ponto };

const CURTO = 120;

/** Onde fica o rótulo: no meio do trecho mais longo (ou do escolhido). Em trecho horizontal curto
 * vai acima da linha, para não cobrir a seta; nos outros, sobre ela. */
export function posicaoDoRotulo(
  pontos: readonly Ponto[],
  posicao: PosicaoDoRotulo = {},
): { x: number; y: number; lado: Lado } {
  if (posicao.em) {
    return {
      x: posicao.em[0],
      y: posicao.em[1],
      lado: posicao.lado ?? 'sobre',
    };
  }
  let escolhido = posicao.trecho ?? 0;
  if (posicao.trecho === undefined) {
    let maior = -1;
    for (let i = 0; i < pontos.length - 1; i++) {
      const c = comprimento([pontos[i], pontos[i + 1]]);
      if (c > maior) {
        maior = c;
        escolhido = i;
      }
    }
  }
  const [ax, ay] = pontos[escolhido];
  const [bx, by] = pontos[escolhido + 1];
  const horizontal = ay === by;
  const curto = Math.abs(bx - ax) < CURTO;
  return {
    x: (ax + bx) / 2,
    y: (ay + by) / 2,
    lado: posicao.lado ?? (horizontal && curto ? 'acima' : 'sobre'),
  };
}
