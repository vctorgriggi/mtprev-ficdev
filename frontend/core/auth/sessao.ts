import 'server-only';

import { cookies } from 'next/headers';

import { COOKIE_SESSAO } from './cookie';

/** O token da API vive só neste cookie: `httpOnly`, o script da página não o lê. */
export async function lerToken(): Promise<string | undefined> {
  return (await cookies()).get(COOKIE_SESSAO)?.value;
}

export async function gravarSessao(token: string, expiraEm: Date) {
  (await cookies()).set(COOKIE_SESSAO, token, {
    httpOnly: true,
    secure: process.env.NODE_ENV === 'production',
    sameSite: 'lax',
    path: '/painel',
    expires: expiraEm,
  });
}

export async function apagarSessao() {
  (await cookies()).delete({ name: COOKIE_SESSAO, path: '/painel' });
}
