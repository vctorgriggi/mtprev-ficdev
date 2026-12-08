import 'server-only';

import { chamarApi, chamarApiDoPainel } from '@/core/api/cliente';
import { lerToken } from '@/core/auth/sessao';
import { falha, type Resultado, sucesso } from '@/core/lib/resultado';

import {
  type CredenciaisCru,
  paraSessao,
  paraUsuario,
  type SessaoCru,
  type UsuarioCru,
} from './mapper';
import type { SessaoAberta, UsuarioLogado } from './tipos';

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

/** Quem está no painel. Sem sessão válida, vai para o login. */
export async function usuarioAtual(): Promise<Resultado<UsuarioLogado>> {
  const r = await chamarApiDoPainel<UsuarioCru>('/autenticacao/eu');
  return r.ok ? sucesso(paraUsuario(r.dados)) : r;
}

export async function encerrarSessao(): Promise<void> {
  const token = await lerToken();
  if (!token) return;
  await chamarApi<void>('/autenticacao/sair', {
    method: 'POST',
    headers: { authorization: `Bearer ${token}` },
  });
}
