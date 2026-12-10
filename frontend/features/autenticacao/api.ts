import 'server-only';

import { redirect } from 'next/navigation';
import { cache } from 'react';

import {
  chamarApi,
  chamarApiDoPainel,
  falhaPorStatus,
} from '@/core/api/cliente';
import { ENTRAR_NO_PAINEL } from '@/core/auth/cookie';
import { lerToken } from '@/core/auth/sessao';
import { falha, type Resultado, sucesso } from '@/core/lib/resultado';
import { enderecoDoDashboard } from '@/core/painel/dashboard';

import {
  type CredenciaisCru,
  type NovoNomeCru,
  paraSessao,
  paraUsuario,
  type SessaoCru,
  type TrocaDeDemonstracaoCru,
  type TrocaSenhaCru,
  type UsuarioCru,
} from './mapper';
import {
  AREAS_DO_PERFIL,
  type Perfil,
  type SessaoAberta,
  type UsuarioLogado,
  VEEM_O_DASHBOARD,
} from './tipos';

export async function abrirSessao(
  login: string,
  senha: string,
): Promise<Resultado<SessaoAberta>> {
  const corpo: CredenciaisCru = { login, senha };
  const r = await chamarApi<SessaoCru>('/autenticacao/entrar', {
    method: 'POST',
    body: JSON.stringify(corpo),
  });
  if (r.ok) return sucesso(paraSessao(r.dados));
  // A API não diz qual dos dois errou; a tela também não.
  return r.falha.tipo === 'nao_autenticado'
    ? falha({ tipo: 'invalido', mensagem: 'Usuário ou senha incorretos.' })
    : r;
}

// Uma ida à API por requisição, por mais componentes que perguntem quem está logado.
// Não redireciona: `/autenticacao/eu` responde mesmo com a troca de senha pendente.
const buscarEu = cache(async (): Promise<Resultado<UsuarioLogado>> => {
  const token = await lerToken();
  if (!token) return falha(falhaPorStatus(401));
  const r = await chamarApi<UsuarioCru>('/autenticacao/eu', {
    headers: { authorization: `Bearer ${token}` },
  });
  return r.ok ? sucesso(paraUsuario(r.dados)) : r;
});

/** Quem está no painel. Sem sessão válida, vai para o login. */
export async function usuarioAtual(): Promise<Resultado<UsuarioLogado>> {
  const r = await buscarEu();
  if (!r.ok && r.falha.tipo === 'nao_autenticado') redirect(ENTRAR_NO_PAINEL);
  return r;
}

/** As áreas do menu para quem está logado; sem sessão, nenhuma (a página redireciona). */
export async function areasDaSessao(): Promise<readonly string[]> {
  const r = await buscarEu();
  return r.ok ? AREAS_DO_PERFIL[r.dados.perfil] : [];
}

/** O endereço do dashboard, se o perfil de quem está logado o abre; senão, nulo. */
export async function dashboardDaSessao(): Promise<string | null> {
  const r = await buscarEu();
  return r.ok && VEEM_O_DASHBOARD.includes(r.dados.perfil)
    ? enderecoDoDashboard()
    : null;
}

export async function renomear(
  nome: string,
): Promise<Resultado<UsuarioLogado>> {
  const corpo: NovoNomeCru = { nome };
  const r = await chamarApiDoPainel<UsuarioCru>('/autenticacao/eu', {
    method: 'PATCH',
    body: JSON.stringify(corpo),
  });
  return r.ok ? sucesso(paraUsuario(r.dados)) : r;
}

export async function trocarSenha(
  atual: string,
  nova: string,
): Promise<Resultado<void>> {
  const corpo: TrocaSenhaCru = { atual, nova };
  const r = await chamarApiDoPainel<void>('/autenticacao/senha', {
    method: 'POST',
    body: JSON.stringify(corpo),
  });
  // A nova já passou pela validação da tela (presa ao esquema por teste): um 422 aqui é a senha atual.
  return !r.ok && r.falha.tipo === 'invalido'
    ? falha({ tipo: 'invalido', mensagem: 'A senha atual não confere.' })
    : r;
}

/** Conta de demonstração: a API encerra esta sessão e abre uma na conta do outro perfil. */
export async function trocarParaDemonstracao(
  perfil: Perfil,
): Promise<Resultado<SessaoAberta>> {
  const corpo: TrocaDeDemonstracaoCru = { perfil };
  const r = await chamarApiDoPainel<SessaoCru>('/autenticacao/demonstracao', {
    method: 'POST',
    body: JSON.stringify(corpo),
  });
  if (r.ok) return sucesso(paraSessao(r.dados));
  return r.falha.tipo === 'nao_encontrado'
    ? falha({
        tipo: 'nao_encontrado',
        mensagem: 'Não há conta de demonstração ativa com esse perfil.',
      })
    : r;
}

export async function encerrarSessao(): Promise<void> {
  const token = await lerToken();
  if (!token) return;
  await chamarApi<void>('/autenticacao/sair', {
    method: 'POST',
    headers: { authorization: `Bearer ${token}` },
  });
}
