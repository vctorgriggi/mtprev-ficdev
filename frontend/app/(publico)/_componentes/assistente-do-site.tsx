'use client';

import {
  createContext,
  type ReactNode,
  type RefObject,
  useContext,
  useRef,
  useState,
} from 'react';

import type { ControleConversa } from './conversa';

type Assistente = {
  aberto: boolean;
  abrir: () => void;
  fechar: () => void;
  /** A conversa do chat flutuante, presa pelo ref quando o catálogo chega. */
  conversa: RefObject<ControleConversa | null>;
  /** Abre o chat e manda a pergunta; falso se o chat ainda não carregou. */
  perguntar: (texto: string) => boolean;
};

const ContextoAssistente = createContext<Assistente | null>(null);

/**
 * Uma conversa só para o site inteiro: mora no chat flutuante, que fica no layout e atravessa a
 * navegação. A home não tem conversa própria; a entrada dela pergunta por aqui.
 */
export function ProvedorAssistente({ children }: { children: ReactNode }) {
  const [aberto, setAberto] = useState(false);
  const conversa = useRef<ControleConversa | null>(null);

  function perguntar(texto: string) {
    if (!conversa.current) return false;
    conversa.current.perguntar(texto);
    setAberto(true);
    return true;
  }

  return (
    <ContextoAssistente
      value={{
        aberto,
        abrir: () => setAberto(true),
        fechar: () => setAberto(false),
        conversa,
        perguntar,
      }}
    >
      {children}
    </ContextoAssistente>
  );
}

export function useAssistente() {
  const contexto = useContext(ContextoAssistente);
  if (!contexto) throw new Error('useAssistente fora do ProvedorAssistente');
  return contexto;
}
