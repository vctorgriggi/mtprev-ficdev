'use client';

import { motion } from 'motion/react';
import type { CSSProperties } from 'react';

import type { Ponto } from './dados';
import {
  caminhoArredondado,
  encurtar,
  type Lado,
  ponta,
  type PosicaoDoRotulo,
  posicaoDoRotulo,
} from './geometria';

export type CaixaDoDiagrama = {
  id: string;
  x: number;
  y: number;
  w: number;
  h: number;
  titulo: string;
  sub?: string;
  /** Cor da barrinha à esquerda; sem ela, o texto fica centralizado. */
  marca?: string;
  grupo?: boolean;
  descricao?: string;
};

export type LigacaoDoDiagrama = {
  id: string;
  pontos: readonly Ponto[];
  rotulo: string;
  posicao?: PosicaoDoRotulo;
  duasMaos?: boolean;
};

export type EstadoDaCaixa = {
  modo: 'ativa' | 'vista' | 'normal' | 'apagada';
  cor?: string;
};

/** `ativa` se desenha e corre; `feita` aparece pronta. `pontos` no sentido percorrido. */
export type EstadoDaLigacao = {
  modo: 'ativa' | 'feita';
  cor: string;
  pontos: readonly Ponto[];
  ordem: number;
};

const SUAVE = [0.22, 1, 0.36, 1] as const;
const DESENHO = 0.55;
const INTERVALO = 0.18;
const RECUO = 7;

const DESLOCAMENTO: Record<Lado, string> = {
  sobre: 'translate(-50%, -50%)',
  acima: 'translate(-50%, calc(-100% - 6px))',
  abaixo: 'translate(-50%, 6px)',
  esquerda: 'translate(calc(-100% - 8px), -50%)',
  direita: 'translate(8px, -50%)',
};

function Ponta({ pontos, cor }: { pontos: readonly Ponto[]; cor: string }) {
  const { x, y, angulo } = ponta(pontos);
  return (
    <path
      d="M-8,-4.5 L0,0 L-8,4.5 Z"
      transform={`translate(${x} ${y}) rotate(${angulo})`}
      strokeLinejoin="round"
      strokeWidth={1}
      style={{ fill: cor, stroke: cor }}
    />
  );
}

function LinhaAtiva({
  estado,
  animar,
}: {
  estado: EstadoDaLigacao;
  animar: boolean;
}) {
  const d = caminhoArredondado(encurtar(estado.pontos, RECUO));
  const inicio = estado.ordem * INTERVALO;
  const espessura = estado.modo === 'ativa' ? 2 : 1.75;
  return (
    <g>
      <motion.path
        d={d}
        fill="none"
        strokeWidth={espessura}
        strokeLinecap="round"
        strokeLinejoin="round"
        style={{ stroke: estado.cor }}
        initial={animar ? { pathLength: 0 } : false}
        animate={{ pathLength: 1 }}
        transition={{ duration: DESENHO, delay: inicio, ease: SUAVE }}
      />
      <motion.g
        initial={animar ? { opacity: 0 } : false}
        animate={{ opacity: 1 }}
        transition={{ duration: 0.2, delay: inicio + DESENHO * 0.85 }}
      >
        <Ponta pontos={estado.pontos} cor={estado.cor} />
      </motion.g>
      {animar && (
        <motion.path
          d={d}
          fill="none"
          strokeWidth={espessura}
          strokeLinecap="round"
          strokeDasharray="1 13"
          style={{
            stroke: `color-mix(in srgb, ${estado.cor} 45%, var(--surface))`,
          }}
          initial={{ opacity: 0, strokeDashoffset: 0 }}
          animate={{ opacity: 1, strokeDashoffset: -14 }}
          transition={{
            opacity: { duration: 0.3, delay: inicio + DESENHO },
            strokeDashoffset: {
              duration: 0.45,
              ease: 'linear',
              repeat: Infinity,
            },
          }}
        />
      )}
    </g>
  );
}

function estiloDaCaixa(e: EstadoDaCaixa, c: CaixaDoDiagrama): CSSProperties {
  const base: CSSProperties = {
    left: c.x,
    top: c.y,
    width: c.w,
    height: c.h,
  };
  if (e.modo === 'ativa' && e.cor) {
    return {
      ...base,
      borderColor: e.cor,
      background: `color-mix(in srgb, ${e.cor} 8%, var(--surface))`,
      boxShadow: `0 0 0 4px color-mix(in srgb, ${e.cor} 15%, transparent)`,
    };
  }
  if (e.modo === 'vista') {
    return {
      ...base,
      borderColor: 'color-mix(in srgb, var(--text-muted) 55%, var(--border))',
    };
  }
  return { ...base, opacity: e.modo === 'apagada' ? 0.55 : 1 };
}

/** Diagrama de caixas e setas em tamanho fixo: o texto é HTML, sem a escala do SVG, e o quadro
 * rola de lado quando não cabe. */
