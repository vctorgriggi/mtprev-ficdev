'use client';

import { useActionState, useEffect, useId, useRef, useState } from 'react';

import { Aviso } from '@/core/publico/blocos';
import {
  classeBotao,
  CONTROLE,
  CONTROLE_ERRO,
  DICA,
  ROTULO,
} from '@/core/publico/estilos';
import type { EstadoComplementacao } from '@/features/solicitacoes/acoes';
import type { PedidoRegistrado } from '@/features/solicitacoes/tipos';
import { TEXTO_MAXIMO } from '@/features/solicitacoes/validacao';

import { CampoArquivos } from './campo-arquivos';
import { GravadorDeAudio, type SituacaoDoGravador } from './gravador-audio';

export type AcaoComplementacao = (
  anterior: EstadoComplementacao,
  form: FormData,
) => Promise<EstadoComplementacao>;

/**
 * Só aparece quando o pedido espera o cidadão. Quem diz de qual pedido é a ação: no portal, o
 * cookie da consulta; na área do segurado, o protocolo amarrado à sessão.
 */
function Enviada() {
  const id = useId();
  const aviso = useRef<HTMLDivElement>(null);
  // O botão de enviar some com o formulário: o foco vai para a confirmação.
  useEffect(() => aviso.current?.focus(), []);
  return (
    <div ref={aviso} tabIndex={-1} className="outline-none">
      <Aviso tom="sucesso" titulo="Complementação enviada" id={id}>
        <p>
          Recebemos o que você enviou. O pedido voltou para análise, e um
          servidor do MTPrev confere tudo antes de responder.
        </p>
      </Aviso>
    </div>
  );
}

export function FormularioComplementacao({
  acao,
  emCartao = true,
  pedido,
}: {
  acao: AcaoComplementacao;
  /** Na conversa: o pedido da consulta feita nela, que vai no corpo do envio. */
  pedido?: PedidoRegistrado;
  /** Na conversa, o formulário já está dentro da resposta do assistente: sem moldura própria. */
  emCartao?: boolean;
}) {
  const id = useId();
  const [estado, enviar, enviando] = useActionState<
    EstadoComplementacao,
    FormData
  >(acao, {});
  const [gravador, setGravador] = useState<SituacaoDoGravador>('vazio');
  if (estado.enviada) return <Enviada />;

  return (
    <form
      action={enviar}
      noValidate
      className={
        emCartao
          ? 'space-y-6 rounded-card border border-border bg-surface p-6 shadow-card'
          : 'space-y-5'
      }
    >
      {pedido && (
        <>
          <input type="hidden" name="protocolo" value={pedido.protocolo} />
          <input type="hidden" name="codigo" value={pedido.codigo} />
        </>
      )}
      {estado.erro && (
        <Aviso
          tom="erro"
          titulo="A complementação não foi enviada"
          id={`${id}-erro`}
        >
          <p>{estado.erro}</p>
        </Aviso>
      )}
      <div>
        <label htmlFor={`${id}-texto`} className={ROTULO}>
          Sua resposta
        </label>
        <p id={`${id}-dica`} className={DICA}>
          Responda ao que falta com as suas palavras, anexe os documentos, ou os
          dois.
        </p>
        <textarea
          id={`${id}-texto`}
          name="texto"
          rows={5}
          maxLength={TEXTO_MAXIMO}
          defaultValue={estado.texto}
          aria-describedby={`${id}-dica`}
          className={`mt-1.5 ${CONTROLE} ${estado.erro ? CONTROLE_ERRO : ''}`}
        />
      </div>
      <GravadorDeAudio aoMudar={setGravador} />
      <CampoArquivos
        rotulo="Documentos"
        recusasDoServidor={estado.recusas}
        jaAnexados={gravador === 'gravado' ? 1 : 0}
        comGravacao
      />
      <div>
        <button
          type="submit"
          disabled={enviando || gravador === 'gravando'}
          aria-describedby={
            gravador === 'gravando' ? `${id}-enviar-dica` : undefined
          }
          className={classeBotao()}
        >
          {enviando ? 'Enviando…' : 'Enviar complementação'}
        </button>
        {gravador === 'gravando' && (
          <p id={`${id}-enviar-dica`} className={`mt-1.5 ${DICA}`}>
            Pare a gravação para enviar.
          </p>
        )}
      </div>
    </form>
  );
}
