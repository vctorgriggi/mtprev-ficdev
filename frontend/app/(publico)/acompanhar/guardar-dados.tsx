'use client';

import { useState } from 'react';

import { classeBotao } from '@/core/publico/estilos';

/** Copiar e imprimir o protocolo e o código: sem os dois, o pedido não se consulta. */
export function GuardarDados({
  protocolo,
  codigo,
}: {
  protocolo: string;
  codigo: string;
}) {
  const [aviso, setAviso] = useState('');
  const copiar = async () => {
    try {
      await navigator.clipboard.writeText(
        `Protocolo: ${protocolo}\nCódigo de acompanhamento: ${codigo}`,
      );
      setAviso('Protocolo e código copiados.');
    } catch {
      setAviso('Não foi possível copiar. Anote o protocolo e o código.');
    }
  };
  return (
    <div className="mt-5 flex flex-wrap items-center gap-3 print:hidden">
      <button type="button" onClick={copiar} className={classeBotao('ghost')}>
        Copiar protocolo e código
      </button>
      <button
        type="button"
        onClick={() => window.print()}
        className={classeBotao('ghost')}
      >
        Imprimir
      </button>
      <p role="status" className="text-sm text-text-muted">
        {aviso}
      </p>
    </div>
  );
}
