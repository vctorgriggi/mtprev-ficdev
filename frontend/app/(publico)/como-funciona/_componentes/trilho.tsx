'use client';

import { motion } from 'motion/react';

import { caminhoSvg, type Ponto } from './dados';
import {
  comprimento,
  type Desenho,
  encurtar,
  ponta,
  type Pulso,
} from './geometria';

const SUAVE = [0.65, 0, 0.35, 1] as const;

/** O desfoque do brilho. Em coordenadas do desenho: uma linha reta não tem altura, e o filtro
 * medido pela própria linha sumiria com ela. */
export function FiltroDoBrilho() {
  return (
    <filter
      id="cf-brilho"
      filterUnits="userSpaceOnUse"
      x={-50}
      y={-50}
      width={1200}
      height={650}
    >
      <feGaussianBlur stdDeviation={4} />
    </filter>
  );
}

/** Uma ligação ativa: a linha se desenha, a ponta aparece no fim e, se houver pulso, um brilho
 * corre por ela. Sem `desenho`, aparece pronta. */
export function Trilho({
  pontos,
  cor,
  desenho,
  pulso,
  suavizarPulso,
  espessura = 3.5,
}: {
  pontos: readonly Ponto[];
  cor: string;
  desenho?: Desenho;
  pulso?: Pulso;
  suavizarPulso?: boolean;
  espessura?: number;
}) {
  const { x, y, angulo } = ponta(pontos);
  const total = comprimento(pontos);
  const cauda = Math.min(48, total * 0.55);
  const folga = 16;
  const pulsar = (largura: number, traco: string, opacidade: number) =>
    pulso && (
      <motion.path
        d={caminhoSvg(pontos)}
        fill="none"
        strokeLinecap="round"
        strokeWidth={largura}
        strokeDasharray={`${cauda} ${total + cauda + 2 * folga}`}
        opacity={opacidade}
        filter={largura > 6 ? 'url(#cf-brilho)' : undefined}
        style={{ stroke: traco }}
        initial={{ strokeDashoffset: cauda + folga }}
        animate={{ strokeDashoffset: -total - folga }}
        transition={{
          duration: pulso.duracao,
          delay: pulso.atraso,
          repeat: Infinity,
          repeatDelay: pulso.intervalo,
          ease: suavizarPulso ? 'easeInOut' : 'linear',
        }}
      />
    );

  return (
    <g>
      <motion.path
        d={caminhoSvg(encurtar(pontos, 8))}
        fill="none"
        strokeWidth={espessura}
        strokeLinejoin="round"
        style={{ stroke: cor }}
        initial={desenho ? { pathLength: 0 } : false}
        animate={{ pathLength: 1 }}
        transition={
          desenho && {
            duration: desenho.duracao,
            delay: desenho.atraso,
            ease: SUAVE,
          }
        }
      />
      <g transform={`translate(${x} ${y}) rotate(${angulo})`}>
        <motion.path
          d="M-13,-7L0,0L-13,7Z"
          strokeWidth={1.5}
          strokeLinejoin="round"
          style={{ fill: cor, stroke: cor }}
          initial={desenho ? { opacity: 0, x: -8 } : false}
          animate={{ opacity: 1, x: 0 }}
          transition={
            desenho && {
              duration: 0.25,
              delay: desenho.atraso + desenho.duracao * 0.8,
              ease: 'easeOut',
            }
          }
        />
      </g>
      {pulsar(14, cor, 0.7)}
      {pulsar(3, `color-mix(in srgb, ${cor} 35%, white)`, 1)}
    </g>
  );
}

/** Um halo que respira em volta da caixa ativa. */
export function Brilho({
  x,
  y,
  w,
  h,
  cor,
}: {
  x: number;
  y: number;
  w: number;
  h: number;
  cor: string;
}) {
  return (
    <motion.rect
      x={x}
      y={y}
      width={w}
      height={h}
      rx={12}
      fill="none"
      strokeWidth={10}
      filter="url(#cf-brilho)"
      style={{ stroke: cor }}
      initial={{ opacity: 0 }}
      animate={{ opacity: 0.6 }}
      transition={{
        duration: 1.4,
        repeat: Infinity,
        repeatType: 'reverse',
        ease: 'easeInOut',
      }}
    />
  );
}
