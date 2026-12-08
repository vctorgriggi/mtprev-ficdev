'use server';

import { redirect } from 'next/navigation';

import { ENTRAR_NO_PAINEL } from '@/core/auth/cookie';
import { apagarSessao, gravarSessao } from '@/core/auth/sessao';

import { abrirSessao, encerrarSessao } from './api';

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
  redirect('/painel');
}

export async function sairDoPainel(): Promise<void> {
  await encerrarSessao();
  await apagarSessao();
  redirect(ENTRAR_NO_PAINEL);
}
