'use client';

import { useState } from 'react';

import {
  AoMontar,
  corDoPapel,
  Corredor,
  Escolha,
  fundoDoPapel,
  Legenda,
  PassoAtual,
  SeloPapel,
  useMovimentoReduzido,
  useReproducao,
} from './comum';
import {
  caminhoSvg,
  FLUXOS,
  type IdPeca,
  LIGACOES,
  ORDEM_DAS_PECAS,
  type Papel,
  PECAS,
  PILHA,
} from './dados';

function Peca({
  id,
  ativa,
  corAtiva,
  reduzido,
  escolher,
}: {
  id: IdPeca;
  ativa: boolean;
  corAtiva: string;
  reduzido: boolean;
  escolher: (id: IdPeca) => void;
}) {
  const p = PECAS[id];
  const cx = p.x + p.w / 2;
  const ty = p.grupo ? p.y + 22 : p.y + p.h / 2 + (p.sub ? -3 : 6);
  if (p.grupo) {
    return (
      <g>
        <rect
          x={p.x}
          y={p.y}
          width={p.w}
          height={p.h}
          rx={12}
          style={{
            fill: 'var(--surface-muted)',
            stroke: 'var(--border)',
            strokeDasharray: '6 5',
          }}
        />
        <text
          x={p.x + 16}
          y={ty}
          style={{ fill: 'var(--text-muted)', fontSize: 14, fontWeight: 600 }}
        >
          {p.titulo}
        </text>
      </g>
    );
  }
  return (
    <g
      role="button"
      tabIndex={0}
      aria-label={`${p.titulo}: ${p.texto}`}
      onClick={() => escolher(id)}
      onKeyDown={(e) => {
        if (e.key === 'Enter' || e.key === ' ') {
          e.preventDefault();
          escolher(id);
        }
      }}
      className="cursor-pointer outline-none [&:focus-visible>rect]:stroke-[var(--focus)]"
    >
      {ativa && !reduzido && (
        <rect
          x={p.x}
          y={p.y}
          width={p.w}
          height={p.h}
          rx={12}
          style={{ fill: 'none', stroke: corAtiva, strokeWidth: 3 }}
        >
          <AoMontar
            atributo="stroke-width"
            de="3"
            para="14"
            duracao={1.5}
            repetir
          />
          <AoMontar
            atributo="stroke-opacity"
            de="0.5"
            para="0"
            duracao={1.5}
            repetir
          />
        </rect>
      )}
      <rect
        x={p.x}
        y={p.y}
        width={p.w}
        height={p.h}
        rx={12}
        style={{
          fill: ativa ? fundoDoPapel(p.papel, 14) : 'var(--surface)',
          stroke: ativa ? corAtiva : 'var(--border)',
          strokeWidth: ativa ? 3 : 1.5,
          transition: 'fill .3s, stroke .3s',
        }}
      />
      <rect
        x={p.x + 10}
        y={p.y + 12}
        width={5}
        height={p.h - 24}
        rx={2.5}
        style={{ fill: corDoPapel(p.papel) }}
      />
      <text
        x={cx + 4}
        y={ty}
        textAnchor="middle"
        style={{ fill: 'var(--text-strong)', fontSize: 16, fontWeight: 700 }}
      >
        {p.titulo}
      </text>
      {p.sub && (
        <text
          x={cx + 4}
          y={ty + 19}
          textAnchor="middle"
          style={{ fill: 'var(--text-muted)', fontSize: 13 }}
        >
          {p.sub}
        </text>
      )}
    </g>
  );
}

