'use client';

import { useEffect, useRef } from 'react';

import { Icone } from '@/core/publico/icone';

import { useAssistente } from './assistente-do-site';

/**
 * A chamada do hero: abre o chat do site, a janelinha que segue a pessoa pelas páginas. As
 * sugestões já mandam a pergunta. A conversa nunca roda no hero, que assim não cresce.
 */
export function AtalhoAssistente({
  sugestoes,
}: {
  sugestoes: readonly { rotulo: string; pergunta: string }[];
}) {
  const { abrir, enviar, setChamadaVisivel } = useAssistente();
  const chamada = useRef<HTMLButtonElement>(null);
  useEffect(() => {
    const alvo = chamada.current;
    if (!alvo) return;
    const observador = new IntersectionObserver(([e]) =>
      setChamadaVisivel(e?.isIntersecting ?? false),
    );
    observador.observe(alvo);
    return () => {
      observador.disconnect();
      setChamadaVisivel(false);
    };
  }, [setChamadaVisivel]);
  return (
    <div className="mt-7">
      <button
        ref={chamada}
        type="button"
        onClick={abrir}
        className="inline-flex min-h-12 items-center gap-2.5 rounded-btn bg-white py-2 pr-5 pl-2 font-semibold text-band-to shadow-card transition-colors hover:bg-white/90 focus-visible:outline-white"
      >
        <span
          aria-hidden="true"
          className="grid size-8 place-items-center rounded-full bg-primary text-primary-fg ring-2 ring-accent"
        >
          <Icone nome="conversa" className="size-4" />
        </span>
        Fale com o assistente
      </button>
      <p className="mt-5 text-sm font-semibold text-white/85">
        Ou comece por uma destas:
      </p>
      <ul className="mt-2 flex flex-wrap gap-2">
        {sugestoes.map((s) => (
          <li key={s.pergunta}>
            <button
              type="button"
              onClick={() => {
                enviar(s.pergunta);
                abrir();
              }}
              className="min-h-10 rounded-pill border border-white/40 px-3.5 py-1.5 text-left text-sm text-white transition-colors hover:bg-white/10 focus-visible:outline-white"
            >
              {s.rotulo}
            </button>
          </li>
        ))}
      </ul>
    </div>
  );
}
