'use client';

import { usePathname, useSearchParams } from 'next/navigation';
import { Suspense, useEffect, useRef, useState } from 'react';

import estilos from './barra-progresso.module.css';

/** Abaixo disso a navegação parece instantânea: a barra nem aparece (sem piscar). */
const LIMIAR_MS = 175;
/** Navegação que não terminou nesse tempo foi abandonada; a barra some. */
const DESISTENCIA_MS = 15_000;
const EVENTO = 'mtprev:navegando';

/** Para navegação que não nasce de clique em link nem de formulário GET, como `router.push`. */
export function avisarNavegacao() {
  window.dispatchEvent(new Event(EVENTO));
}

const urlAtual = () => location.pathname + location.search;

function destinoDoClique(e: MouseEvent): URL | null {
  if (e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey)
    return null;
  const link = (e.target as Element | null)?.closest('a');
  if (!link || link.target || link.hasAttribute('download')) return null;
  return new URL(link.href, location.href);
}

const mudaDePagina = (url: URL) =>
  url.origin === location.origin && url.pathname + url.search !== urlAtual();

function Barra() {
  const pathname = usePathname();
  const busca = useSearchParams().toString();
  const local = busca ? `${pathname}?${busca}` : pathname;
  // URL de onde a navegação saiu; enquanto for a atual, está carregando.
  const [origem, setOrigem] = useState<string | null>(null);
  const espera = useRef<number>(undefined);
  const desistencia = useRef<number>(undefined);

  useEffect(() => {
    const iniciar = () => {
      const saida = urlAtual();
      window.clearTimeout(espera.current);
      window.clearTimeout(desistencia.current);
      espera.current = window.setTimeout(() => {
        // Se a URL já mudou, a navegação foi rápida: nada a mostrar.
        if (urlAtual() === saida) setOrigem(saida);
      }, LIMIAR_MS);
      desistencia.current = window.setTimeout(
        () => setOrigem(null),
        DESISTENCIA_MS,
      );
    };
    // Captura: roda antes do onClick do <Link>, que cancela o clique nativo.
    const aoClicar = (e: MouseEvent) => {
      const destino = destinoDoClique(e);
      if (destino && mudaDePagina(destino)) iniciar();
    };
    const aoEnviar = (e: SubmitEvent) => {
      const form = e.target as HTMLFormElement;
      if (form.method !== 'get') return;
      const destino = new URL(form.action);
      for (const [campo, valor] of new FormData(form))
        if (typeof valor === 'string')
          destino.searchParams.append(campo, valor);
      if (mudaDePagina(destino)) iniciar();
    };
    document.addEventListener('click', aoClicar, true);
    document.addEventListener('submit', aoEnviar, true);
    window.addEventListener(EVENTO, iniciar);
    return () => {
      document.removeEventListener('click', aoClicar, true);
      document.removeEventListener('submit', aoEnviar, true);
      window.removeEventListener(EVENTO, iniciar);
      window.clearTimeout(espera.current);
      window.clearTimeout(desistencia.current);
    };
  }, []);

  if (origem === null) return null;
  const chegou = origem !== local;
  return (
    <div
      aria-hidden="true"
      className={`${estilos.barra} ${chegou ? estilos.fim : estilos.carregando}`}
      onTransitionEnd={(e) => {
        if (chegou && e.propertyName === 'opacity') setOrigem(null);
      }}
    />
  );
}

/** Barra fina no topo durante navegações lentas, como a do Portal da Inovação. */
export function BarraProgresso() {
  return (
    <Suspense fallback={null}>
      <Barra />
    </Suspense>
  );
}
