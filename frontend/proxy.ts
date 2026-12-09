import { type NextRequest, NextResponse } from 'next/server';

import {
  AREA_DO_SEGURADO,
  COOKIE_SEGURADO,
  COOKIE_SESSAO,
  entradaNaAreaVoltandoPara,
  entradaVoltandoPara,
  ENTRAR_NA_AREA,
  ENTRAR_NO_PAINEL,
} from '@/core/auth/cookie';
import { ehCodigoServico } from '@/features/servicos/tipos';

/**
 * Corre antes da renderização, quando ainda dá para responder com outro status ou redirecionar.
 * Só olha o que vem na requisição: quem valida a sessão é a API, a cada chamada.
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

  if (caminho.startsWith(AREA_DO_SEGURADO)) {
    // O envio de um formulário (POST da server action) passa: a action confere a sessão e, sem
    // ela, devolve o que a pessoa escreveu em vez de um redirecionamento que o apagaria.
    if (
      caminho === ENTRAR_NA_AREA ||
      request.method === 'POST' ||
      request.cookies.has(COOKIE_SEGURADO)
    ) {
      return NextResponse.next();
    }
    const destino =
      caminho === AREA_DO_SEGURADO
        ? ENTRAR_NA_AREA
        : entradaNaAreaVoltandoPara(caminho + request.nextUrl.search);
    return NextResponse.redirect(new URL(destino, request.url));
  }

  // Com Cache Components, a página já respondeu 200 quando descobre o código inválido.
  const codigo = caminho.split('/')[2] ?? '';
  if (ehCodigoServico(codigo)) return NextResponse.next();
  return NextResponse.rewrite(new URL('/_not-found', request.url));
}

export const config = {
  matcher: ['/servicos/:codigo', '/painel/:path*', '/minha-area/:path*'],
};
