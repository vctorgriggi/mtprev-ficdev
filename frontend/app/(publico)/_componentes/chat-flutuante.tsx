'use client';

import { usePathname } from 'next/navigation';
import { useEffect, useId, useRef, useState } from 'react';

import { classeBotao } from '@/core/publico/estilos';
import { Icone } from '@/core/publico/icone';
import { sugestoesDaPagina } from '@/features/orientacao/sugestoes';

import { Conversa } from './conversa';

/**
 * O assistente em qualquer página do site, num painel que abre do canto. Mora no layout: a
 * conversa continua de uma página para outra. Na página Dúvidas some, porque ela já é o chat.
 * Só o endereço da página escolhe as sugestões; nada da tela vai ao assistente.
 */
export function ChatFlutuante({
  perguntaDoServico,
}: {
  perguntaDoServico: Readonly<Record<string, string>>;
}) {
  const caminho = usePathname();
  const [aberto, setAberto] = useState(false);
  const id = useId();
  const botao = useRef<HTMLButtonElement>(null);
  const painel = useRef<HTMLElement>(null);

  useEffect(() => {
    if (aberto) painel.current?.querySelector('textarea')?.focus();
  }, [aberto]);

  function fechar() {
    setAberto(false);
    botao.current?.focus();
  }

  // Escondido, e não desmontado: voltar da página Dúvidas não apaga a conversa.
  return (
    <div className={caminho === '/duvidas' ? 'hidden' : 'print:hidden'}>
      <section
        ref={painel}
        id={`${id}-painel`}
        role="dialog"
        aria-labelledby={`${id}-titulo`}
        hidden={!aberto}
        onKeyDown={(e) => {
          if (e.key === 'Escape') fechar();
        }}
        className="fixed inset-0 z-40 flex flex-col bg-surface sm:inset-auto sm:right-6 sm:bottom-24 sm:h-[min(40rem,calc(100dvh-8rem))] sm:w-[26rem] sm:rounded-card sm:border sm:border-border sm:shadow-card"
      >
        <header className="flex items-start gap-3 border-b border-border px-4 py-3">
          <div className="min-w-0 flex-1">
            <h2
              id={`${id}-titulo`}
              className="flex items-center gap-1.5 font-semibold text-text-strong"
            >
              <Icone nome="conversa" className="size-5" />
              Assistente virtual
            </h2>
            <p className="mt-0.5 text-sm text-pretty text-text-muted">
              Um programa de computador, não um servidor do MTPrev. Responde com
              os documentos oficiais e não decide sobre benefícios.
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
        <div className="flex-1 overflow-y-auto overscroll-contain px-4 py-4">
          <Conversa
            compacta
            sugestoes={sugestoesDaPagina(caminho, perguntaDoServico)}
          />
        </div>
      </section>
      <button
        ref={botao}
        type="button"
        aria-expanded={aberto}
        aria-controls={`${id}-painel`}
        onClick={() => (aberto ? fechar() : setAberto(true))}
        className={`fixed right-6 bottom-6 z-40 min-h-12 ${classeBotao()} ${aberto ? 'max-sm:hidden' : ''}`}
      >
        <Icone nome={aberto ? 'fechar' : 'conversa'} className="size-5" />
        {aberto ? 'Fechar' : 'Tire suas dúvidas'}
      </button>
    </div>
  );
}
