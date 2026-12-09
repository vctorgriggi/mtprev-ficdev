import 'server-only';

import { cookies } from 'next/headers';

import { AREA_DO_SEGURADO, COOKIE_SEGURADO } from './cookie';

/** Como no painel: o token fica só neste cookie `httpOnly`, preso ao caminho da área. */
export async function lerTokenDoSegurado(): Promise<string | undefined> {
  return (await cookies()).get(COOKIE_SEGURADO)?.value;
}

export async function gravarSessaoDoSegurado(token: string, expiraEm: Date) {
  (await cookies()).set(COOKIE_SEGURADO, token, {
    httpOnly: true,
    secure: process.env.NODE_ENV === 'production',
    sameSite: 'lax',
    path: AREA_DO_SEGURADO,
    expires: expiraEm,
  });
}

export async function apagarSessaoDoSegurado() {
  (await cookies()).delete({ name: COOKIE_SEGURADO, path: AREA_DO_SEGURADO });
}
