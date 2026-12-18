'use client';

import {
  type ReactNode,
  useEffect,
  useRef,
  useState,
  useSyncExternalStore,
} from 'react';

import { PAPEIS, type Papel } from './dados';
import { passoVisivel } from './reproducao';

/** Cor de cada papel, nos dois temas; o SVG e os selos leem a variável. */
export const VARIAVEIS_DOS_PAPEIS =
  '[--papel-pessoa:#1b6e3a] [--papel-agente:#6a43c7] [--papel-codigo:#00628c] [--papel-externo:#5b6472] dark:[--papel-pessoa:#49c57c] dark:[--papel-agente:#b9a2ff] dark:[--papel-codigo:#6cc6ec] dark:[--papel-externo:#9aa3b2]';

export const corDoPapel = (p: Papel) => `var(--papel-${p})`;
export const fundoDoPapel = (p: Papel, quanto = 12) =>
  `color-mix(in srgb, var(--papel-${p}) ${quanto}%, var(--surface))`;

export function SeloPapel({ papel }: { papel: Papel }) {
  return (
    <span
      className="inline-flex items-center gap-1.5 rounded-pill px-2.5 py-1 text-xs leading-none font-semibold whitespace-nowrap"
      style={{ color: corDoPapel(papel), background: fundoDoPapel(papel) }}
    >
      <span className="size-2 rounded-full bg-current" aria-hidden="true" />
      {PAPEIS[papel].rotulo}
    </span>
  );
}

export function Legenda({ papeis }: { papeis: readonly Papel[] }) {
  return (
    <ul className="flex flex-wrap gap-x-6 gap-y-2 text-sm" aria-label="Legenda">
      {papeis.map((p) => (
        <li key={p} className="flex items-center gap-2">
          <span
            className="size-3 rounded-full"
            style={{ background: corDoPapel(p) }}
            aria-hidden="true"
          />
          <span className="font-semibold text-text-strong">
            {PAPEIS[p].rotulo}
          </span>
          <span className="text-text-muted">{PAPEIS[p].faz}</span>
        </li>
      ))}
    </ul>
  );
}

/** Botões de escolha única, como abas pequenas. */
export function Escolha<T extends string>({
  rotulo,
  opcoes,
  valor,
  aoEscolher,
}: {
  rotulo: string;
  opcoes: readonly { id: T; titulo: string }[];
  valor: T;
  aoEscolher: (id: T) => void;
}) {
  return (
    <div role="group" aria-label={rotulo} className="flex flex-wrap gap-2">
      {opcoes.map((o) => (
        <button
          key={o.id}
          type="button"
          aria-pressed={o.id === valor}
          onClick={() => aoEscolher(o.id)}
          className="rounded-pill border border-border bg-surface px-4 py-2 text-sm font-semibold text-text-strong transition-colors hover:border-primary aria-pressed:border-primary aria-pressed:bg-primary aria-pressed:text-primary-fg"
        >
          {o.titulo}
        </button>
      ))}
    </div>
  );
}

const consulta = '(prefers-reduced-motion: reduce)';

export function useMovimentoReduzido() {
  return useSyncExternalStore(
    (avisar) => {
      const m = matchMedia(consulta);
      m.addEventListener('change', avisar);
      return () => m.removeEventListener('change', avisar);
    },
    () => matchMedia(consulta).matches,
    () => false,
  );
}

type Modo = 'auto' | 'tocando' | 'pausado';

/** Passo a passo que avança sozinho e recomeça no fim. Com movimento reduzido, começa parado. */
export function useReproducao(
  total: number,
  intervaloMs: number,
  chave: string,
) {
  const reduzido = useMovimentoReduzido();
  const [passo, setPasso] = useState(0);
  const [modo, setModo] = useState<Modo>('auto');
  const [chaveVista, setChaveVista] = useState(chave);
  const trocou = chave !== chaveVista;
  if (trocou) {
    setChaveVista(chave);
    setPasso(0);
  }
  const atual = passoVisivel(passo, total, trocou);
  const tocando = modo === 'auto' ? !reduzido : modo === 'tocando';

  useEffect(() => {
    if (!tocando) return;
    const ultimo = atual >= total - 1;
    const id = setTimeout(
      () => setPasso(ultimo ? 0 : atual + 1),
      ultimo ? intervaloMs * 1.8 : intervaloMs,
    );
    return () => clearTimeout(id);
  }, [tocando, atual, total, intervaloMs]);

  return {
    passo: atual,
    tocando,
    ir: (p: number) => {
      setModo('pausado');
      setPasso(Math.max(0, Math.min(total - 1, p)));
    },
    alternar: () => setModo(tocando ? 'pausado' : 'tocando'),
  };
}

