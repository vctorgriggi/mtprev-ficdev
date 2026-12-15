'use server';

import { refresh } from 'next/cache';

import { type Perfil, PERFIS_DE_CONTA } from '@/features/autenticacao/tipos';
import { erroNoNome } from '@/features/autenticacao/validacao';

import { alterarConta, criarConta, redefinirSenha } from './api';
import { type CamposConta, type ErrosConta, validarConta } from './validacao';

export interface EstadoNovaConta {
  erros?: ErrosConta;
  erro?: string;
  campos?: CamposConta;
  /** Só nesta resposta: o admin passa a senha à pessoa, que a troca no primeiro acesso. */
  criada?: ContaCriada;
}

export interface ContaCriada {
  login: string;
  senha: string;
}

const campo = (form: FormData, nome: string) => String(form.get(nome) ?? '');

export async function cadastrarConta(
  _anterior: EstadoNovaConta,
  form: FormData,
): Promise<EstadoNovaConta> {
  const campos: CamposConta = {
    nome: campo(form, 'nome'),
    login: campo(form, 'login'),
    perfil: campo(form, 'perfil'),
  };
  const validado = validarConta(campos);
  if (!validado.ok) return { erros: validado.erros, campos };

  const r = await criarConta(validado.dados);
  if (!r.ok) return { erro: r.falha.mensagem, campos };
  refresh();
  return { criada: { login: r.dados.conta.login, senha: r.dados.senha } };
}

export type ResultadoAcao =
  { ok: true; senha?: string } | { ok: false; erro: string };

export async function mudarNome(
  login: string,
  nome: string,
): Promise<ResultadoAcao> {
  const erro = erroNoNome(nome);
  if (erro) return { ok: false, erro };
  const r = await alterarConta(login, { nome: nome.trim() });
  if (!r.ok) return { ok: false, erro: r.falha.mensagem };
  refresh();
  return { ok: true };
}

export async function mudarPerfil(
  login: string,
  perfil: Perfil,
): Promise<ResultadoAcao> {
  if (!PERFIS_DE_CONTA.includes(perfil))
    return { ok: false, erro: 'Perfil inválido.' };
  const r = await alterarConta(login, { perfil });
  if (!r.ok) return { ok: false, erro: r.falha.mensagem };
  refresh();
  return { ok: true };
}

export async function mudarSituacao(
  login: string,
  ativo: boolean,
): Promise<ResultadoAcao> {
  const r = await alterarConta(login, { ativo });
  if (!r.ok) return { ok: false, erro: r.falha.mensagem };
  refresh();
  return { ok: true };
}

export async function gerarNovaSenha(login: string): Promise<ResultadoAcao> {
  const r = await redefinirSenha(login);
  if (!r.ok) return { ok: false, erro: r.falha.mensagem };
  refresh();
  return { ok: true, senha: r.dados };
}
