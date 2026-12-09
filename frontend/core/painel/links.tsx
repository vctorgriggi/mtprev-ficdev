'use client';

import ArrowBackIcon from '@mui/icons-material/ArrowBackRounded';
import Button, { type ButtonProps } from '@mui/material/Button';
import Link from '@mui/material/Link';
import NextLink from 'next/link';

// Link para outra tela do painel passa pelo `next/link`: sem ele, o clique recarrega a página
// inteira. Server Component não pode passar `component={NextLink}` (função não atravessa para o
// cliente), então usa estes.

/** "← Solicitações": acima da ficha, de volta à lista de onde ela veio. */
export function LinkVoltar({ href, rotulo }: { href: string; rotulo: string }) {
  return (
    <Link
      component={NextLink}
      href={href}
      variant="body2"
      underline="hover"
      sx={{
        display: 'inline-flex',
        alignItems: 'center',
        gap: 0.5,
        mb: 1,
        alignSelf: 'flex-start',
      }}
    >
      <ArrowBackIcon fontSize="small" />
      {rotulo}
    </Link>
  );
}

/** Botão que leva a outra tela do painel. */
export function BotaoLink(props: ButtonProps & { href: string }) {
  return <Button component={NextLink} {...props} />;
}
