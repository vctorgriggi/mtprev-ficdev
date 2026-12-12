'use server';

import { refresh } from 'next/cache';
import { headers } from 'next/headers';
import { redirect } from 'next/navigation';

import { apagarConsulta, gravarConsulta, lerConsulta } from './acompanhamento';
import {
  arquivosEscolhidos,
  ehArquivoDeAudio,
  fraseDaRecusa,
  recusasNaEscolha,
} from './anexos';
import {
  consultarAndamento,
  editarMinuta,
  enviarComplementacao,
  enviarSolicitacao,
  reprocessarSolicitacao,
  revisarSolicitacao,
} from './api';
import {
  type Andamento,
  type Decisao,
  DECISOES,
  type PedidoRegistrado,
} from './tipos';
import {
  type CamposConsulta,
  type CamposPedido,
  erroNaComplementacao,
  erroNaJustificativa,
  erroNaMinuta,
  erroNasPendencias,
  type ErrosConsulta,
  type ErrosPedido,
  validarConsulta,
  validarPedido,
} from './validacao';

export interface EstadoPedido {
  erros?: ErrosPedido;
  erro?: string;
  /** Uma frase por arquivo recusado; o navegador limpa a escolha, o cidadão escolhe de novo. */
  recusas?: string[];
  campos?: CamposPedido;
}

const texto = (form: FormData, nome: string) => String(form.get(nome) ?? '');

