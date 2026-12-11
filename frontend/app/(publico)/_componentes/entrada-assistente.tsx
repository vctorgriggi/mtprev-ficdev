'use client';

import { useId, useState } from 'react';

import { classeBotao, CONTROLE, DICA, ROTULO } from '@/core/publico/estilos';
import { PERGUNTA_MAXIMO } from '@/features/orientacao/tipos';
import { erroNaPergunta } from '@/features/orientacao/validacao';

import { useAssistente } from './assistente-do-site';

/**
 * A porta de entrada da home: pergunta e sugestões. A conversa abre no chat do site, que tem
 * altura própria e segue a pessoa pelas outras páginas; aqui o hero não cresce com as respostas.
 */
export function EntradaAssistente({
  sugestoes,
}: {
  sugestoes: readonly string[];
}) {
  const id = useId();
  const { perguntar } = useAssistente();
  const [pergunta, setPergunta] = useState('');
  const [erro, setErro] = useState<string | null>(null);

  function enviar(texto: string) {
    const limpo = texto.trim();
    const invalida = erroNaPergunta(limpo);
    if (invalida) return setErro(invalida);
    if (!perguntar(limpo))
      return setErro('O assistente ainda está carregando. Tente de novo.');
    setErro(null);
    setPergunta('');
  }

  return (
    <div>
      <p className={ROTULO}>Experimente perguntar</p>
      <ul className="mt-2 flex flex-wrap gap-3">
        {sugestoes.map((s) => (
          <li key={s}>
            <button
              type="button"
              onClick={() => enviar(s)}
              className="min-h-12 rounded-pill border border-border bg-surface px-4 py-2.5 text-left text-text-strong hover:border-primary"
            >
              {s}
            </button>
          </li>
        ))}
      </ul>
      <form
        className="mt-6"
        onSubmit={(e) => {
          e.preventDefault();
          enviar(pergunta);
        }}
      >
        <label htmlFor={`${id}-pergunta`} className={ROTULO}>
          Sua pergunta
        </label>
        <p id={`${id}-dica`} className={DICA}>
          Não informe CPF, telefone nem outros dados pessoais.
        </p>
        <textarea
          id={`${id}-pergunta`}
          rows={3}
          maxLength={PERGUNTA_MAXIMO}
          value={pergunta}
          onChange={(e) => setPergunta(e.target.value)}
          onKeyDown={(e) => {
            if (
              e.key === 'Enter' &&
              !e.shiftKey &&
              !e.nativeEvent.isComposing
            ) {
              e.preventDefault();
              enviar(pergunta);
            }
          }}
          aria-invalid={Boolean(erro)}
          aria-describedby={erro ? `${id}-dica ${id}-erro` : `${id}-dica`}
          className={`mt-1.5 ${CONTROLE}`}
        />
        {erro && (
          <p
            id={`${id}-erro`}
            role="alert"
            className="mt-1.5 text-sm font-semibold text-danger"
          >
            {erro}
          </p>
        )}
        <button type="submit" className={`mt-3 ${classeBotao()}`}>
          Perguntar
        </button>
      </form>
    </div>
  );
}
