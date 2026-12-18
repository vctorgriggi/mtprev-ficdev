'use client';

import { useState } from 'react';

import {
  ROTULO_ETAPA,
  type Situacao,
  SITUACOES,
} from '@/features/solicitacoes/tipos';

import {
  AoMontar,
  corDoPapel,
  Corredor,
  Escolha,
  fundoDoPapel,
  Legenda,
  PassoAtual,
  useMovimentoReduzido,
  useReproducao,
} from './comum';
import {
  ALTURA_DA_SITUACAO,
  CAIXA_DA_SITUACAO,
  caminhoSvg,
  CENARIOS,
  ETAPA_DA_SITUACAO,
  larguraDa,
  NOME_DA_SITUACAO,
  type Papel,
  papelDoPasso,
  REGRAS,
  transicaoDoPasso,
  TRANSICOES,
} from './dados';

function Estado({
  s,
  atual,
  visto,
  cor,
  papel,
  reduzido,
}: {
  s: Situacao;
  atual: boolean;
  visto: boolean;
  cor: string;
  papel: Papel;
  reduzido: boolean;
}) {
  const [x, y] = CAIXA_DA_SITUACAO[s];
  const w = larguraDa(s);
  const cx = x + w / 2;
  return (
    <g>
      {atual && !reduzido && (
        <rect
          x={x}
          y={y}
          width={w}
          height={ALTURA_DA_SITUACAO}
          rx={12}
          style={{ fill: 'none', stroke: cor, strokeWidth: 3 }}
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
        x={x}
        y={y}
        width={w}
        height={ALTURA_DA_SITUACAO}
        rx={12}
        style={{
          fill: atual ? fundoDoPapel(papel, 14) : 'var(--surface)',
          stroke: atual ? cor : visto ? 'var(--text-muted)' : 'var(--border)',
          strokeWidth: atual ? 3 : visto ? 2 : 1.5,
          transition: 'fill .4s, stroke .4s',
        }}
      />
      <text
        x={cx}
        y={y + 25}
        textAnchor="middle"
        style={{ fill: 'var(--text-strong)', fontSize: 15, fontWeight: 700 }}
      >
        {NOME_DA_SITUACAO[s]}
      </text>
      <text
        x={cx}
        y={y + 44}
        textAnchor="middle"
        style={{ fill: 'var(--text-muted)', fontSize: 12.5 }}
      >
        {ROTULO_ETAPA[ETAPA_DA_SITUACAO[s]]}
      </text>
    </g>
  );
}

export function Percurso() {
  const [idCenario, setIdCenario] = useState(CENARIOS[0].id);
  const cenario = CENARIOS.find((c) => c.id === idCenario) ?? CENARIOS[0];
  const r = useReproducao(cenario.passos.length, 3200, cenario.id);
  const reduzido = useMovimentoReduzido();
  const atual = cenario.passos[r.passo];
  const papel = papelDoPasso(cenario, r.passo);
  const cor = corDoPapel(papel);
  const feitas = new Set(
    cenario.passos
      .slice(0, r.passo + 1)
      .map((_, i) => transicaoDoPasso(cenario, i)),
  );
  const vistos = new Set(
    cenario.passos.slice(0, r.passo + 1).map((p) => p.situacao),
  );
  const agora = transicaoDoPasso(cenario, r.passo);
  const passos = cenario.passos.map((p, i) => ({
    ...p,
    papel: papelDoPasso(cenario, i),
  }));
  const papeis: readonly Papel[] = ['pessoa', 'agente', 'codigo'];

  return (
    <div className="space-y-6">
      <Escolha
        rotulo="Cenário"
        opcoes={CENARIOS}
        valor={cenario.id}
        aoEscolher={setIdCenario}
      />
      <div className="overflow-hidden rounded-card border border-border bg-surface shadow-card">
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-border px-5 py-4 sm:px-6">
          <Legenda papeis={papeis} />
          <p className="text-sm text-text-muted">{cenario.resumo}</p>
        </div>
        <p className="px-5 pt-3 text-sm text-text-muted md:hidden">
          Arraste o diagrama para o lado.
        </p>
        <div className="overflow-x-auto px-3 pt-4 sm:px-5">
          <svg
            viewBox="0 0 1040 450"
            role="img"
            aria-label={`Situações do pedido. Agora: ${NOME_DA_SITUACAO[atual.situacao]}.`}
            className="block h-auto w-full min-w-[760px]"
          >
            <defs>
              <marker
                id="cf-seta-e"
                viewBox="0 0 10 10"
                refX="9"
                refY="5"
                markerWidth="7"
                markerHeight="7"
                orient="auto"
              >
                <path
                  d="M0,0L10,5L0,10z"
                  style={{ fill: 'var(--control-border)' }}
                />
              </marker>
              {(['pessoa', 'agente', 'codigo'] as const).map((p) => (
                <marker
                  key={p}
                  id={`cf-seta-${p}`}
                  viewBox="0 0 10 10"
                  refX="9"
                  refY="5"
                  markerWidth="6"
                  markerHeight="6"
                  orient="auto"
                >
                  <path d="M0,0L10,5L0,10z" style={{ fill: corDoPapel(p) }} />
                </marker>
              ))}
            </defs>
            {TRANSICOES.map((t) => {
              const d = caminhoSvg(t.pontos);
              const feita = feitas.has(t);
              const eAgora = t === agora;
              const corT = corDoPapel(t.papel);
              return (
                <g key={`${t.de}-${t.para}`}>
                  <path
                    d={d}
                    markerEnd="url(#cf-seta-e)"
                    style={{
                      fill: 'none',
                      stroke: 'var(--control-border)',
                      strokeWidth: 1.5,
                      opacity: feita ? 0 : 0.4,
                    }}
                  />
                  {feita && (
                    <path
                      key={eAgora ? `agora-${cenario.id}-${r.passo}` : 'feita'}
                      d={d}
                      pathLength={1}
                      markerEnd={`url(#cf-seta-${t.papel})`}
                      style={{
                        fill: 'none',
                        stroke: corT,
                        strokeWidth: eAgora ? 3.5 : 2.5,
                        strokeDasharray: 1,
                        strokeDashoffset: eAgora && !reduzido ? 1 : 0,
                      }}
                    >
                      {eAgora && !reduzido && (
                        <AoMontar
                          atributo="stroke-dashoffset"
                          de="1"
                          para="0"
                          duracao={0.8}
                        />
                      )}
                    </path>
                  )}
                  <text
                    x={t.rotuloEm[0]}
                    y={t.rotuloEm[1]}
                    textAnchor={t.ancora ?? 'middle'}
                    style={{
                      fill: feita ? corT : 'var(--text-muted)',
                      fontSize: 12.5,
                      fontWeight: feita ? 700 : 400,
                      paintOrder: 'stroke',
                      stroke: 'var(--surface)',
                      strokeWidth: 5,
                      strokeLinejoin: 'round',
                    }}
                  >
                    {t.rotulo}
                  </text>
                  {eAgora && !reduzido && (
                    <Corredor
                      key={`corredor-${cenario.id}-${r.passo}`}
                      d={d}
                      cor={corT}
                      duracao={0.8}
                    />
                  )}
                </g>
              );
            })}
            {SITUACOES.map((s) => (
              <Estado
                key={s}
                s={s}
                atual={s === atual.situacao}
                visto={vistos.has(s)}
                cor={cor}
                papel={papel}
                reduzido={reduzido}
              />
            ))}
          </svg>
        </div>
        <PassoAtual
          passos={passos}
          r={r}
          extra={
            <p className="mt-2 text-sm text-text-muted">
              O cidadão vê:{' '}
              <strong className="font-semibold text-text-strong">
                {ROTULO_ETAPA[ETAPA_DA_SITUACAO[atual.situacao]]}
              </strong>
            </p>
          }
        />
      </div>
      <dl className="grid gap-x-8 gap-y-5 sm:grid-cols-2 lg:grid-cols-4">
        {REGRAS.map(([titulo, texto]) => (
          <div key={titulo}>
            <dt className="font-semibold text-text-strong">{titulo}</dt>
            <dd className="mt-1 text-sm leading-relaxed text-pretty text-text">
              {texto}
            </dd>
          </div>
        ))}
      </dl>
    </div>
  );
}
