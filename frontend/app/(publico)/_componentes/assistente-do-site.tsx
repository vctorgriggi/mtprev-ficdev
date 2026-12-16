'use client';

import {
  createContext,
  type ReactNode,
  useCallback,
  useContext,
  useState,
} from 'react';

import { perguntar } from '@/features/orientacao/acoes';
import {
  type Mensagem as MensagemDaConversa,
  useConversa,
} from '@/features/orientacao/conversa';
import type {
  MeuPedidoRegistrado,
  PedidoRegistrado,
} from '@/features/solicitacoes/tipos';

export type Mensagem = MensagemDaConversa<{
  /** A chave de idempotência do pedido feito a partir desta resposta. */
  chavePedido: string;
}>;

/** O pedido que saiu do cartão de uma resposta: pelo portal, com código, ou pela conta. */
export type PedidoFeito =
  { registrado: PedidoRegistrado } | { meuPedido: MeuPedidoRegistrado };

type Assistente = {
  /** O chat flutuante. */
  aberto: boolean;
  /** A chamada do hero está na tela: o botão flutuante, igual a ela, sai de cena. */
  chamadaVisivel: boolean;
  setChamadaVisivel: (visivel: boolean) => void;
  abrir: () => void;
  fechar: () => void;
  mensagens: Mensagem[];
  pensando: boolean;
  erro: string | null;
  /** O rascunho da caixa de pergunta, que acompanha a conversa de um lugar para outro. */
  pergunta: string;
  setPergunta: (texto: string) => void;
  enviar: (texto: string) => void;
  /** Por id da resposta. O cartão aparece na página Dúvidas e no chat flutuante escondido;
   *  guardado aqui, o pedido feito num não fica por fazer no outro. */
  pedidos: Readonly<Record<number, PedidoFeito>>;
  guardarPedido: (mensagem: number, pedido: PedidoFeito) => void;
};

const ContextoAssistente = createContext<Assistente | null>(null);

/**
 * Uma conversa só para o site inteiro, guardada no layout: a página Dúvidas e o chat flutuante
 * só a mostram, e o atalho da home pergunta nela. Assim ela não se perde ao trocar de página, e
 * a resposta que chega depois de a pessoa sair da página ainda entra na conversa.
 */
export function ProvedorAssistente({ children }: { children: ReactNode }) {
  const [aberto, setAberto] = useState(false);
  const [chamadaVisivel, setChamadaVisivel] = useState(false);
  const [pedidos, setPedidos] = useState<Record<number, PedidoFeito>>({});
  const { mensagens, pergunta, setPergunta, erro, pensando, enviar } =
    useConversa(perguntar, () => ({ chavePedido: crypto.randomUUID() }));
  // Estável: o cartão a chama num efeito que depende dela.
  const guardarPedido = useCallback(
    (mensagem: number, pedido: PedidoFeito) =>
      setPedidos((atual) => ({ ...atual, [mensagem]: pedido })),
    [],
  );

  return (
    <ContextoAssistente
      value={{
        aberto,
        chamadaVisivel,
        setChamadaVisivel,
        abrir: () => setAberto(true),
        fechar: () => setAberto(false),
        mensagens,
        pensando,
        erro,
        pergunta,
        setPergunta,
        enviar,
        pedidos,
        guardarPedido,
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
