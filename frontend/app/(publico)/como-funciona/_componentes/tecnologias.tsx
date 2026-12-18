'use client';

import { useState } from 'react';

import {
  corDoPapel,
  Escolha,
  Legenda,
  PassoAtual,
  SeloPapel,
  useMovimentoReduzido,
  useReproducao,
} from './comum';
import {
  FLUXOS,
  type IdLigacao,
  type IdPeca,
  LIGACOES,
  ORDEM_DAS_PECAS,
  type Papel,
  PECAS,
  pecasDoPasso,
  PILHA,
  pontosNoPasso,
} from './dados';
import { type CaixaDoDiagrama, Diagrama } from './diagrama';

const CAIXAS: readonly CaixaDoDiagrama[] = ORDEM_DAS_PECAS.map((id) => {
  const p = PECAS[id];
  return {
    id,
    x: p.x,
    y: p.y,
    w: p.w,
    h: p.h,
    titulo: p.titulo,
    sub: p.sub,
    grupo: p.grupo,
    marca: p.grupo ? undefined : corDoPapel(p.papel),
    descricao: p.texto,
  };
});

export function Tecnologias() {
  const [idFluxo, setIdFluxo] = useState(FLUXOS[0].id);
  const fluxo = FLUXOS.find((f) => f.id === idFluxo) ?? FLUXOS[0];
  const r = useReproducao(fluxo.passos.length, 3600, fluxo.id);
  const reduzido = useMovimentoReduzido();
  const passo = fluxo.passos[r.passo];
  const cor = corDoPapel(passo.papel);
  const acesas = pecasDoPasso(passo);
  const [escolhida, setEscolhida] = useState<IdPeca | null>(null);
  const peca = escolhida ? PECAS[escolhida] : null;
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
        <div className="overflow-x-auto px-3 py-6 sm:px-5">
          <Diagrama
            largura={1100}
            altura={600}
            rotulo="Diagrama da plataforma: o cidadão e o servidor chegam pelo Caddy ao site e ao dashboard, que chamam a API; a API e o worker usam banco, fila e arquivos; o worker chama a inteligência artificial, que usa o modelo da OpenAI; o WhatsApp entra pela Evolution e pelo n8n."
            caixas={CAIXAS}
            ligacoes={LIGACOES}
            estadoDaCaixa={(id) =>
              acesas.has(id as IdPeca)
                ? { modo: 'ativa', cor }
                : { modo: 'apagada' }
            }
            estadoDaLigacao={(id) => {
              const ordem = passo.ligacoes.indexOf(id as IdLigacao);
              if (ordem < 0) return undefined;
              const l = LIGACOES.find((x) => x.id === id);
              return l
                ? { modo: 'ativa', cor, pontos: pontosNoPasso(l, passo), ordem }
                : undefined;
            }}
            rotulos="ativas"
            chave={`${fluxo.id}-${r.passo}`}
            reduzido={reduzido}
            aoEscolher={(id) => setEscolhida(id as IdPeca)}
          />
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
