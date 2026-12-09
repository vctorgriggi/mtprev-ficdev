'use client';

import Link from 'next/link';
import { usePathname } from 'next/navigation';
import { Suspense } from 'react';

const LINKS = [
  { href: '/servicos', rotulo: 'Serviços' },
  { href: '/simulador', rotulo: 'Simular aposentadoria' },
  { href: '/duvidas', rotulo: 'Tire dúvidas' },
  { href: '/acompanhar', rotulo: 'Acompanhar pedido' },
];

const ehAtual = (atual: string | null, href: string) =>
  atual !== null && (atual === href || atual.startsWith(`${href}/`));

/** Página atual: barra embaixo + peso, não só a cor; `aria-current` para o leitor de tela. */
function Links({ atual }: { atual: string | null }) {
  return (
    <nav aria-label="Principal">
      <ul className="flex flex-wrap items-center gap-x-6 gap-y-2">
        {LINKS.map((l) => (
          <li key={l.href}>
            <Link
              href={l.href}
              aria-current={ehAtual(atual, l.href) ? 'page' : undefined}
              className="border-b-2 border-transparent py-1 font-semibold text-text-strong transition-colors hover:border-border hover:text-link aria-[current=page]:border-primary aria-[current=page]:text-link"
            >
              {l.rotulo}
            </Link>
          </li>
        ))}
      </ul>
    </nav>
  );
}

function LinksComRota() {
  return <Links atual={usePathname()} />;
}

// A rota só existe na requisição: sem o Suspense, a página dinâmica não pré-renderiza a moldura.
export function NavegacaoPrincipal() {
  return (
    <Suspense fallback={<Links atual={null} />}>
      <LinksComRota />
    </Suspense>
  );
}
