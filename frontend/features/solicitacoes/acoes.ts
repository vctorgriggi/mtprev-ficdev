'use server';

import { redirect } from 'next/navigation';

import { enviarSolicitacao } from './api';
import {
  type CamposPedido,
  type ErrosPedido,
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

  redirect(`/acompanhar?protocolo=${encodeURIComponent(r.dados)}&novo=1`);
}
