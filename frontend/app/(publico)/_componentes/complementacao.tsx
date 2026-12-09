'use client';

import { useActionState, useState } from 'react';

import { Aviso } from '@/core/publico/blocos';
import {
  classeBotao,
  CONTROLE,
  CONTROLE_ERRO,
  DICA,
  ROTULO,
} from '@/core/publico/estilos';
import type { EstadoComplementacao } from '@/features/solicitacoes/acoes';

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
export function FormularioComplementacao({
  acao,
}: {
  acao: AcaoComplementacao;
}) {
  const [estado, enviar, enviando] = useActionState<
    EstadoComplementacao,
    FormData
  >(acao, {});
  const [gravador, setGravador] = useState<SituacaoDoGravador>('vazio');

  return (
    <form
      action={enviar}
      noValidate
      className="space-y-6 rounded-card border border-border bg-surface p-6 shadow-card"
    >
      {estado.erro && (
        <Aviso
          tom="erro"
          titulo="A complementação não foi enviada"
          id="erro-complementacao"
        >
          <p>{estado.erro}</p>
        </Aviso>
      )}
      <div>
        <label htmlFor="texto-complementacao" className={ROTULO}>
          Sua resposta
        </label>
        <p id="texto-complementacao-dica" className={DICA}>
          Responda ao que falta com as suas palavras, anexe os documentos, ou os
          dois.
        </p>
        <textarea
          id="texto-complementacao"
          name="texto"
          rows={5}
          maxLength={5000}
          defaultValue={estado.texto}
          aria-describedby="texto-complementacao-dica"
          className={`mt-1.5 ${CONTROLE} ${estado.erro ? CONTROLE_ERRO : ''}`}
        />
      </div>
      <GravadorDeAudio aoMudar={setGravador} />
      <CampoArquivos
        rotulo="Documentos"
        recusasDoServidor={estado.recusas}
        jaAnexados={gravador === 'gravado' ? 1 : 0}
      />
      <div>
        <button
          type="submit"
          disabled={enviando || gravador === 'gravando'}
          aria-describedby={gravador === 'gravando' ? 'enviar-dica' : undefined}
          className={classeBotao()}
        >
          {enviando ? 'Enviando…' : 'Enviar complementação'}
        </button>
        {gravador === 'gravando' && (
          <p id="enviar-dica" className={`mt-1.5 ${DICA}`}>
            Pare a gravação para enviar.
          </p>
        )}
      </div>
    </form>
  );
}
