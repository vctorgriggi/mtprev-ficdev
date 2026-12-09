'use client';

import { useSearchParams } from 'next/navigation';
import { Suspense, useActionState } from 'react';

import { PARAM_VOLTA } from '@/core/auth/cookie';
import { Aviso } from '@/core/publico/blocos';
import {
  classeBotao,
  CONTROLE,
  CONTROLE_ERRO,
  ROTULO,
} from '@/core/publico/estilos';
import { entrarNaArea, type EstadoEntrada } from '@/features/segurado/acoes';

/** O link que a pessoa abriu antes de pedir login; a ação decide se vai para lá. */
function CampoVolta() {
  const volta = useSearchParams().get(PARAM_VOLTA);
  return volta ? (
    <input type="hidden" name={PARAM_VOLTA} value={volta} />
  ) : null;
}

export function FormularioEntrada() {
  const [estado, enviar, enviando] = useActionState<EstadoEntrada, FormData>(
    entrarNaArea,
    {},
  );
  const borda = estado.erro ? CONTROLE_ERRO : '';

  return (
    <form action={enviar} noValidate className="space-y-5">
      <Suspense fallback={null}>
        <CampoVolta />
      </Suspense>
      {estado.erro && (
        <Aviso tom="erro" titulo="Não foi possível entrar" id="erro-entrada">
          <p>{estado.erro}</p>
        </Aviso>
      )}
      <div>
        <label htmlFor="cpf" className={ROTULO}>
          CPF
        </label>
        <input
          id="cpf"
          name="cpf"
          inputMode="numeric"
          autoComplete="username"
          defaultValue={estado.cpf}
          aria-invalid={Boolean(estado.erro)}
          className={`mt-1.5 ${CONTROLE} ${borda}`}
        />
      </div>
      <div>
        <label htmlFor="senha" className={ROTULO}>
          Senha
        </label>
        <input
          id="senha"
          name="senha"
          type="password"
          autoComplete="current-password"
          aria-invalid={Boolean(estado.erro)}
          className={`mt-1.5 ${CONTROLE} ${borda}`}
        />
      </div>
      <button
        type="submit"
        disabled={enviando}
        className={`w-full ${classeBotao()}`}
      >
        {enviando ? 'Entrando…' : 'Entrar'}
      </button>
    </form>
  );
}
