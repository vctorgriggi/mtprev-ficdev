'use client';

import { useEffect, useRef, useState } from 'react';

import { classeBotao } from '@/core/publico/estilos';
import { Icone } from '@/core/publico/icone';
import { ouvirPergunta } from '@/features/orientacao/acoes';
import { FALA_MAXIMA_S } from '@/features/orientacao/tipos';
import { duracao } from '@/features/solicitacoes/gravacao';

import { useGravacao } from './use-gravacao';

/**
 * Perguntar falando: grava, transforma em texto e envia como se a pessoa tivesse digitado. O que
 * o assistente entendeu aparece na conversa, como pergunta.
 */
export function PerguntaFalada({
  ocupado,
  aoEntender,
}: {
  /** O assistente está respondendo: a próxima pergunta espera. */
  ocupado: boolean;
  aoEntender: (texto: string) => void;
}) {
  const [ouvindo, setOuvindo] = useState(false);
  const [erro, setErro] = useState<string | null>(null);
  const enviar = useRef<HTMLButtonElement>(null);
  const falar = useRef<HTMLButtonElement>(null);
  // O botão usado some: quem está no teclado segue no próximo, não no começo da página.
  const focoAqui = useRef(false);
  const { suportado, estado, gravar, parar, cancelar } = useGravacao({
    maximoS: FALA_MAXIMA_S,
    aoFalhar: setErro,
    aoTerminar: async (arquivo) => {
      setOuvindo(true);
      const form = new FormData();
      form.set('audio', arquivo);
      try {
        const r = await ouvirPergunta(form);
        if (r.ok) aoEntender(r.texto);
        else setErro(r.erro);
      } catch {
        // A ação nem chegou ao servidor: a rede caiu no meio do envio.
        setErro('Não foi possível enviar o áudio. Confira a conexão.');
      } finally {
        setOuvindo(false);
      }
    },
  });
  const gravando = estado.tipo === 'gravando';

  useEffect(() => {
    if (!focoAqui.current) return;
    if (gravando) enviar.current?.focus();
    else if (!ouvindo) falar.current?.focus();
  }, [gravando, ouvindo]);

  if (!suportado) return null;
  return (
    <div className="contents">
      <span className="sr-only" aria-live="polite">
        {gravando ? 'Gravando. Fale a sua pergunta.' : ''}
        {ouvindo ? 'Ouvindo o seu áudio.' : ''}
      </span>
      {gravando ? (
        <>
          <button
            ref={enviar}
            type="button"
            onClick={parar}
            className={classeBotao()}
          >
            Enviar áudio
          </button>
          <button
            type="button"
            onClick={cancelar}
            className={classeBotao('ghost')}
          >
            Cancelar
          </button>
          <span className="inline-flex items-center gap-2 text-sm font-semibold text-danger">
            <span
              className="size-2.5 rounded-full bg-danger motion-safe:animate-pulse"
              aria-hidden="true"
            />
            {duracao(estado.segundos)}
          </span>
        </>
      ) : (
        <button
          ref={falar}
          type="button"
          disabled={ocupado || ouvindo || estado.tipo === 'pedindo'}
          onClick={() => {
            focoAqui.current = true;
            setErro(null);
            void gravar();
          }}
          className={classeBotao('ghost')}
        >
          <Icone nome="microfone" className="size-5" />
          {ouvindo
            ? 'Ouvindo…'
            : estado.tipo === 'pedindo'
              ? 'Permita o microfone…'
              : 'Falar'}
        </button>
      )}
      {erro && (
        <p role="alert" className="w-full text-sm font-semibold text-danger">
          {erro}
        </p>
      )}
    </div>
  );
}