export type Reproducao = ReturnType<typeof useReproducao>;

/** Um ponto que corre pelo caminho do SVG, do começo, toda vez que monta. */
export function Corredor({
  d,
  cor,
  repetir,
  duracao = 1.2,
}: {
  d: string;
  cor: string;
  repetir?: boolean;
  duracao?: number;
}) {
  const ref = useRef<SVGAnimateMotionElement>(null);
  useEffect(() => {
    ref.current?.beginElement();
  }, []);
  return (
    <circle r={6} style={{ fill: cor }}>
      <animateMotion
        ref={ref}
        path={d}
        dur={`${duracao}s`}
        begin="indefinite"
        fill="freeze"
        repeatCount={repetir ? 'indefinite' : undefined}
      />
    </circle>
  );
}

/** Uma animação SMIL que começa do zero quando monta: `<animate>` dentro do elemento animado. */
export function AoMontar({
  atributo,
  de,
  para,
  duracao,
  repetir,
}: {
  atributo: string;
  de: string;
  para: string;
  duracao: number;
  repetir?: boolean;
}) {
  const ref = useRef<SVGAnimateElement>(null);
  useEffect(() => {
    ref.current?.beginElement();
  }, []);
  return (
    <animate
      ref={ref}
      attributeName={atributo}
      from={de}
      to={para}
      dur={`${duracao}s`}
      begin="indefinite"
      fill="freeze"
      repeatCount={repetir ? 'indefinite' : undefined}
    />
  );
}

const BOTAO_CONTROLE =
  'rounded-btn border border-border bg-surface px-3 py-2 text-sm font-semibold text-text-strong hover:border-primary disabled:opacity-40';

/** O passo atual em letra grande, com os pontos de cada passo e os controles. */
export function PassoAtual({
  passos,
  r,
  extra,
}: {
  passos: readonly { papel: Papel; quem: string; texto: string }[];
  r: Reproducao;
  extra?: ReactNode;
}) {
  const p = passos[r.passo];
  return (
    <div className="border-t border-border p-5 sm:p-6">
      <div
        key={r.passo}
        aria-live="polite"
        className="rise-in flex min-h-24 items-start gap-4"
      >
        <span
          className="grid size-10 shrink-0 place-items-center rounded-full text-base font-bold text-white"
          style={{ background: corDoPapel(p.papel) }}
          aria-hidden="true"
        >
          {r.passo + 1}
        </span>
        <div className="min-w-0">
          <div className="flex flex-wrap items-center gap-2">
            <span className="font-semibold text-text-strong">{p.quem}</span>
            <SeloPapel papel={p.papel} />
          </div>
          <p className="mt-1.5 text-lg leading-snug text-pretty text-text-strong">
            {p.texto}
          </p>
          {extra}
        </div>
      </div>
      <div className="mt-5 flex flex-wrap items-center justify-between gap-4">
        <ol className="flex flex-wrap items-center gap-1.5" aria-label="Passos">
          {passos.map((q, i) => (
            <li key={i}>
              <button
                type="button"
                onClick={() => r.ir(i)}
                aria-label={`Passo ${i + 1}: ${q.quem}`}
                aria-current={i === r.passo ? 'step' : undefined}
                className="block h-2.5 rounded-full transition-all"
                style={{
                  width: i === r.passo ? 28 : 10,
                  background: corDoPapel(q.papel),
                  opacity: i <= r.passo ? 1 : 0.3,
                }}
              />
            </li>
          ))}
        </ol>
        <div className="flex gap-2">
          <button
            type="button"
            className={BOTAO_CONTROLE}
            onClick={() => r.ir(r.passo - 1)}
            disabled={r.passo === 0}
          >
            Anterior
          </button>
          <button type="button" className={BOTAO_CONTROLE} onClick={r.alternar}>
            {r.tocando ? 'Pausar' : 'Reproduzir'}
          </button>
          <button
            type="button"
            className={BOTAO_CONTROLE}
            onClick={() => r.ir(r.passo + 1)}
            disabled={r.passo === passos.length - 1}
          >
            Próximo
          </button>
        </div>
      </div>
    </div>
  );
}
