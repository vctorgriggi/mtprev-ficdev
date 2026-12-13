'use client';

import {
  createContext,
  type ReactNode,
  useContext,
  useRef,
  useState,
  useTransition,
} from 'react';

import { perguntar } from '@/features/orientacao/acoes';
import {
  MAXIMO_DE_TURNOS,
  type Orientacao,
  type Turno,
} from '@/features/orientacao/tipos';
import { erroNaPergunta } from '@/features/orientacao/validacao';

export type Mensagem =
  | { id: number; papel: 'cidadao'; texto: string }
  | { id: number; papel: 'assistente'; orientacao: Orientacao };

const turno = (m: Mensagem): Turno =>
  m.papel === 'cidadao'
    ? { papel: 'cidadao', texto: m.texto }
    : { papel: 'assistente', texto: m.orientacao.texto };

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
};

const ContextoAssistente = createContext<Assistente | null>(null);

/**
 * Uma conversa só para o site inteiro, guardada no layout: a home, a página Dúvidas e o chat
 * flutuante só a mostram. Assim ela não se perde ao trocar de página, e a resposta que chega
 * depois de a pessoa sair da página ainda entra na conversa.
 */
export function ProvedorAssistente({ children }: { children: ReactNode }) {
  const [aberto, setAberto] = useState(false);
  const [chamadaVisivel, setChamadaVisivel] = useState(false);
  const [mensagens, setMensagens] = useState<Mensagem[]>([]);
  const [pergunta, setPergunta] = useState('');
  const [erro, setErro] = useState<string | null>(null);
  const [pensando, iniciar] = useTransition();
  const proximoId = useRef(0);

  function enviar(texto: string) {
    const limpo = texto.trim();
    const invalida = erroNaPergunta(limpo);
    if (invalida) return setErro(invalida);
    if (pensando) return;

    const historico = mensagens.slice(-MAXIMO_DE_TURNOS).map(turno);
    setErro(null);
    setPergunta('');
    setMensagens((atual) => [
      ...atual,
      { id: proximoId.current++, papel: 'cidadao', texto: limpo },
    ]);
    iniciar(async () => {
      const r = await perguntar(limpo, historico);
      if (!r.ok) {
        setErro(r.erro);
        setPergunta(limpo);
        // A pergunta volta para a caixa; some da conversa para não ir no histórico sem resposta.
        setMensagens((atual) => atual.slice(0, -1));
        return;
      }
      setMensagens((atual) => [
        ...atual,
        {
          id: proximoId.current++,
          papel: 'assistente',
          orientacao: r.orientacao,
        },
      ]);
    });
  }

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