/** O pedido registrado, ou o estado do formulário com o que impediu o registro. */
async function enviarPedido(
  form: FormData,
): Promise<{ estado: EstadoPedido } | { registrado: PedidoRegistrado }> {
  const campos: CamposPedido = {
    servico: texto(form, 'servico'),
    texto: texto(form, 'texto'),
    cpf: texto(form, 'cpf'),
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
  const r = await enviarSolicitacao(
    { ...validado.dados, anexos: escolhidos },
    chave || crypto.randomUUID(),
    (await headers()).get('x-forwarded-for'),
  );
  if (!r.ok)
    return {
      estado:
        r.falha.tipo === 'anexos'
          ? { recusas: r.falha.recusas.map(fraseDaRecusa), campos }
          : { erro: r.falha.mensagem, campos },
    };

  // A página Acompanhar abre direto neste pedido, sem pedir protocolo e código de novo.
  await gravarConsulta(r.dados);
  return { registrado: r.dados };
}

export async function registrarPedido(
  _anterior: EstadoPedido,
  form: FormData,
): Promise<EstadoPedido> {
  const r = await enviarPedido(form);
  if ('estado' in r) return r.estado;
  redirect('/acompanhar?novo=1');
}

export interface EstadoPedidoNaConversa extends EstadoPedido {
  registrado?: PedidoRegistrado;
  /** Feito dentro da Área do segurado: só o protocolo, porque o pedido já está na conta. */
  meuPedido?: string;
}

/** O mesmo pedido do formulário, feito na conversa: a confirmação fica nela, sem sair da página. */
export async function registrarPedidoNaConversa(
  _anterior: EstadoPedidoNaConversa,
  form: FormData,
): Promise<EstadoPedidoNaConversa> {
  const r = await enviarPedido(form);
  return 'estado' in r ? r.estado : { registrado: r.registrado };
}

export interface EstadoComplementacao {
  erro?: string;
  recusas?: string[];
  texto?: string;
  /** Só na conversa: a página do pedido redireciona com `?complementado=1`. */
  enviada?: boolean;
}

const SEM_CONSULTA =
  'A consulta expirou. Copie o que escreveu, consulte o pedido de novo com o protocolo e o código, e envie outra vez.';

/**
 * Envia a complementação ao `pedido`, que a API confere pelo código; devolve o estado do
 * formulário quando não deu para enviar. Sem pedido, nada sai, e o texto escrito volta.
 */
async function complementar(
  form: FormData,
  pedido: PedidoRegistrado | null,
): Promise<EstadoComplementacao | null> {
  const textoInformado = texto(form, 'texto');
  if (!pedido) return { erro: SEM_CONSULTA, texto: textoInformado };
  const escolhidos = arquivosEscolhidos(form);
  const erro = erroNaComplementacao(textoInformado, escolhidos.length);
  if (erro) return { erro, texto: textoInformado };
  const recusados = recusasNaEscolha(escolhidos);
  if (recusados.length > 0)
    return { recusas: recusados.map(fraseDaRecusa), texto: textoInformado };

  const r = await enviarComplementacao(pedido, {
    texto: textoInformado.trim(),
    anexos: escolhidos,
  });
  if (!r.ok)
    return r.falha.tipo === 'anexos'
      ? { recusas: r.falha.recusas.map(fraseDaRecusa), texto: textoInformado }
      : { erro: r.falha.mensagem, texto: textoInformado };
  return null;
}

export async function complementarPedido(
  _anterior: EstadoComplementacao,
  form: FormData,
): Promise<EstadoComplementacao> {
  // O protocolo e o código vêm do cookie da consulta, nunca do formulário. O cookie vence 30
  // minutos depois da consulta: quem juntou documentos por mais tempo recebe o texto de volta.
  const estado = await complementar(form, await lerConsulta());
  if (estado) return estado;
  redirect('/acompanhar?complementado=1');
}

/**
 * A mesma complementação, enviada na conversa. O cookie da consulta só vale em /acompanhar, e a
 * conversa está em todo o site: o protocolo e o código vêm do formulário, no corpo, digitados
 * pela própria pessoa na consulta que a conversa mostra.
 */
export async function complementarPedidoNaConversa(
  _anterior: EstadoComplementacao,
  form: FormData,
): Promise<EstadoComplementacao> {
  const pedido = validarConsulta({
    protocolo: texto(form, 'protocolo'),
    codigo: texto(form, 'codigo'),
  });
  return (
    (await complementar(form, pedido.ok ? pedido.dados : null)) ?? {
      enviada: true,
    }
  );
}

export interface EstadoConsulta {
  erros?: ErrosConsulta;
  erro?: string;
  campos?: CamposConsulta;
  andamento?: Andamento;
  /** O protocolo e o código conferidos: a conversa os usa para responder ao pedido. */
  pedido?: PedidoRegistrado;
}

async function consultar(form: FormData): Promise<EstadoConsulta> {
  const campos: CamposConsulta = {
    protocolo: texto(form, 'protocolo'),
    codigo: texto(form, 'codigo'),
  };
  const validado = validarConsulta(campos);
  if (!validado.ok) return { erros: validado.erros, campos };

  const r = await consultarAndamento(validado.dados);
  if (!r.ok)
    return {
      // A API não diz se errou o protocolo ou o código; a tela também não.
      erro:
        r.falha.tipo === 'nao_encontrado'
          ? 'Protocolo e código não conferem. Confira os dois na confirmação do pedido.'
          : r.falha.mensagem,
      campos,
    };

  await gravarConsulta(validado.dados);
  return { andamento: r.dados, pedido: validado.dados };
}

export async function consultarPedido(
  _anterior: EstadoConsulta,
  form: FormData,
): Promise<EstadoConsulta> {
  const estado = await consultar(form);
  if (!estado.andamento) return estado;
  redirect('/acompanhar');
}

/** A mesma consulta, com o resultado na conversa: o modelo do chatbot nunca vê o pedido. */
export async function consultarPedidoNoChat(
  _anterior: EstadoConsulta,
  form: FormData,
): Promise<EstadoConsulta> {
  return consultar(form);
}

export async function consultarOutroPedido() {
  await apagarConsulta();
  redirect('/acompanhar');
}

type ResultadoAcao = { ok: true } | { ok: false; erro: string };

export async function revisarMinuta(
  protocolo: string,
  versao: number,
  decisao: Decisao,
  justificativa: string,
  pendencias: string[] = [],
): Promise<ResultadoAcao> {
  if (!DECISOES.includes(decisao))
    return { ok: false, erro: 'Decisão inválida.' };
  const pedeComplementacao = decisao === 'aguardando_complementacao';
  const lista = pedeComplementacao
    ? pendencias.map((p) => p.trim()).filter(Boolean)
    : [];
  const erro =
    erroNaJustificativa(decisao, justificativa) ??
    (pedeComplementacao ? erroNasPendencias(lista) : null);
  if (erro) return { ok: false, erro };
  const r = await revisarSolicitacao(
    protocolo,
    versao,
    decisao,
    justificativa.trim() || null,
    lista,
  );
  if (!r.ok) return { ok: false, erro: r.falha.mensagem };
  refresh();
  return { ok: true };
}

export async function reprocessar(protocolo: string): Promise<ResultadoAcao> {
  const r = await reprocessarSolicitacao(protocolo);
  if (!r.ok) return { ok: false, erro: r.falha.mensagem };
  refresh();
  return { ok: true };
}

export async function salvarMinuta(
  protocolo: string,
  versao: number,
  texto: string,
): Promise<ResultadoAcao> {
  const erro = erroNaMinuta(texto);
  if (erro) return { ok: false, erro };
  const r = await editarMinuta(protocolo, versao, texto.trim());
  if (!r.ok) return { ok: false, erro: r.falha.mensagem };
  refresh();
  return { ok: true };
}
