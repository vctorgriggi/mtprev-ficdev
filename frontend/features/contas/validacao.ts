import { type Perfil, PERFIS } from '@/features/autenticacao/tipos';

import { LOGIN, type NovaConta } from './tipos';

export interface CamposConta {
  nome: string;
  login: string;
  perfil: string;
}
export type ErrosConta = Partial<Record<keyof CamposConta, string>>;

const ehPerfil = (v: string): v is Perfil =>
  (PERFIS as readonly string[]).includes(v);

/** As regras da API (`NovaConta`), com o login já em minúsculas. */
export function validarConta(
  campos: CamposConta,
): { ok: true; dados: NovaConta } | { ok: false; erros: ErrosConta } {
  const erros: ErrosConta = {};
  const nome = campos.nome.trim();
  const login = campos.login.trim().toLowerCase();

  if (nome.length < 3) erros.nome = 'Informe o nome completo.';
  else if (nome.length > 120) erros.nome = 'Use no máximo 120 caracteres.';
  if (!LOGIN.test(login))
    erros.login =
      'De 3 a 60 caracteres: letras sem acento, números, ponto, hífen ou sublinhado.';
  if (!ehPerfil(campos.perfil)) erros.perfil = 'Escolha o perfil.';

  if (Object.keys(erros).length > 0 || !ehPerfil(campos.perfil))
    return { ok: false, erros };
  return { ok: true, dados: { nome, login, perfil: campos.perfil } };
}
