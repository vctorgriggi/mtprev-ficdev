'use client';

import { usePathname } from 'next/navigation';
import { useEffect, useId, useRef, useSyncExternalStore } from 'react';

import { prenderFoco } from '@/core/lib/foco';
import { classeBotao } from '@/core/publico/estilos';
import { Icone } from '@/core/publico/icone';
import { sugestoesDaPagina } from '@/features/orientacao/sugestoes';

import { useAssistente } from './assistente-do-site';
import { AvatarAssistente } from './avatar-assistente';
import { Conversa } from './conversa';
import type { ServicoDoPedido } from './pedido-na-conversa';

/**
 * O assistente em qualquer página do site, num painel que abre do canto. Mora no layout: a
 * conversa, guardada no ProvedorAssistente, continua de uma página para outra; o atalho da home
 * o abre. Na página Dúvidas some, porque ela mostra a mesma conversa no corpo da página.
 * Só o endereço da página escolhe as sugestões; nada da tela vai ao assistente.
 */
export function ChatFlutuante({
  perguntaDoServico,
  servicos,
}: {
  perguntaDoServico: Readonly<Record<string, string>>;
  servicos: readonly ServicoDoPedido[];
}) {
  const caminho = usePathname();
  const {
    aberto,
    abrir,
    fechar: fecharPainel,
    chamadaVisivel,
  } = useAssistente();
  const escondido = caminho === '/duvidas';
  const telaCheia = useTelaCheia();
  const id = useId();
  const botao = useRef<HTMLButtonElement>(null);
  const painel = useRef<HTMLElement>(null);

  useEffect(() => {
    if (aberto) painel.current?.querySelector('textarea')?.focus();
  }, [aberto]);

  function fechar() {
    fecharPainel();
    botao.current?.focus();
  }

  // Escondido, e não desmontado: voltar da página Dúvidas não apaga a conversa.
  return (
    <div className={escondido ? 'hidden' : 'print:hidden'}>
      {/* Fechado, fica invisível e inerte em vez de sair da página: assim a transição roda e a
          conversa não se perde. A visibilidade só transiciona ao fechar: ao abrir, um painel
          ainda invisível recusaria o foco. No computador, longe da borda do VLibras. */}
      <section
        ref={painel}
        id={`${id}-painel`}
        role="dialog"
        // No celular cobre a tela e prende o foco; no computador a página segue usável ao lado.
        aria-modal={telaCheia}
        aria-labelledby={`${id}-titulo`}
        inert={!aberto}
        onKeyDown={(e) => {
          if (e.key === 'Escape') fechar();
          else if (telaCheia) prenderFoco(e, painel.current);
        }}
        className={`fixed inset-0 z-40 flex origin-bottom-right flex-col bg-surface duration-200 ease-out-cubic motion-reduce:transition-none sm:inset-auto sm:right-16 sm:bottom-24 sm:h-[min(40rem,calc(100dvh-8rem))] sm:w-[26rem] sm:rounded-card sm:border sm:border-border sm:shadow-card ${aberto ? 'visible translate-y-0 scale-100 opacity-100 transition-[opacity,translate,scale]' : 'invisible translate-y-2 scale-[0.98] opacity-0 transition-[opacity,translate,scale,visibility]'}`}
      >
        <header className="flex items-start gap-3 border-b border-border px-4 py-3">
          <AvatarAssistente />
          <div className="min-w-0 flex-1">
            <h2 id={`${id}-titulo`} className="font-semibold text-text-strong">
              Assistente virtual
            </h2>
            <p className="mt-0.5 text-sm text-pretty text-text-muted">
              Um programa, não um servidor. Responde com os documentos oficiais.
            </p>
          </div>
          <button
            type="button"
            onClick={fechar}
            aria-label="Fechar o assistente"
            className="grid size-11 shrink-0 place-items-center rounded-btn text-text-muted hover:bg-primary/10 hover:text-text-strong"
          >
            <Icone nome="fechar" className="size-5" />
          </button>
        </header>
        <Conversa
          compacta
          ativa={aberto && !escondido}
          sugestoes={sugestoesDaPagina(caminho, perguntaDoServico)}
          servicos={servicos}
        />
      </section>
      <button
        ref={botao}
        type="button"
        aria-expanded={aberto}
        aria-controls={`${id}-painel`}
        onClick={() => (aberto ? fechar() : abrir())}
        className={`fixed right-6 bottom-6 z-40 min-h-12 sm:right-16 ${classeBotao()} ${aberto ? 'max-sm:hidden' : ''}`}
        // `hidden` perderia para o `inline-flex` do botão; o estilo direto vence.
        style={chamadaVisivel && !aberto ? { display: 'none' } : undefined}
      >
        <Icone nome={aberto ? 'fechar' : 'conversa'} className="size-5" />
        {aberto ? 'Fechar' : 'Fale com o assistente'}
      </button>
    </div>
  );
}

// O `sm` do Tailwind: abaixo dele o painel ocupa a tela inteira.
const TELA_PEQUENA = '(max-width: 39.999rem)';

function useTelaCheia() {
  return useSyncExternalStore(
    (avisar) => {
      const midia = matchMedia(TELA_PEQUENA);
      midia.addEventListener('change', avisar);
      return () => midia.removeEventListener('change', avisar);
    },
    () => matchMedia(TELA_PEQUENA).matches,
    () => false,
  );
}
