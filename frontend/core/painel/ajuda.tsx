'use client';

import { createContext, use } from 'react';

/**
 * O assistente de consulta abre pelo item no pé do menu, mas o painel dele mora fora das gavetas
 * do menu: dentro da gaveta do celular, fecharia junto com ela e perderia a conversa. A moldura
 * guarda o estado; o item e o painel o leem daqui.
 */
export interface Ajuda {
  aberto: boolean;
  /** O item que abre: há um no menu do celular e outro no do computador. */
  abrir: (gatilho: HTMLElement) => void;
  /** Fecha e devolve o foco ao item que abriu. */
  fechar: () => void;
  idPainel: string;
}

export const ContextoAjuda = createContext<Ajuda | null>(null);

export const useAjuda = () => use(ContextoAjuda);