export function Diagrama({
  largura,
  altura,
  rotulo,
  caixas,
  ligacoes,
  estadoDaCaixa,
  estadoDaLigacao,
  rotulos,
  chave,
  reduzido,
  aoEscolher,
}: {
  largura: number;
  altura: number;
  rotulo: string;
  caixas: readonly CaixaDoDiagrama[];
  ligacoes: readonly LigacaoDoDiagrama[];
  estadoDaCaixa: (id: string) => EstadoDaCaixa;
  estadoDaLigacao: (id: string) => EstadoDaLigacao | undefined;
  rotulos: 'sempre' | 'ativas';
  chave: string;
  reduzido: boolean;
  aoEscolher?: (id: string) => void;
}) {
  const algumaAtiva = ligacoes.some((l) => estadoDaLigacao(l.id));
  return (
    <div
      role="group"
      aria-label={rotulo}
      className="relative"
      style={{ width: largura, height: altura }}
    >
      {caixas
        .filter((c) => c.grupo)
        .map((c) => (
          <div
            key={c.id}
            className="absolute rounded-[14px] border border-dashed border-border bg-surface-muted px-3.5 pt-2.5 text-[12.5px] font-semibold tracking-wide text-text-muted uppercase"
            style={{ left: c.x, top: c.y, width: c.w, height: c.h }}
          >
            {c.titulo}
          </div>
        ))}

      <svg
        aria-hidden="true"
        width={largura}
        height={altura}
        className="pointer-events-none absolute inset-0 overflow-visible"
      >
        {ligacoes.map((l) => {
          const e = estadoDaLigacao(l.id);
          const opacidade = e ? 0 : algumaAtiva ? 0.45 : 0.85;
          return (
            <g
              key={l.id}
              style={{ opacity: opacidade, transition: 'opacity .35s' }}
            >
              <path
                d={caminhoArredondado(
                  encurtar(
                    l.duasMaos
                      ? encurtar([...l.pontos].reverse(), RECUO).reverse()
                      : l.pontos,
                    RECUO,
                  ),
                )}
                fill="none"
                strokeWidth={1.5}
                strokeLinejoin="round"
                style={{ stroke: 'var(--control-border)' }}
              />
              <Ponta pontos={l.pontos} cor="var(--control-border)" />
              {l.duasMaos && (
                <Ponta
                  pontos={[...l.pontos].reverse()}
                  cor="var(--control-border)"
                />
              )}
            </g>
          );
        })}
        {ligacoes.map((l) => {
          const e = estadoDaLigacao(l.id);
          if (!e) return null;
          const animar = e.modo === 'ativa' && !reduzido;
          return (
            <LinhaAtiva
              key={animar ? `${chave}-${l.id}` : `feita-${l.id}`}
              estado={e}
              animar={animar}
            />
          );
        })}
      </svg>

      {caixas
        .filter((c) => !c.grupo)
        .map((c) => {
          const e = estadoDaCaixa(c.id);
          const conteudo = (
            <>
              {c.marca && (
                <span
                  aria-hidden="true"
                  className="h-8 w-[3px] shrink-0 rounded-full"
                  style={{ background: c.marca }}
                />
              )}
              <span className={c.marca ? 'min-w-0' : 'min-w-0 flex-1'}>
                <span className="block text-[15px] leading-tight font-semibold text-text-strong">
                  {c.titulo}
                </span>
                {c.sub && (
                  <span className="mt-1 block text-[12.5px] leading-tight text-text-muted">
                    {c.sub}
                  </span>
                )}
              </span>
            </>
          );
          const classe = `absolute flex items-center gap-2.5 rounded-xl border border-border bg-surface px-3 shadow-[0_1px_2px_rgb(0_0_0/0.04)] transition-[opacity,border-color,background-color,box-shadow] duration-300 ${c.marca ? 'text-left' : 'justify-center text-center'}`;
          return aoEscolher ? (
            <button
              key={c.id}
              type="button"
              aria-label={
                c.descricao ? `${c.titulo}: ${c.descricao}` : c.titulo
              }
              onClick={() => aoEscolher(c.id)}
              className={`${classe} cursor-pointer hover:border-primary`}
              style={estiloDaCaixa(e, c)}
            >
              {conteudo}
            </button>
          ) : (
            <div key={c.id} className={classe} style={estiloDaCaixa(e, c)}>
              {conteudo}
            </div>
          );
        })}

      {ligacoes.map((l) => {
        const e = estadoDaLigacao(l.id);
        if (rotulos === 'ativas' && !e) return null;
        const { x, y, lado } = posicaoDoRotulo(l.pontos, l.posicao);
        const animar = e?.modo === 'ativa' && !reduzido;
        return (
          <span
            key={animar ? `${chave}-${l.id}` : l.id}
            className="pointer-events-none absolute"
            style={{ left: x, top: y, transform: DESLOCAMENTO[lado] }}
          >
            <motion.span
              className="block rounded-md bg-surface px-1.5 py-0.5 text-[12px] leading-tight whitespace-nowrap"
              style={{
                color: e ? e.cor : 'var(--text-muted)',
                fontWeight: e ? 600 : 500,
              }}
              initial={animar ? { opacity: 0, y: 3 } : false}
              animate={{ opacity: 1, y: 0 }}
              transition={{
                duration: 0.3,
                delay: (e?.ordem ?? 0) * INTERVALO + DESENHO * 0.5,
                ease: SUAVE,
              }}
            >
              {l.rotulo}
            </motion.span>
          </span>
        );
      })}
    </div>
  );
}
