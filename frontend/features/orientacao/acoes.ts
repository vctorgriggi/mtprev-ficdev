'use server';

import { headers } from 'next/headers';

import {
  consultarAssistenteDoPainel,
  perguntarAoAssistente,
  transcreverPergunta,
} from './api';
import type { Orientacao } from './tipos';
import { erroNaPergunta, fraseDaFala, historicoValido } from './validacao';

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

/** A pergunta falada, em texto; quem chama a envia como uma pergunta digitada. */
export async function ouvirPergunta(
  form: FormData,
): Promise<{ ok: true; texto: string } | { ok: false; erro: string }> {
  const audio = form.get('audio');
  if (!(audio instanceof File) || audio.size === 0)
    return { ok: false, erro: fraseDaFala('invalido') };
  const r = await transcreverPergunta(
    audio,
    (await headers()).get('x-forwarded-for'),
  );
  if (r.ok) return { ok: true, texto: r.dados };
  if (r.falha.tipo === 'invalido')
    return { ok: false, erro: fraseDaFala(r.falha.detalhe) };
  return {
    ok: false,
    erro:
      r.falha.tipo === 'muitas_tentativas'
        ? 'Foram muitos áudios seguidos. Espere alguns minutos ou escreva a pergunta.'
        : 'Não consegui ouvir o seu áudio agora. Escreva a pergunta ou tente de novo em alguns minutos.',
  };
}

/** A pergunta do servidor ao assistente do painel; a sessão vai pelo cookie do painel. */
export async function perguntarNoPainel(
  pergunta: unknown,
  historico: unknown,
): Promise<RespostaChat> {
  const texto = typeof pergunta === 'string' ? pergunta.trim() : '';
  const erro = erroNaPergunta(texto);
  if (erro) return { ok: false, erro };
  const r = await consultarAssistenteDoPainel(
    texto,
    historicoValido(historico),
  );
  if (r.ok) return { ok: true, orientacao: r.dados };
  return {
    ok: false,
    erro:
      r.falha.tipo === 'muitas_tentativas'
        ? 'Muitas perguntas seguidas. Espere alguns minutos e tente de novo.'
        : r.falha.mensagem,
  };
}
