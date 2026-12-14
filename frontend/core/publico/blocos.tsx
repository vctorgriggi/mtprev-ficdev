import Link from 'next/link';
import type { ReactNode } from 'react';

import type { Tom } from '@/core/lib/tipos';

import { Icone, type NomeIcone } from './icone';

/** A assinatura do MTPrev: barra petróleo + traço verde acima de todo título. */
export function Assinatura({ className = 'mb-5' }: { className?: string }) {
  return (
    <span
      className={`inline-flex items-center gap-1.5 ${className}`}
      aria-hidden="true"
    >
      <span className="h-1 w-10 rounded-pill bg-primary" />
      <span className="h-1 w-4 rounded-pill bg-accent" />
    </span>
  );
}

/** Cabeçalho de página ou de seção. Página interna abre com `as="h1"`; a home usa o hero. */
export function CabecalhoSecao({
  titulo,
  lead,
  as: Tag = 'h2',
  acao,
}: {
  titulo: string;
  lead?: string;
  as?: 'h1' | 'h2';
  acao?: ReactNode;
}) {
  return (
    <div className="flex flex-col gap-5 sm:flex-row sm:items-end sm:justify-between sm:gap-8">
      <div className="max-w-3xl">
        <Assinatura />
        <Tag className="text-2xl font-bold tracking-tight text-balance sm:text-3xl">
          {titulo}
        </Tag>
        {lead && (
          <p className="mt-3 max-w-prose text-lg leading-relaxed text-pretty text-text">
            {lead}
          </p>
        )}
      </div>
      {acao && <div className="shrink-0">{acao}</div>}
    </div>
  );
}

const CARD =
  'card-surface group block overflow-hidden rounded-card border border-border bg-surface shadow-card';

export function Card({
  href,
  children,
  className = '',
}: {
  href?: string;
  children: ReactNode;
  className?: string;
}) {
  return href ? (
    <Link href={href} className={`${CARD} ${className}`}>
      {children}
    </Link>
  ) : (
    <div className={`${CARD} ${className}`}>{children}</div>
  );
}

// Mapa literal para o Tailwind achar as classes. `info` usa a cor de link sobre o tint (AA nos dois temas).
const TOM_PILL: Record<Tom, string> = {
  success: 'bg-success-bg text-success',
  warning: 'bg-warning-bg text-warning',
  info: 'bg-primary-tint text-link',
  neutral: 'bg-neutral-bg text-neutral',
  danger: 'bg-danger-bg text-danger',
};

