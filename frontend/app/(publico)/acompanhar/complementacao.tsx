'use client';

import { useActionState } from 'react';

import { Aviso } from '@/core/publico/blocos';
import {
  classeBotao,
  CONTROLE,
  CONTROLE_ERRO,
  DICA,
  ROTULO,
} from '@/core/publico/estilos';
import {
  complementarPedido,
  type EstadoComplementacao,
} from '@/features/solicitacoes/acoes';

import { CampoArquivos } from '../_componentes/campo-arquivos';

/** Só aparece quando o pedido espera o cidadão; o protocolo e o código vêm do cookie da consulta. */
export function FormularioComplementacao() {
  const [estado, enviar, enviando] = useActionState<
    EstadoComplementacao,
    FormData
  >(complementarPedido, {});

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
      <CampoArquivos rotulo="Documentos" recusasDoServidor={estado.recusas} />
      <button type="submit" disabled={enviando} className={classeBotao()}>
        {enviando ? 'Enviando…' : 'Enviar complementação'}
      </button>
    </form>
  );
}
