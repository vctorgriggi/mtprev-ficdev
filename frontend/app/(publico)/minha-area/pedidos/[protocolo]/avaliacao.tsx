'use client';

import { useActionState } from 'react';

import { Aviso } from '@/core/publico/blocos';
import { classeBotao, CONTROLE, DICA, ROTULO } from '@/core/publico/estilos';
import type { EstadoAvaliacao } from '@/features/segurado/acoes';
import { NOTAS, ROTULO_NOTA } from '@/features/segurado/tipos';
import { COMENTARIO_MAXIMO } from '@/features/segurado/validacao';

export function FormularioAvaliacao({
  acao,
}: {
  acao: (anterior: EstadoAvaliacao, form: FormData) => Promise<EstadoAvaliacao>;
}) {
  const [estado, enviar, enviando] = useActionState<EstadoAvaliacao, FormData>(
    acao,
    {},
  );

  return (
    <form
      action={enviar}
      noValidate
      className="space-y-6 rounded-card border border-border bg-surface p-6 shadow-card"
    >
      {estado.erro && (
        <Aviso
          tom="erro"
          titulo="A avaliação não foi enviada"
          id="erro-avaliacao"
        >
          <p>{estado.erro}</p>
        </Aviso>
      )}
      <fieldset>
        <legend className={ROTULO}>Como foi o atendimento?</legend>
        <div className="mt-2 flex flex-wrap gap-2">
          {NOTAS.map((n) => (
            <label key={n} className="cursor-pointer">
              <input
                type="radio"
                name="nota"
                value={n}
                defaultChecked={estado.nota === n}
                className="peer sr-only"
              />
              <span className="inline-flex rounded-btn border border-control-border px-4 py-2 text-sm font-semibold text-text-strong transition-colors peer-checked:border-primary peer-checked:bg-primary peer-checked:text-primary-fg peer-focus-visible:outline-2 peer-focus-visible:outline-offset-2 peer-focus-visible:outline-primary hover:border-primary">
                {ROTULO_NOTA[n]}
              </span>
            </label>
          ))}
        </div>
      </fieldset>
      <div>
        <label htmlFor="comentario" className={ROTULO}>
          Comentário{' '}
          <span className="font-normal text-text-muted">(opcional)</span>
        </label>
        <p id="comentario-dica" className={DICA}>
          O que ajudou ou o que podemos melhorar. Não inclua dados pessoais.
        </p>
        <textarea
          id="comentario"
          name="comentario"
          rows={3}
          maxLength={COMENTARIO_MAXIMO}
          defaultValue={estado.comentario}
          aria-describedby="comentario-dica"
          className={`mt-1.5 ${CONTROLE}`}
        />
      </div>
      <button type="submit" disabled={enviando} className={classeBotao()}>
        {enviando ? 'Enviando…' : 'Enviar avaliação'}
      </button>
    </form>
  );
}