export function Pill({
  tom = 'neutral',
  children,
}: {
  tom?: Tom;
  children: ReactNode;
}) {
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-pill px-2.5 py-1 text-xs leading-none font-semibold whitespace-nowrap ${TOM_PILL[tom]}`}
    >
      <span className="size-1.5 rounded-full bg-current" aria-hidden="true" />
      {children}
    </span>
  );
}

const TOM_AVISO = {
  erro: { borda: 'border-danger', cor: 'text-danger', icone: 'alerta' },
  atencao: { borda: 'border-warning', cor: 'text-warning', icone: 'atencao' },
  sucesso: { borda: 'border-success', cor: 'text-success', icone: 'sucesso' },
} as const satisfies Record<
  string,
  { borda: string; cor: string; icone: NomeIcone }
>;

/** Aviso de estado da página: ícone + título + texto. */
export function Aviso({
  tom,
  titulo,
  id,
  children,
}: {
  tom: keyof typeof TOM_AVISO;
  titulo: string;
  id: string;
  children?: ReactNode;
}) {
  const t = TOM_AVISO[tom];
  return (
    <div
      id={id}
      role="group"
      aria-labelledby={`${id}-titulo`}
      tabIndex={-1}
      className={`flex gap-3 rounded-card border-2 bg-surface p-5 shadow-card sm:p-6 ${t.borda}`}
    >
      <Icone nome={t.icone} className={`mt-0.5 size-6 ${t.cor}`} />
      <div className="min-w-0 flex-1">
        <h2 id={`${id}-titulo`} className="text-lg font-bold tracking-tight">
          {titulo}
        </h2>
        {children && (
          <div className="mt-2 space-y-2 text-pretty text-text-strong">
            {children}
          </div>
        )}
      </div>
    </div>
  );
}

/** Seção de ficha: um só estilo de h2 por página, nomeada pelo próprio título. */
export function FichaSecao({
  id,
  titulo,
  lead,
  children,
}: {
  id: string;
  titulo: string;
  lead?: string;
  children: ReactNode;
}) {
  return (
    <section
      id={id}
      aria-labelledby={`${id}-titulo`}
      className="mt-subsection scroll-mt-4"
    >
      <Assinatura className="mb-3" />
      <h2 id={`${id}-titulo`} className="text-2xl font-bold tracking-tight">
        {titulo}
      </h2>
      {lead && <p className="mt-2 max-w-prose text-text">{lead}</p>}
      <div className="mt-6">{children}</div>
    </section>
  );
}

export interface Fato {
  icone: NomeIcone;
  rotulo: string;
  valor: string;
}

/** Rótulo menor e discreto, valor no corpo em cor forte; os itens crescem para fechar a linha. */
export function Fatos({ fatos }: { fatos: Fato[] }) {
  if (fatos.length === 0) return null;
  return (
    <dl className="flex flex-wrap gap-px overflow-hidden rounded-card border border-border bg-border">
      {fatos.map((f) => (
        <div key={f.rotulo} className="min-w-0 grow basis-56 bg-surface p-5">
          <dt className="flex items-center gap-1.5 text-sm text-text-muted">
            <Icone nome={f.icone} className="size-4 text-text-muted" />
            {f.rotulo}
          </dt>
          <dd className="mt-1 text-base wrap-anywhere text-text-strong">
            {f.valor}
          </dd>
        </div>
      ))}
    </dl>
  );
}

/** Lista com marcador discreto, para documentos e passos. */
export function Lista({ itens }: { itens: string[] }) {
  return (
    <ul className="max-w-prose space-y-2">
      {itens.map((item) => (
        <li key={item} className="flex gap-2 text-text-strong">
          <Icone nome="chevron-right" className="mt-1.5 size-4 text-accent" />
          <span>{item}</span>
        </li>
      ))}
    </ul>
  );
}

export interface Migalha {
  href?: string;
  rotulo: string;
}

/** Trilha das páginas internas; o último item é a página atual e repete o h1. */
export function Trilha({ trilha }: { trilha: Migalha[] }) {
  return (
    <nav
      aria-label="Trilha de navegação"
      className="border-b border-border bg-surface print:hidden"
    >
      <ol className="container-page flex items-center gap-1.5 py-2.5 text-sm">
        <li className="shrink-0">
          <Link href="/" className="link-nav">
            Início
          </Link>
        </li>
        {trilha.map((m) => (
          <li
            key={m.rotulo}
            className={`flex items-center gap-1.5 ${m.href ? 'shrink-0' : 'min-w-0'}`}
          >
            <Icone nome="chevron-right" className="size-3.5 text-text-muted" />
            {m.href ? (
              <Link href={m.href} className="link-nav">
                {m.rotulo}
              </Link>
            ) : (
              <span
                aria-current="page"
                className="truncate font-medium text-text-muted"
              >
                {m.rotulo}
              </span>
            )}
          </li>
        ))}
      </ol>
    </nav>
  );
}

export function LinkExterno({
  href,
  children,
}: {
  href: string;
  children: ReactNode;
}) {
  return (
    <a
      href={href}
      target="_blank"
      rel="noopener noreferrer"
      className="link-texto inline-flex items-center gap-1 wrap-anywhere"
    >
      {children}
      <Icone nome="external-link" className="size-3.5" />
      <span className="sr-only">(abre em nova aba)</span>
    </a>
  );
}

/** A frase de erro sob um campo, ligada a ele pelo `aria-describedby`. */
export function ErroDoCampo({ id, texto }: { id: string; texto?: string }) {
  return texto ? (
    <p id={id} className="mt-1.5 text-sm font-semibold text-danger">
      {texto}
    </p>
  ) : null;
}
