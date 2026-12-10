'use server';

import { refresh } from 'next/cache';
import { redirect } from 'next/navigation';

import {
  ENTRAR_NO_PAINEL,
  PARAM_VOLTA,
  TROCAR_SENHA,
} from '@/core/auth/cookie';
import { apagarSessao, gravarSessao } from '@/core/auth/sessao';

import {
  abrirSessao,
  encerrarSessao,
  renomear,
  trocarParaDemonstracao,
  trocarSenha,
  usuarioAtual,
} from './api';
import {
  destinoAposEntrar,
  inicioDoPerfil,
  type Perfil,
  PERFIS,
} from './tipos';
import { erroNoNome, type ErrosSenha, validarTrocaSenha } from './validacao';

export interface EstadoEntrada {
  erro?: string;
  login?: string;
}

export async function entrarNoPainel(
  _anterior: EstadoEntrada,
  form: FormData,
): Promise<EstadoEntrada> {
  const login = String(form.get('login') ?? '').trim();
  const senha = String(form.get('senha') ?? '');
  if (!login || !senha) return { erro: 'Informe usuário e senha.', login };

  const r = await abrirSessao(login, senha);
  if (!r.ok) return { erro: r.falha.mensagem, login };

  await gravarSessao(r.dados.token, r.dados.expiraEm);
  const { usuario } = r.dados;
  redirect(
    usuario.trocaSenhaPendente
      ? TROCAR_SENHA
      : destinoAposEntrar(form.get(PARAM_VOLTA)?.toString(), usuario.perfil),
  );
}

export async function sairDoPainel(): Promise<void> {
  await encerrarSessao();
  await apagarSessao();
  redirect(ENTRAR_NO_PAINEL);
}

/** Só contas de demonstração: a API recusa as outras. */
export async function verComoPerfil(
  perfil: Perfil,
): Promise<{ erro?: string }> {
  if (!PERFIS.includes(perfil)) return { erro: 'Perfil desconhecido.' };
  const r = await trocarParaDemonstracao(perfil);
  if (!r.ok) return { erro: r.falha.mensagem };
  await gravarSessao(r.dados.token, r.dados.expiraEm);
  redirect(inicioDoPerfil(perfil));
}

export interface EstadoSenha {
  erros?: ErrosSenha;
  erro?: string;
  trocada?: boolean;
}

const campo = (form: FormData, nome: string) => String(form.get(nome) ?? '');

/** Na troca obrigatória (`seguir`), vai para a área do perfil; em Minha conta, fica e avisa. */
export async function trocarMinhaSenha(
  _anterior: EstadoSenha,
  form: FormData,
): Promise<EstadoSenha> {
  const campos = {
    atual: campo(form, 'atual'),
    nova: campo(form, 'nova'),
    confirmacao: campo(form, 'confirmacao'),
  };
  const validado = validarTrocaSenha(campos);
  if (!validado.ok) return { erros: validado.erros };

  const r = await trocarSenha(campos.atual, campos.nova);
  if (!r.ok) return { erro: r.falha.mensagem };

  if (form.get('seguir') === '1') {
    const eu = await usuarioAtual();
    redirect(eu.ok ? inicioDoPerfil(eu.dados.perfil) : '/painel');
  }
  return { trocada: true };
}

export interface EstadoNome {
  erro?: string;
  salvo?: boolean;
}

export async function mudarMeuNome(
  _anterior: EstadoNome,
  form: FormData,
): Promise<EstadoNome> {
  const nome = campo(form, 'nome').trim();
  const erro = erroNoNome(nome);
  if (erro) return { erro };
  const r = await renomear(nome);
  if (!r.ok) return { erro: r.falha.mensagem };
  // O nome também está no menu da conta, na barra.
  refresh();
  return { salvo: true };
}
