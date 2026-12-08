import { type NextRequest, NextResponse } from 'next/server';

import { ehCodigoServico } from '@/features/servicos/tipos';

/**
 * Com Cache Components a página já começou a responder 200 quando descobre o código inválido.
 * Aqui, antes da renderização, a lista fixa de códigos permite responder 404 de verdade.
 */
export function proxy(request: NextRequest) {
  const codigo = request.nextUrl.pathname.split('/')[2] ?? '';
  if (ehCodigoServico(codigo)) return NextResponse.next();
  return NextResponse.rewrite(new URL('/_not-found', request.url));
}

export const config = {
  matcher: '/servicos/:codigo',
};