export function Tecnologias() {
  const [idFluxo, setIdFluxo] = useState(FLUXOS[0].id);
  const fluxo = FLUXOS.find((f) => f.id === idFluxo) ?? FLUXOS[0];
  const r = useReproducao(fluxo.passos.length, 3600, fluxo.id);
  const reduzido = useMovimentoReduzido();
  const passo = fluxo.passos[r.passo];
  const cor = corDoPapel(passo.papel);
  const [escolhida, setEscolhida] = useState<IdPeca | null>(null);
  const peca = escolhida ? PECAS[escolhida] : null;
  const chave = `${fluxo.id}-${r.passo}`;
  const papeis: readonly Papel[] = ['pessoa', 'agente', 'codigo', 'externo'];

  return (
    <div className="space-y-6">
      <Escolha
        rotulo="Fluxo"
        opcoes={FLUXOS}
        valor={fluxo.id}
        aoEscolher={setIdFluxo}
      />
      <div className="overflow-hidden rounded-card border border-border bg-surface shadow-card">
        <div className="border-b border-border px-5 py-4 sm:px-6">
          <Legenda papeis={papeis} />
        </div>
        <p className="px-5 pt-3 text-sm text-text-muted md:hidden">
          Arraste o diagrama para o lado.
        </p>
        <div className="overflow-x-auto px-3 pt-4 sm:px-5">
          <svg
            viewBox="0 0 1090 520"
            role="img"
            aria-label="Diagrama da plataforma: o cidadão e o servidor chegam pelo Caddy ao site e ao dashboard, que chamam a API; a API e o worker usam banco, fila e arquivos; o worker chama a inteligência artificial, que usa o modelo da OpenAI; o WhatsApp entra pela Evolution e pelo n8n."
            className="block h-auto w-full min-w-[760px]"
          >
            <defs>
              <marker
                id="cf-seta"
                viewBox="0 0 10 10"
                refX="9"
                refY="5"
                markerWidth="7"
                markerHeight="7"
                orient="auto-start-reverse"
              >
                <path
                  d="M0,0L10,5L0,10z"
                  style={{ fill: 'var(--control-border)' }}
                />
              </marker>
              <marker
                id="cf-seta-on"
                viewBox="0 0 10 10"
                refX="9"
                refY="5"
                markerWidth="6"
                markerHeight="6"
                orient="auto-start-reverse"
              >
                <path d="M0,0L10,5L0,10z" style={{ fill: cor }} />
              </marker>
            </defs>
            {ORDEM_DAS_PECAS.map((id) => (
              <Peca
                key={id}
                id={id}
                ativa={passo.pecas.includes(id)}
                corAtiva={cor}
                reduzido={reduzido}
                escolher={setEscolhida}
              />
            ))}
            {LIGACOES.map((l) => {
              const d = caminhoSvg(l.pontos);
              const on = passo.ligacoes.includes(l.id);
              return (
                <g key={l.id}>
                  <path
                    d={d}
                    style={{
                      fill: 'none',
                      stroke: 'var(--surface)',
                      strokeWidth: 8,
                    }}
                  />
                  <path
                    d={d}
                    markerEnd="url(#cf-seta)"
                    markerStart={l.duasMaos ? 'url(#cf-seta)' : undefined}
                    style={{
                      fill: 'none',
                      stroke: 'var(--control-border)',
                      strokeWidth: 1.5,
                      opacity: on ? 0 : 0.45,
                    }}
                  />
                </g>
              );
            })}
            {LIGACOES.filter((l) => passo.ligacoes.includes(l.id)).map((l) => {
              const d = caminhoSvg(l.pontos);
              return (
                <g key={`${chave}-${l.id}`}>
                  <path
                    d={d}
                    pathLength={1}
                    markerEnd="url(#cf-seta-on)"
                    markerStart={l.duasMaos ? 'url(#cf-seta-on)' : undefined}
                    style={{
                      fill: 'none',
                      stroke: cor,
                      strokeWidth: 3.5,
                      strokeDasharray: 1,
                      strokeDashoffset: reduzido ? 0 : 1,
                    }}
                  >
                    {!reduzido && (
                      <AoMontar
                        atributo="stroke-dashoffset"
                        de="1"
                        para="0"
                        duracao={0.7}
                      />
                    )}
                  </path>
                  <text
                    x={l.rotuloEm[0]}
                    y={l.rotuloEm[1]}
                    textAnchor={l.ancora ?? 'middle'}
                    style={{
                      fill: 'var(--text-strong)',
                      fontSize: 13,
                      fontWeight: 600,
                      paintOrder: 'stroke',
                      stroke: 'var(--surface)',
                      strokeWidth: 5,
                      strokeLinejoin: 'round',
                    }}
                  >
                    {l.rotulo}
                  </text>
                  {!reduzido && (
                    <Corredor d={d} cor={cor} repetir duracao={1.5} />
                  )}
                </g>
              );
            })}
          </svg>
        </div>
        <PassoAtual passos={fluxo.passos} r={r} />
      </div>

      <div
        aria-live="polite"
        className="rounded-card border border-border bg-surface p-5 text-sm shadow-card sm:p-6"
      >
        {peca ? (
          <div key={escolhida} className="rise-in">
            <div className="flex flex-wrap items-center gap-2">
              <h3 className="text-lg font-bold text-text-strong">
                {peca.titulo}
              </h3>
              <SeloPapel papel={peca.papel} />
            </div>
            <p className="mt-2 max-w-prose text-base text-pretty text-text-strong">
              {peca.texto}
            </p>
            {peca.versao && (
              <p className="mt-1 text-text-muted">{peca.versao}</p>
            )}
          </div>
        ) : (
          <p className="text-text-muted">
            Toque numa peça do diagrama para ver o que ela faz.
          </p>
        )}
      </div>

      <div>
        <h3 className="text-lg font-bold text-text-strong">
          Com o que é feito
        </h3>
        <dl className="mt-4 grid gap-x-8 gap-y-5 sm:grid-cols-2 lg:grid-cols-5">
          {PILHA.map((g) => (
            <div key={g.grupo}>
              <dt className="text-sm font-semibold text-link">{g.grupo}</dt>
              <dd className="mt-1.5 text-sm leading-relaxed text-text-strong">
                {g.itens.join(' · ')}
              </dd>
            </div>
          ))}
        </dl>
      </div>
    </div>
  );
}
