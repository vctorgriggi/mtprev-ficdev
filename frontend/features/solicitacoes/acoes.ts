'use server';

import { refresh } from 'next/cache';
import { redirect } from 'next/navigation';

import { apagarConsulta, gravarConsulta } from './acompanhamento';
import {
  consultarAndamento,
  enviarSolicitacao,
  revisarSolicitacao,
} from './api';
import { type Decisao, DECISOES } from './tipos';
import {
  type CamposConsulta,
  type CamposPedido,
  erroNaJustificativa,
  type ErrosConsulta,
  type ErrosPedido,
  validarConsulta,
  validarPedido,
} from './validacao';

export interface EstadoPedido {
  erros?: ErrosPedido;
  erro?: string;
  campos?: CamposPedido;
}

const texto = (form: FormData, nome: string) => String(form.get(nome) ?? '');

export async function registrarPedido(
  _anterior: EstadoPedido,
  form: FormData,
): Promise<EstadoPedido> {
  const campos: CamposPedido = {
    servico: texto(form, 'servico'),
    texto: texto(form, 'texto'),
    cpf: texto(form, 'cpf'),
  };
  const validado = validarPedido(campos);
  if (!validado.ok) return { erros: validado.erros, campos };

  // A chave nasce com o formulário: reenviar o mesmo formulário não cria um segundo pedido.
  const chave = texto(form, 'chave').slice(0, 80);
  const r = await enviarSolicitacao(
    validado.dados,
    chave || crypto.randomUUID(),
  );
  if (!r.ok) return { erro: r.falha.mensagem, campos };

  await gravarConsulta(r.dados);
  redirect('/acompanhar?novo=1');
}

export interface EstadoConsulta {
  erros?: ErrosConsulta;
  erro?: string;
  campos?: CamposConsulta;
}

export async function consultarPedido(
  _anterior: EstadoConsulta,
  form: FormData,
): Promise<EstadoConsulta> {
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
  redirect('/acompanhar');
}

export async function consultarOutroPedido() {
  await apagarConsulta();
  redirect('/acompanhar');
}

export async function revisarMinuta(
  protocolo: string,
  decisao: Decisao,
  justificativa: string,
): Promise<{ ok: true } | { ok: false; erro: string }> {
  if (!DECISOES.includes(decisao))
    return { ok: false, erro: 'Decisão inválida.' };
  const erro = erroNaJustificativa(decisao, justificativa);
  if (erro) return { ok: false, erro };
  const r = await revisarSolicitacao(
    protocolo,
    decisao,
    justificativa.trim() || null,
  );
  if (!r.ok) return { ok: false, erro: r.falha.mensagem };
  refresh();
  return { ok: true };
}
