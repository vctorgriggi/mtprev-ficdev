import 'server-only';

import { cookies } from 'next/headers';

import type { PedidoRegistrado } from './tipos';
import { validarConsulta } from './validacao';

const COOKIE = 'mtprev_acompanhamento';
const CAMINHO = '/acompanhar';

/** Protocolo e código ficam neste cookie, não na URL: a URL vai para histórico e log. */
export async function lerConsulta(): Promise<PedidoRegistrado | null> {
  const valor = (await cookies()).get(COOKIE)?.value;
  if (!valor) return null;
  const [protocolo = '', codigo = ''] = valor.split(' ');
  const r = validarConsulta({ protocolo, codigo });
  return r.ok ? r.dados : null;
}

export async function gravarConsulta(pedido: PedidoRegistrado) {
  (await cookies()).set(COOKIE, `${pedido.protocolo} ${pedido.codigo}`, {
    httpOnly: true,
    secure: process.env.NODE_ENV === 'production',
    sameSite: 'lax',
    path: CAMINHO,
    maxAge: 30 * 60,
  });
}

export async function apagarConsulta() {
  (await cookies()).delete({ name: COOKIE, path: CAMINHO });
}
