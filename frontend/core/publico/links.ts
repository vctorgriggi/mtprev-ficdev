import {
  AREA_DO_SEGURADO,
  ENTRAR_NA_AREA,
  NOVO_PEDIDO_NA_AREA,
} from '@/core/auth/cookie';

/** Módulo comum, não `'use client'`: a moldura (servidor) e o menu (cliente) leem os mesmos. */
export const LINKS_PRINCIPAIS = [
  { href: '/servicos', rotulo: 'Serviços' },
  { href: '/simulador', rotulo: 'Simulador' },
  { href: '/duvidas', rotulo: 'Dúvidas' },
  { href: '/acompanhar', rotulo: 'Acompanhar pedido' },
];

/** Botão ao lado de "Fazer um pedido" a partir de `sm`; no menu compacto, também o último item. */
export const LINK_AREA_DO_SEGURADO = {
  href: AREA_DO_SEGURADO,
  rotulo: 'Área do segurado',
};

/**
 * O cookie da área só vai para `/minha-area`: fora dela o site não sabe quem entrou. A página de
 * entrada fica fora: ali ninguém se identificou ainda.
 */
export const naAreaDoSegurado = (atual: string | null): boolean =>
  atual !== null &&
  (atual === AREA_DO_SEGURADO || atual.startsWith(`${AREA_DO_SEGURADO}/`)) &&
  atual !== ENTRAR_NA_AREA;

/** Dentro da área, o pedido do topo é o da conta, para não nascer solto de quem se identificou. */
export const destinoDoPedido = (atual: string | null): string =>
  naAreaDoSegurado(atual) ? NOVO_PEDIDO_NA_AREA : '/solicitar';
