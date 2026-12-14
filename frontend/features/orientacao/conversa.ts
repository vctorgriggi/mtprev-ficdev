import { useRef, useState, useTransition } from 'react';

import type { RespostaChat } from './acoes';
import { MAXIMO_DE_TURNOS, type Orientacao, type Turno } from './tipos';
import { erroNaPergunta } from './validacao';

export type Mensagem<Extra extends object = object> =
  | { id: number; papel: 'cidadao'; texto: string }
  | ({ id: number; papel: 'assistente'; orientacao: Orientacao } & Extra);

// O contrato da API chama de "cidadao" quem pergunta, seja o segurado, seja o servidor.
const turno = (m: Mensagem): Turno =>
  m.papel === 'cidadao'
    ? { papel: 'cidadao', texto: m.texto }
    : { papel: 'assistente', texto: m.orientacao.texto };

/**
 * A conversa com o assistente, do site ou do painel: o histórico que vai à API, a pergunta que
 * volta para a caixa quando a resposta falha. `extra` acrescenta o que cada lado guarda em cada
 * resposta.
 */
export function useConversa<Extra extends object = object>(
  perguntar: (pergunta: string, historico: Turno[]) => Promise<RespostaChat>,
  extra: () => Extra,
) {
  const [mensagens, setMensagens] = useState<Mensagem<Extra>[]>([]);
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
          ...extra(),
        },
      ]);
    });
  }

  return { mensagens, pergunta, setPergunta, erro, pensando, enviar };
}
