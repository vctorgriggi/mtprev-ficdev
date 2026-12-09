import { type NextRequest, NextResponse } from 'next/server';

import {
  COOKIE_SESSAO,
  entradaVoltandoPara,
  ENTRAR_NO_PAINEL,
} from '@/core/auth/cookie';
import { ehCodigoServico } from '@/features/servicos/tipos';

/**
 * Corre antes da renderização, quando ainda dá para responder com outro status ou redirecionar.
 * Só olha o que vem na requisição: quem valida a sessão é a API, a cada chamada do painel.
 */
export function proxy(request: NextRequest) {
  const caminho = request.nextUrl.pathname;

  if (caminho.startsWith('/painel')) {
    // Sem cookie, nem tenta: vai direto para a entrada, sem desenhar a moldura antes.
    if (caminho === ENTRAR_NO_PAINEL || request.cookies.has(COOKIE_SESSAO)) {
      return NextResponse.next();
    }
    // Guarda o link aberto: depois de entrar, a pessoa chega onde queria, não ao início.
    const destino =
      caminho === '/painel'
        ? ENTRAR_NO_PAINEL
        : entradaVoltandoPara(caminho + request.nextUrl.search);
    return NextResponse.redirect(new URL(destino, request.url));
  }

  // Com Cache Components, a página já respondeu 200 quando descobre o código inválido.
  const codigo = caminho.split('/')[2] ?? '';
  if (ehCodigoServico(codigo)) return NextResponse.next();
  return NextResponse.rewrite(new URL('/_not-found', request.url));
}

export const config = {
  matcher: ['/servicos/:codigo', '/painel/:path*'],
};
