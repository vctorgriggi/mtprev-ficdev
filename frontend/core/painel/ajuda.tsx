'use client';

import { createContext, use } from 'react';

/**
 * O assistente de consulta abre pelo botão da barra e mora no layout, fora da página: trocar de
 * tela não perde a conversa. A moldura guarda o estado; o botão e o painel o leem daqui.
 */
export interface Ajuda {
  aberto: boolean;
  /** O botão que abre: um com nome e, no celular, um só com o ícone. */
  abrir: (gatilho: HTMLElement) => void;
  /** Fecha e devolve o foco ao item que abriu. */
  fechar: () => void;
  idPainel: string;
}

export const ContextoAjuda = createContext<Ajuda | null>(null);

export const useAjuda = () => use(ContextoAjuda);
