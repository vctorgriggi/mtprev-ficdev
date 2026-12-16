'use client';

import { startTransition, useActionState, useEffect } from 'react';

import { Aviso } from '@/core/publico/blocos';
import {
  consultarPedido,
  type EstadoConsulta,
} from '@/features/solicitacoes/acoes';

/**
 * Abre o pedido do link mandado pelo WhatsApp. O protocolo e o código vêm depois do `#`, que o
 * navegador não manda ao servidor, e saem do endereço antes da consulta, para não ficar no
 * histórico.
 */
export function AbrirPeloLink() {
  const [estado, consultar, consultando] = useActionState<
    EstadoConsulta,
    FormData
  >(consultarPedido, {});
  useEffect(() => {
    const partes = new URLSearchParams(window.location.hash.slice(1));
    const protocolo = partes.get('protocolo');
    const codigo = partes.get('codigo');
    if (!protocolo || !codigo) return;
    window.history.replaceState(null, '', window.location.pathname);
    const form = new FormData();
    form.set('protocolo', protocolo);
    form.set('codigo', codigo);
    startTransition(() => consultar(form));
  }, [consultar]);

  const erro =
    estado.erro ?? (estado.erros && 'O link está incompleto. Copie-o inteiro.');
  return (
    <div role="status" className="max-w-xl">
      {consultando && (
        <p className="mb-5 text-text-strong">Abrindo o seu pedido…</p>
      )}
      {erro && !consultando && (
        <div className="mb-5">
          <Aviso tom="erro" titulo="O link não abriu o pedido" id="link-erro">
            <p>{erro}</p>
          </Aviso>
        </div>
      )}
    </div>
  );
}
