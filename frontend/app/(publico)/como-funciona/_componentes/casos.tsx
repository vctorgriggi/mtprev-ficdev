'use client';

import { useEffect, useState } from 'react';

import { Icone } from '@/core/publico/icone';

import {
  type CasoDaFeira,
  CASOS,
  cobertura,
  type Grupo,
  GRUPOS,
  type Marca,
} from './dados';

const MARCA: Record<Marca, { sinal: string; rotulo: string; cor: string }> = {
  entregue: { sinal: '✓', rotulo: 'Entregue', cor: 'text-success' },
  parte: { sinal: '◐', rotulo: 'Em parte', cor: 'text-warning' },
  falta: { sinal: '✕', rotulo: 'Falta', cor: 'text-danger' },
  nao_se_aplica: {
    sinal: '–',
    rotulo: 'Não se aplica',
    cor: 'text-text-muted',
  },
};

const COR_DO_GRUPO: Record<Grupo, string> = {
  completo: 'border-success',
  falta: 'border-warning',
  ataque: 'border-danger',
};

function Barra({ caso, aberto }: { caso: CasoDaFeira; aberto: boolean }) {
  const k = cobertura(caso);
  if (!k.total) {
    return (
      <p className="text-sm text-text-muted">
        {caso.grupo === 'ataque'
          ? 'Não é para passar'
          : 'O serviço não pede documento'}
      </p>
    );
  }
  const pe = (k.entregues / k.total) * 100;
  const pp = (k.emParte / k.total) * 100;
  return (
    <div className="flex items-center gap-3">
      <div
        role="img"
        aria-label={`${k.entregues} de ${k.total} documentos${k.emParte ? `, ${k.emParte} em parte` : ''}`}
        className="flex h-2.5 flex-1 overflow-hidden rounded-full bg-neutral-bg"
      >
        <span
          className="bg-success transition-[width] duration-1000 ease-out-cubic"
          style={{ width: aberto ? `${pe}%` : 0 }}
        />
        <span
          className="bg-warning transition-[width] duration-1000 ease-out-cubic"
          style={{ width: aberto ? `${pp}%` : 0 }}
        />
      </div>
      <span className="w-14 text-right text-sm font-semibold text-text-strong tabular-nums">
        {k.entregues} de {k.total}
      </span>
    </div>
  );
}

function Caso({
  caso,
  aberto,
  ordem,
}: {
  caso: CasoDaFeira;
  aberto: boolean;
  ordem: number;
}) {
  return (
    <li
      className="rise-in rounded-card border border-border bg-surface p-5 shadow-card"
      style={{ animationDelay: `${ordem * 60}ms` }}
    >
      <div className="flex items-baseline justify-between gap-3">
        <h4 className="text-lg font-bold text-text-strong">
          {caso.numero}. {caso.titulo}
        </h4>
        <span className="text-sm text-text-muted">{caso.servico}</span>
      </div>
      <p className="mt-1.5 text-pretty text-text-strong">{caso.mostra}</p>
      <div className="mt-4">
        <Barra caso={caso} aberto={aberto} />
      </div>
      <details className="group mt-4 border-t border-border pt-3">
        <summary className="flex cursor-pointer list-none items-center gap-1.5 text-sm font-semibold text-link">
          <Icone
            nome="chevron-right"
            className="size-4 transition-transform group-open:rotate-90"
          />
          Documentos e anexos
        </summary>
        <div className="mt-3 space-y-3 text-sm">
          {caso.checklist.length > 0 && (
            <ul className="space-y-1.5">
              {caso.checklist.map((i) => (
                <li key={i.item} className="flex gap-2">
                  <span
                    className={`w-4 shrink-0 text-center font-bold ${MARCA[i.marca].cor}`}
                    aria-label={MARCA[i.marca].rotulo}
                    role="img"
                  >
                    {MARCA[i.marca].sinal}
                  </span>
                  <span className="text-text-strong">
                    {i.item}
                    {i.nota && (
                      <span className="text-text-muted"> · {i.nota}</span>
                    )}
                  </span>
                </li>
              ))}
            </ul>
          )}
          <div>
            <p className="text-text-muted">Anexos</p>
            <ul className="mt-1 space-y-0.5">
              {caso.anexos.map((a) => (
                <li key={a}>
                  <code className="break-all text-text-strong">{a}</code>
                </li>
              ))}
            </ul>
          </div>
          {caso.noTeste && (
            <p className="text-text-muted">
              <strong className="font-semibold text-text-strong">
                No teste:
              </strong>{' '}
              {caso.noTeste}
            </p>
          )}
          {caso.atencao && (
            <p className="rounded-btn bg-warning-bg px-3 py-2 text-text-strong">
              {caso.atencao}
            </p>
          )}
        </div>
      </details>
    </li>
  );
}

export function Casos() {
  const [aberto, setAberto] = useState(false);
  useEffect(() => {
    const id = requestAnimationFrame(() => setAberto(true));
    return () => cancelAnimationFrame(id);
  }, []);
  const grupos = Object.keys(GRUPOS) as Grupo[];

  return (
    <div className="space-y-10">
      <div className="grid gap-4 sm:grid-cols-3">
        {grupos.map((g) => (
          <div
            key={g}
            className={`rounded-card border-l-4 bg-surface p-5 shadow-card ${COR_DO_GRUPO[g]}`}
          >
            <p className="text-3xl font-bold text-text-strong tabular-nums">
              {CASOS.filter((c) => c.grupo === g).length}
            </p>
            <p className="mt-1 font-semibold text-text-strong">
              {GRUPOS[g].titulo}
            </p>
            <p className="mt-1 text-sm text-pretty text-text">
              {GRUPOS[g].texto}
            </p>
          </div>
        ))}
      </div>
      <p className="max-w-prose text-sm text-pretty text-text-muted">
        A plataforma não confere a lista item a item: a inteligência artificial
        aponta o que falta na proposta, e o servidor decide. A marcação abaixo
        compara cada caso com a lista de documentos do serviço.
      </p>
      {grupos.map((g) => (
        <section key={g} aria-labelledby={`grupo-${g}`}>
          <div className="flex flex-wrap items-baseline gap-x-3 gap-y-1">
            <h3
              id={`grupo-${g}`}
              className="text-xl font-bold text-text-strong"
            >
              {GRUPOS[g].titulo}
            </h3>
            <code className="text-sm text-text-muted">{GRUPOS[g].pasta}</code>
          </div>
          <ul className="mt-4 grid gap-4 md:grid-cols-2">
            {CASOS.filter((c) => c.grupo === g).map((c, i) => (
              <Caso key={c.numero} caso={c} aberto={aberto} ordem={i} />
            ))}
          </ul>
        </section>
      ))}
    </div>
  );
}
