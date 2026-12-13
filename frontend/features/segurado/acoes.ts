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
  arquivosEscolhidos,
  ehArquivoDeAudio,
  fraseDaRecusa,
  recusasNaEscolha,
} from '@/features/solicitacoes/anexos';
import {
  erroNaComplementacao,
  validarPedido,
} from '@/features/solicitacoes/validacao';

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
): Promise<{ estado: EstadoPedido } | { protocolo: string }> {
  const campos = {
    servico: texto(form, 'servico'),
    texto: texto(form, 'texto'),
    cpf: '',
  };
  const escolhidos = arquivosEscolhidos(form);
  const validado = validarPedido(campos, escolhidos.some(ehArquivoDeAudio));
  const recusados = recusasNaEscolha(escolhidos);
  if (!validado.ok || recusados.length > 0)
    return {
      estado: {
        erros: validado.ok ? undefined : validado.erros,
        recusas:
          recusados.length > 0 ? recusados.map(fraseDaRecusa) : undefined,
        campos,
      },
    };

  // A chave nasce com o formulário: reenviar o mesmo formulário não cria um segundo pedido.
  const chave = texto(form, 'chave').slice(0, 80);
  const r = await enviarMeuPedido(
    {
      servico: validado.dados.servico,
      texto: validado.dados.texto,
      anexos: escolhidos,
    },
    chave || crypto.randomUUID(),
  );
  if (!r.ok)
    return {
      estado:
        r.falha.tipo === 'anexos'
          ? { recusas: r.falha.recusas.map(fraseDaRecusa), campos }
          : { erro: r.falha.mensagem, campos },
    };
  return { protocolo: r.dados };
}

export async function registrarMeuPedido(
  _anterior: EstadoPedido,
  form: FormData,
): Promise<EstadoPedido> {
  const r = await enviarMeuPedidoDoFormulario(form);
  if ('estado' in r) return r.estado;
  redirect(`${caminhoDoPedido(r.protocolo)}?novo=1`);
}

/** O pedido da conversa aberta dentro da área: vai pela conta, como o formulário da área. */
export async function registrarMeuPedidoNaConversa(
  _anterior: EstadoPedidoNaConversa,
  form: FormData,
): Promise<EstadoPedidoNaConversa> {
  const r = await enviarMeuPedidoDoFormulario(form);
  return 'estado' in r ? r.estado : { meuPedido: r.protocolo };
}

/** O protocolo vem amarrado pela página (`bind`); a API confere que o pedido é desta pessoa. */
export async function complementarMeuPedido(
  protocolo: string,
  _anterior: EstadoComplementacao,
  form: FormData,
): Promise<EstadoComplementacao> {
  const textoInformado = texto(form, 'texto');
  const escolhidos = arquivosEscolhidos(form);
  const erro = erroNaComplementacao(textoInformado, escolhidos.length);
  if (erro) return { erro, texto: textoInformado };
  const recusados = recusasNaEscolha(escolhidos);
  if (recusados.length > 0)
    return { recusas: recusados.map(fraseDaRecusa), texto: textoInformado };

  const r = await enviarMinhaComplementacao(protocolo, {
    texto: textoInformado.trim(),
    anexos: escolhidos,
  });
  if (!r.ok)
    return r.falha.tipo === 'anexos'
      ? { recusas: r.falha.recusas.map(fraseDaRecusa), texto: textoInformado }
      : { erro: r.falha.mensagem, texto: textoInformado };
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
