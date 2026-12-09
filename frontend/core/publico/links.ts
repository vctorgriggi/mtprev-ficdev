import { AREA_DO_SEGURADO } from '@/core/auth/cookie';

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
