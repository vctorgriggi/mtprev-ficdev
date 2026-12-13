'use client';

import Link from 'next/link';
import { usePathname } from 'next/navigation';
import { Suspense, useState } from 'react';

import { Icone } from './icone';
import {
  destinoDoPedido,
  LINK_AREA_DO_SEGURADO,
  LINKS_PRINCIPAIS as LINKS,
} from './links';

const ehAtual = (atual: string | null, href: string) =>
  atual !== null && (atual === href || atual.startsWith(`${href}/`));

/** Página atual: barra embaixo + peso, não só a cor; `aria-current` para o leitor de tela. */
function Links({ atual }: { atual: string | null }) {
  return (
    <nav aria-label="Principal">
      <ul className="flex items-center gap-x-6">
        {LINKS.map((l) => (
          <li key={l.href}>
            <Link
              href={l.href}
              aria-current={ehAtual(atual, l.href) ? 'page' : undefined}
              className="border-b-2 border-transparent py-1 font-semibold whitespace-nowrap text-text-strong transition-colors hover:border-border hover:text-link aria-[current=page]:border-primary aria-[current=page]:text-link"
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

function LinkDoPedido({
  atual,
  className,
}: {
  atual: string | null;
  className: string;
}) {
  return (
    <Link href={destinoDoPedido(atual)} className={className}>
      Fazer um pedido
    </Link>
  );
}

function LinkDoPedidoComRota({ className }: { className: string }) {
  return <LinkDoPedido atual={usePathname()} className={className} />;
}

export function BotaoDoPedido({ className }: { className: string }) {
  return (
    <Suspense fallback={<LinkDoPedido atual={null} className={className} />}>
      <LinkDoPedidoComRota className={className} />
    </Suspense>
  );
}

const ID_MENU = 'menu-compacto';

/**
 * Abaixo do desktop, os links não cabem numa linha com a marca e o pedido: ficam atrás de um
 * botão. Devolve o botão e a lista; a lista desce para uma linha inteira da barra.
 */
function Menu({ atual }: { atual: string | null }) {
  const [aberto, setAberto] = useState(false);
  return (
    <>
      <button
        type="button"
        aria-expanded={aberto}
        aria-controls={ID_MENU}
        onClick={() => setAberto((a) => !a)}
        className="-mr-2 inline-flex items-center gap-1.5 rounded-btn p-2 text-sm font-semibold text-text-strong hover:text-link"
      >
        <Icone nome={aberto ? 'fechar' : 'menu'} className="size-6" />
        {/* No celular só o ícone cabe ao lado do pedido; o nome segue para o leitor de tela. */}
        <span className="sr-only sm:not-sr-only">Menu</span>
      </button>
      <nav
        id={ID_MENU}
        aria-label="Principal"
        hidden={!aberto}
        className="order-last basis-full border-t border-border"
      >
        <ul>
          {[...LINKS, LINK_AREA_DO_SEGURADO].map((l) => (
            <li key={l.href} className="border-b border-border last:border-b-0">
              <Link
                href={l.href}
                aria-current={ehAtual(atual, l.href) ? 'page' : undefined}
                className="block py-3 font-semibold text-text-strong hover:text-link aria-[current=page]:text-link"
              >
                {l.rotulo}
              </Link>
            </li>
          ))}
        </ul>
      </nav>
    </>
  );
}

function MenuComRota() {
  const atual = usePathname();
  // A chave fecha o menu quando a página muda.
  return <Menu key={atual} atual={atual} />;
}

export function MenuCompacto() {
  return (
    <Suspense fallback={<Menu atual={null} />}>
      <MenuComRota />
    </Suspense>
  );
}
