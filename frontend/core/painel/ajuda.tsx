'use client';

import { createContext, use } from 'react';

/** O que a conversa faz quando a pergunta chega de fora dela. */
export interface Receptor {
  perguntar: (texto: string) => void;
  /** Começa a pergunta na caixa, se ela estiver vazia, para a pessoa completar. */
  rascunhar: (texto: string) => void;
}

/**
 * O assistente de consulta mora no layout, fora da página: trocar de tela não perde a conversa.
 * Abre pelo campo da barra, pelo atalho da tela do pedido ou, em tela estreita, pelo ícone. A
 * moldura guarda o estado; quem abre e a conversa o leem daqui.
 */
export interface Ajuda {
  aberto: boolean;
  /** Abre a conversa; o `gatilho` recebe o foco de volta ao fechar. */
  abrir: (gatilho: HTMLElement, rascunho?: string) => void;
  /** Abre e já envia a pergunta. */
  perguntar: (gatilho: HTMLElement, texto: string) => void;
  fechar: () => void;
  idPainel: string;
  /** A conversa se registra ao montar e sai ao desmontar. */
  registrar: (receptor: Receptor | null) => void;
}

export const ContextoAjuda = createContext<Ajuda | null>(null);

export const useAjuda = () => use(ContextoAjuda);
