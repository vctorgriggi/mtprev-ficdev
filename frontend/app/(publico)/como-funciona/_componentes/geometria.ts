import type { Ponto } from './dados';

/** Contas das setas animadas: comprimento, ponta e quando cada ligação se desenha e brilha. */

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

export type Desenho = { atraso: number; duracao: number };
export type Pulso = { atraso: number; duracao: number; intervalo: number };

const VELOCIDADE_DO_DESENHO = 520;
const VELOCIDADE_DO_PULSO = 340;

/** As ligações de um passo se desenham uma depois da outra; depois um brilho percorre todas, em
 * sequência, e recomeça junto: cada uma espera as outras passarem (`intervalo`). */
export function agendar(comprimentos: readonly number[]): {
  desenhos: Desenho[];
  pulsos: Pulso[];
} {
  const desenhos: Desenho[] = [];
  let t = 0;
  for (const c of comprimentos) {
    const duracao = Math.min(0.65, Math.max(0.35, c / VELOCIDADE_DO_DESENHO));
    desenhos.push({ atraso: t, duracao });
    t += duracao - 0.08;
  }
  const inicio = t + 0.25;
  const duracoes = comprimentos.map((c) =>
    Math.max(0.3, c / VELOCIDADE_DO_PULSO),
  );
  const ciclo = duracoes.reduce((a, b) => a + b, 0) + 0.7;
  let atraso = inicio;
  const pulsos = duracoes.map((duracao) => {
    const p = { atraso, duracao, intervalo: ciclo - duracao };
    atraso += duracao;
    return p;
  });
  return { desenhos, pulsos };
}
