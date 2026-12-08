import 'server-only';

import { chamarApiDoPainel } from '@/core/api/cliente';
import { falha, type Resultado, sucesso } from '@/core/lib/resultado';
import type { Perfil } from '@/features/autenticacao/tipos';

import {
  type AlteracaoCru,
  type ContaCriadaCru,
  type ContaCru,
  type NovaContaCru,
  paraConta,
  type SenhaTemporariaCru,
} from './mapper';
import { type Conta, LOGIN, type NovaConta } from './tipos';

export async function listarContas(): Promise<Resultado<Conta[]>> {
  const r = await chamarApiDoPainel<ContaCru[]>('/contas');
  return r.ok ? sucesso(r.dados.map(paraConta)) : r;
}

export async function criarConta(
  nova: NovaConta,
): Promise<Resultado<{ conta: Conta; senha: string }>> {
  const corpo: NovaContaCru = nova;
  const r = await chamarApiDoPainel<ContaCriadaCru>('/contas', {
    method: 'POST',
    body: JSON.stringify(corpo),
  });
  if (r.ok)
    return sucesso({
      conta: paraConta(r.dados.conta),
      senha: r.dados.senha_temporaria,
    });
  return r.falha.tipo === 'conflito'
    ? falha({
        tipo: 'conflito',
        mensagem: 'Já existe uma conta com esse login.',
      })
    : r;
}

export async function alterarConta(
  login: string,
  alteracao: { nome?: string; perfil?: Perfil; ativo?: boolean },
): Promise<Resultado<Conta>> {
  if (!LOGIN.test(login))
    return falha({ tipo: 'nao_encontrado', mensagem: '' });
  const corpo: AlteracaoCru = alteracao;
  const r = await chamarApiDoPainel<ContaCru>(`/contas/${login}`, {
    method: 'PATCH',
    body: JSON.stringify(corpo),
  });
  return r.ok ? sucesso(paraConta(r.dados)) : r;
}

export async function redefinirSenha(
  login: string,
): Promise<Resultado<string>> {
  if (!LOGIN.test(login))
    return falha({ tipo: 'nao_encontrado', mensagem: '' });
  const r = await chamarApiDoPainel<SenhaTemporariaCru>(
    `/contas/${login}/senha`,
    { method: 'POST' },
  );
  return r.ok ? sucesso(r.dados.senha_temporaria) : r;
}
