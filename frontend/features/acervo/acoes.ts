'use server';

import { refresh } from 'next/cache';

import {
  autorizarDocumento,
  enviarArquivoDoAcervo,
  pedirAtualizacao,
  suspenderDocumento,
} from './api';
import { erroNoArquivo, erroNoMotivo } from './validacao';

export type ResultadoAcao = { ok: true } | { ok: false; erro: string };

async function concluir(
  r: Promise<{ ok: true } | { ok: false; falha: { mensagem: string } }>,
): Promise<ResultadoAcao> {
  const feito = await r;
  if (!feito.ok) return { ok: false, erro: feito.falha.mensagem };
  refresh();
  return { ok: true };
}

export async function suspender(
  identificador: string,
  motivo: string,
): Promise<ResultadoAcao> {
  const erro = erroNoMotivo(motivo);
  if (erro) return { ok: false, erro };
  return concluir(suspenderDocumento(identificador, motivo.trim()));
}

export async function autorizar(identificador: string): Promise<ResultadoAcao> {
  return concluir(autorizarDocumento(identificador));
}

export async function atualizar(
  identificador: string,
  coletar: boolean,
): Promise<ResultadoAcao> {
  return concluir(pedirAtualizacao(identificador, coletar));
}

export async function enviarArquivo(
  identificador: string,
  form: FormData,
): Promise<ResultadoAcao> {
  const arquivo = form.get('arquivo');
  if (!(arquivo instanceof File))
    return { ok: false, erro: 'Escolha o arquivo do documento.' };
  const erro = erroNoArquivo(arquivo);
  if (erro) return { ok: false, erro };
  return concluir(enviarArquivoDoAcervo(identificador, arquivo));
}
