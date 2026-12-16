'use client';

import { useId, useState } from 'react';

import { ErroDoCampo } from '@/core/publico/blocos';
import { CONTROLE, CONTROLE_ERRO, DICA, ROTULO } from '@/core/publico/estilos';
import type { AvisoNoWhatsapp } from '@/features/solicitacoes/tipos';

export function CampoWhatsapp({ erro }: { erro?: string }) {
  const id = useId();
  // Controlado: o React limpa o formulário depois de cada envio, e um erro em outro campo não
  // pode apagar o número.
  const [numero, setNumero] = useState('');
  return (
    <div>
      <label htmlFor={id} className={ROTULO}>
        WhatsApp <span className="font-normal text-text-muted">(opcional)</span>
      </label>
      <p id={`${id}-dica`} className={DICA}>
        Enviamos o link do pedido e avisamos quando houver novidade. Usamos o
        número só para avisar do andamento deste pedido. Confira os dígitos:
        quem receber a mensagem consegue abrir o pedido.
      </p>
      <input
        id={id}
        name="whatsapp"
        type="tel"
        inputMode="tel"
        autoComplete="tel-national"
        placeholder="(65) 90000-0000"
        value={numero}
        onChange={(e) => setNumero(e.target.value)}
        aria-invalid={Boolean(erro)}
        aria-describedby={erro ? `${id}-dica ${id}-erro` : `${id}-dica`}
        className={`mt-1.5 max-w-xs ${CONTROLE} ${erro ? CONTROLE_ERRO : ''}`}
      />
      <ErroDoCampo id={`${id}-erro`} texto={erro} />
    </div>
  );
}

/** O que esperar do WhatsApp depois do envio. A API só sabe que pôs a mensagem na fila. */
export function SituacaoDoWhatsapp({ aviso }: { aviso?: AvisoNoWhatsapp }) {
  if (!aviso) return null;
  return (
    <p className="mt-3 text-pretty text-text-strong">
      {aviso === 'a_caminho'
        ? 'O link deste pedido vai chegar no WhatsApp que você informou. Se não chegar em alguns minutos, acompanhe por aqui.'
        : 'Não foi possível enviar o link pelo WhatsApp. O pedido foi registrado normalmente; acompanhe por aqui.'}
    </p>
  );
}
