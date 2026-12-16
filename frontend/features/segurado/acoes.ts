'use server';

import { refresh } from 'next/cache';
import { redirect } from 'next/navigation';

import { ENTRAR_NA_AREA, PARAM_VOLTA } from '@/core/auth/cookie';
import {
  apagarSessaoDoSegurado,
  gravarSessaoDoSegurado,
} from '@/core/auth/sessao-segurado';
import type {
  EstadoComplementacao,
  EstadoPedido,
  EstadoPedidoNaConversa,
} from '@/features/solicitacoes/acoes';
import {
  complementacaoQueFalhou,
  conferirComplementacao,
  conferirPedido,
  pedidoQueFalhou,
} from '@/features/solicitacoes/formulario';
import type { MeuPedidoRegistrado } from '@/features/solicitacoes/tipos';

import {
  abrirSessaoDoSegurado,
  avaliarAtendimento,
  encerrarSessaoDoSegurado,
  enviarMeuPedido,
  enviarMinhaComplementacao,
} from './api';
import { caminhoDoPedido, destinoNaArea, ehNota } from './tipos';
import { erroNaAvaliacao, validarEntrada } from './validacao';

const texto = (form: FormData, nome: string) => String(form.get(nome) ?? '');

export interface EstadoEntrada {
  erro?: string;
  cpf?: string;
}

export async function entrarNaArea(
  _anterior: EstadoEntrada,
  form: FormData,
): Promise<EstadoEntrada> {
  const campos = { cpf: texto(form, 'cpf'), senha: texto(form, 'senha') };
  const validado = validarEntrada(campos);
  if (!validado.ok) return { erro: validado.erro, cpf: campos.cpf };

  const r = await abrirSessaoDoSegurado(
    validado.dados.cpf,
    validado.dados.senha,
  );
  if (!r.ok) return { erro: r.falha.mensagem, cpf: campos.cpf };

  await gravarSessaoDoSegurado(r.dados.token, r.dados.expiraEm);
  redirect(destinoNaArea(form.get(PARAM_VOLTA)?.toString()));
}

export async function sairDaArea(): Promise<void> {
  await encerrarSessaoDoSegurado();
  await apagarSessaoDoSegurado();
  redirect(ENTRAR_NA_AREA);
}

async function enviarMeuPedidoDoFormulario(
  form: FormData,
): Promise<{ estado: EstadoPedido } | { registrado: MeuPedidoRegistrado }> {
  const campos = {
    servico: texto(form, 'servico'),
    texto: texto(form, 'texto'),
    whatsapp: texto(form, 'whatsapp'),
  };
  const conferido = conferirPedido(form, campos);
  if (!conferido.ok) return { estado: conferido.estado };

  // A chave nasce com o formulário: reenviar o mesmo formulário não cria um segundo pedido.
  const chave = texto(form, 'chave').slice(0, 80);
  const { servico, texto: textoDoPedido, whatsapp, anexos } = conferido.pedido;
  const r = await enviarMeuPedido(
    { servico, texto: textoDoPedido, whatsapp, anexos },
    chave || crypto.randomUUID(),
  );
  if (!r.ok) return { estado: pedidoQueFalhou(r.falha, campos) };
  return { registrado: r.dados };
}

export async function registrarMeuPedido(
  _anterior: EstadoPedido,
  form: FormData,
): Promise<EstadoPedido> {
  const r = await enviarMeuPedidoDoFormulario(form);
  if ('estado' in r) return r.estado;
  const { protocolo, avisoNoWhatsapp: aviso } = r.registrado;
  redirect(
    `${caminhoDoPedido(protocolo)}?novo=1${aviso ? `&whatsapp=${aviso}` : ''}`,
  );
}

/** O pedido da conversa aberta dentro da área: vai pela conta, como o formulário da área. */
export async function registrarMeuPedidoNaConversa(
  _anterior: EstadoPedidoNaConversa,
  form: FormData,
): Promise<EstadoPedidoNaConversa> {
  const r = await enviarMeuPedidoDoFormulario(form);
  return 'estado' in r ? r.estado : { meuPedido: r.registrado };
}

/** O protocolo vem amarrado pela página (`bind`); a API confere que o pedido é desta pessoa. */
export async function complementarMeuPedido(
  protocolo: string,
  _anterior: EstadoComplementacao,
  form: FormData,
): Promise<EstadoComplementacao> {
  const conferida = conferirComplementacao(form);
  if (!conferida.ok) return conferida.estado;
  const r = await enviarMinhaComplementacao(
    protocolo,
    conferida.complementacao,
  );
  if (!r.ok) return complementacaoQueFalhou(r.falha, texto(form, 'texto'));
  redirect(`${caminhoDoPedido(protocolo)}?complementado=1`);
}

export interface EstadoAvaliacao {
  erro?: string;
  nota?: string;
  comentario?: string;
}

/** O protocolo vem amarrado pela página; a API confere o dono e se já houve resposta. */
export async function avaliarMeuAtendimento(
  protocolo: string,
  _anterior: EstadoAvaliacao,
  form: FormData,
): Promise<EstadoAvaliacao> {
  const nota = texto(form, 'nota');
  const comentario = texto(form, 'comentario');
  const erro = erroNaAvaliacao(nota, comentario);
  if (erro || !ehNota(nota))
    return { erro: erro ?? undefined, nota, comentario };
  const r = await avaliarAtendimento(
    protocolo,
    nota,
    comentario.trim() || null,
  );
  if (!r.ok) return { erro: r.falha.mensagem, nota, comentario };
  // A página relê o pedido e troca o formulário pela avaliação gravada.
  refresh();
  return {};
}
