'use client';

import { type ReactNode, useActionState, useEffect, useRef } from 'react';

import { Aviso } from '@/core/publico/blocos';
import {
  classeBotao,
  CONTROLE,
  CONTROLE_ERRO,
  ROTULO,
} from '@/core/publico/estilos';
import {
  consultarPedido,
  type EstadoConsulta,
} from '@/features/solicitacoes/acoes';
import type {
  Andamento,
  PedidoRegistrado,
} from '@/features/solicitacoes/tipos';

function Erro({ id, texto }: { id: string; texto?: string }) {
  return texto ? (
    <p id={id} className="mt-1.5 text-sm font-semibold text-danger">
      {texto}
    </p>
  ) : null;
}

/** Protocolo e código vão por ação do servidor, nunca pela URL. Sem `resultado`, a ação leva à
 * página do pedido; com ele, o pedido aparece no lugar do formulário. */
export function ConsultaPedido({
  prefixo,
  acao = consultarPedido,
  resultado,
  focar = false,
}: {
  prefixo: string;
  /** Aberta por um botão, que some: o foco vai para o protocolo. */
  focar?: boolean;
  acao?: (estado: EstadoConsulta, form: FormData) => Promise<EstadoConsulta>;
  resultado?: (andamento: Andamento, pedido: PedidoRegistrado) => ReactNode;
}) {
  const [estado, consultar, consultando] = useActionState<
    EstadoConsulta,
    FormData
  >(acao, {});
  const erros = estado.erros ?? {};
  const id = (campo: string) => `${prefixo}-${campo}`;
  const protocolo = useRef<HTMLInputElement>(null);
  useEffect(() => {
    if (focar) protocolo.current?.focus();
  }, [focar]);
  if (estado.andamento && estado.pedido && resultado)
    return resultado(estado.andamento, estado.pedido);

  return (
    <form action={consultar} noValidate className="flex flex-col gap-4">
      {estado.erro && (
        <Aviso tom="erro" titulo="Não foi possível consultar" id={id('erro')}>
          <p>{estado.erro}</p>
        </Aviso>
      )}
      <div>
        <label htmlFor={id('protocolo')} className={ROTULO}>
          Protocolo
        </label>
        <input
          ref={protocolo}
          id={id('protocolo')}
          name="protocolo"
          required
          autoComplete="off"
          defaultValue={estado.campos?.protocolo}
          placeholder="MTP-2026-000001"
          aria-invalid={Boolean(erros.protocolo)}
          aria-describedby={erros.protocolo ? id('protocolo-erro') : undefined}
          className={`mt-1.5 ${CONTROLE} ${erros.protocolo ? CONTROLE_ERRO : ''}`}
        />
        <Erro id={id('protocolo-erro')} texto={erros.protocolo} />
      </div>
      <div>
        <label htmlFor={id('codigo')} className={ROTULO}>
          Código de acompanhamento
        </label>
        <input
          id={id('codigo')}
          name="codigo"
          required
          autoComplete="off"
          autoCapitalize="characters"
          spellCheck={false}
          defaultValue={estado.campos?.codigo}
          placeholder="K7QX-M4PT"
          aria-invalid={Boolean(erros.codigo)}
          aria-describedby={erros.codigo ? id('codigo-erro') : undefined}
          className={`mt-1.5 ${CONTROLE} ${erros.codigo ? CONTROLE_ERRO : ''}`}
        />
        <Erro id={id('codigo-erro')} texto={erros.codigo} />
      </div>
      <button
        type="submit"
        disabled={consultando}
        className={`${classeBotao()} w-full`}
      >
        {consultando ? 'Consultando…' : 'Acompanhar'}
      </button>
    </form>
  );
}
