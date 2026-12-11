'use client';

import NavigateNextIcon from '@mui/icons-material/NavigateNextRounded';
import Breadcrumbs from '@mui/material/Breadcrumbs';
import Button, { type ButtonProps } from '@mui/material/Button';
import Link from '@mui/material/Link';
import Typography from '@mui/material/Typography';
import NextLink from 'next/link';

// Link para outra tela do painel passa pelo `next/link`: sem ele, o clique recarrega a página
// inteira. Server Component não pode passar `component={NextLink}` (função não atravessa para o
// cliente), então usa estes.

/**
 * Onde a ficha está: a lista de onde ela veio, clicável, e a própria ficha. Fica acima do título,
 * fora dos cartões, como em toda ficha do painel.
 */
export function Trilha({
  href,
  rotulo,
  atual,
}: {
  href: string;
  rotulo: string;
  atual: string;
}) {
  return (
    <Breadcrumbs
      aria-label="Onde você está"
      separator={<NavigateNextIcon fontSize="small" />}
      sx={(theme) => ({
        mb: 1,
        typography: 'body2',
        // No celular o título vem logo abaixo, inteiro: a trilha fica só com a lista.
        [theme.breakpoints.down('sm')]: {
          '& .MuiBreadcrumbs-li:last-of-type, & .MuiBreadcrumbs-separator': {
            display: 'none',
          },
        },
      })}
    >
      <Link component={NextLink} href={href} underline="hover" color="inherit">
        {rotulo}
      </Link>
      <Typography
        variant="body2"
        color="textPrimary"
        aria-current="page"
        sx={{ overflowWrap: 'anywhere' }}
      >
        {atual}
      </Typography>
    </Breadcrumbs>
  );
}

/** Botão que leva a outra tela do painel. */
export function BotaoLink(props: ButtonProps & { href: string }) {
  return <Button component={NextLink} {...props} />;
}
