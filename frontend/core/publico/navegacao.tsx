'use client';

import Link from 'next/link';
import { usePathname } from 'next/navigation';
import { Suspense } from 'react';

const LINKS = [
  { href: '/servicos', rotulo: 'Serviços' },
  { href: '/solicitar', rotulo: 'Fazer um pedido' },
  { href: '/acompanhar', rotulo: 'Acompanhar pedido' },
];

/** Página atual: barra embaixo + peso, não só a cor; `aria-current` para o leitor de tela. */
function Links({ atual }: { atual: string | null }) {
  return (
    <nav aria-label="Principal">
      <ul className="flex flex-wrap items-center gap-x-5 gap-y-1">
        {LINKS.map((l) => {
          const ativo =
            atual !== null &&
            (atual === l.href || atual.startsWith(`${l.href}/`));
          return (
            <li key={l.href}>
              <Link
                href={l.href}
                aria-current={ativo ? 'page' : undefined}
                className="border-b-2 border-transparent py-0.5 text-sm text-primary-fg/85 uppercase underline-offset-4 hover:text-primary-fg hover:underline aria-[current=page]:border-primary-fg aria-[current=page]:font-semibold aria-[current=page]:text-primary-fg aria-[current=page]:hover:no-underline"
              >
                {l.rotulo}
              </Link>
            </li>
          );
        })}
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
