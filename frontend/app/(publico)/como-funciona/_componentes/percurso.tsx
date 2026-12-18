'use client';

import { useState } from 'react';

import { ROTULO_ETAPA, SITUACOES } from '@/features/solicitacoes/tipos';

import {
  corDoPapel,
  Escolha,
  Legenda,
  PassoAtual,
  useMovimentoReduzido,
  useReproducao,
} from './comum';
import {
  CAIXA_DA_SITUACAO,
  CENARIOS,
  ETAPA_DA_SITUACAO,
  NOME_DA_SITUACAO,
  type Papel,
  papelDoPasso,
  REGRAS,
  transicaoDoPasso,
  TRANSICOES,
} from './dados';
import {
  type CaixaDoDiagrama,
  Diagrama,
  type LigacaoDoDiagrama,
} from './diagrama';

const CAIXAS: readonly CaixaDoDiagrama[] = SITUACOES.map((s) => ({
  id: s,
  ...CAIXA_DA_SITUACAO[s],
  titulo: NOME_DA_SITUACAO[s],
  sub: ROTULO_ETAPA[ETAPA_DA_SITUACAO[s]],
}));

const idDa = (t: { de: string; para: string }) => `${t.de}>${t.para}`;

const LIGACOES: readonly LigacaoDoDiagrama[] = TRANSICOES.map((t) => ({
  id: idDa(t),
  pontos: t.pontos,
  rotulo: t.rotulo,
  posicao: t.posicao,
}));

export function Percurso() {
  const [idCenario, setIdCenario] = useState(CENARIOS[0].id);
  const cenario = CENARIOS.find((c) => c.id === idCenario) ?? CENARIOS[0];
  const r = useReproducao(cenario.passos.length, 3200, cenario.id);
  const reduzido = useMovimentoReduzido();
  const atual = cenario.passos[r.passo];
  const cor = corDoPapel(papelDoPasso(cenario, r.passo));
  const ate = cenario.passos.slice(0, r.passo + 1);
  const feitas = new Set(
    ate
      .map((_, i) => transicaoDoPasso(cenario, i))
      .filter((t) => t !== undefined),
  );
  const vistas = new Set<string>(ate.map((p) => p.situacao));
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
        <div className="overflow-x-auto px-3 py-6 sm:px-5">
          <Diagrama
            largura={1080}
            altura={460}
            rotulo={`Situações do pedido. Agora: ${NOME_DA_SITUACAO[atual.situacao]}.`}
            caixas={CAIXAS}
            ligacoes={LIGACOES}
            estadoDaCaixa={(id) =>
              id === atual.situacao
                ? { modo: 'ativa', cor }
                : vistas.has(id)
                  ? { modo: 'vista' }
                  : { modo: 'normal' }
            }
            estadoDaLigacao={(id) => {
              const t = TRANSICOES.find((x) => idDa(x) === id);
              if (!t || !feitas.has(t)) return undefined;
              return {
                modo: t === agora ? 'ativa' : 'feita',
                cor: corDoPapel(t.papel),
                pontos: t.pontos,
                ordem: 0,
              };
            }}
            rotulos="sempre"
            chave={`${cenario.id}-${r.passo}`}
            reduzido={reduzido}
          />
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
