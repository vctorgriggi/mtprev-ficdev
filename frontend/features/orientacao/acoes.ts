'use server';

import { headers } from 'next/headers';

import { perguntarAoAssistente } from './api';
import type { Orientacao } from './tipos';
import { erroNaPergunta, historicoValido } from './validacao';

export type RespostaChat =
  { ok: true; orientacao: Orientacao } | { ok: false; erro: string };

export async function perguntar(
  pergunta: unknown,
  historico: unknown,
): Promise<RespostaChat> {
  const texto = typeof pergunta === 'string' ? pergunta.trim() : '';
  const erro = erroNaPergunta(texto);
  if (erro) return { ok: false, erro };

  const cliente = (await headers()).get('x-forwarded-for');
  const r = await perguntarAoAssistente(
    texto,
    historicoValido(historico),
    cliente,
  );
  if (r.ok) return { ok: true, orientacao: r.dados };
  return {
    ok: false,
    erro:
      r.falha.tipo === 'muitas_tentativas'
        ? 'Você fez muitas perguntas seguidas. Espere alguns minutos e tente de novo.'
        : r.falha.mensagem,
  };
}
