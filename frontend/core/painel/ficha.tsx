import ArrowBackIcon from '@mui/icons-material/ArrowBackRounded';
import Box from '@mui/material/Box';
import Chip from '@mui/material/Chip';
import Link from '@mui/material/Link';
import Paper from '@mui/material/Paper';
import Stack from '@mui/material/Stack';
import Typography from '@mui/material/Typography';
import type { ReactNode } from 'react';

import type { Tom } from '@/core/lib/tipos';

import { ESCALA_TITULOS } from './tema';
import { COR_DO_TOM } from './tom';

/** Toda ficha: conteúdo à esquerda, metadados e arquivos à direita (70/30). */
export function GradeFicha({ children }: { children: ReactNode }) {
  return (
    <Box
      sx={{
        display: 'flex',
        flexDirection: { xs: 'column', md: 'row' },
        gap: 4,
      }}
    >
      {children}
    </Box>
  );
}

export function ColunaPrincipal({ children }: { children: ReactNode }) {
  return (
    <Stack
      spacing={3}
      sx={{ flex: 1, minWidth: 0, width: '100%', alignSelf: 'flex-start' }}
    >
      {children}
    </Stack>
  );
}

/** Nunca grita mais que o conteúdo: cada bloco é um cartão próprio, com título de seção. */
export function ColunaLateral({ children }: { children: ReactNode }) {
  return (
    <Stack
      spacing={3}
      sx={{
        width: { xs: '100%', md: '30%' },
        flexShrink: 0,
        alignSelf: 'flex-start',
      }}
    >
      {children}
    </Stack>
  );
}

export function Cartao({ children }: { children: ReactNode }) {
  return (
    <Paper variant="outlined" sx={{ p: 3, minWidth: 0 }}>
      {children}
    </Paper>
  );
}

/**
 * O topo do primeiro cartão da ficha: o nome (h1) com o chip de situação ao lado e as ações à
 * direita. Nada embaixo do nome; o resto são campos rotulados do corpo. Os botões descem de linha
 * inteiros e nunca quebram o próprio texto.
 */
export function CabecalhoFicha({
  titulo,
  situacao,
  acoes,
}: {
  titulo: string;
  situacao?: { rotulo: string; tom: Tom };
  acoes?: ReactNode;
}) {
  // Ações que não cabem ao lado do nome descem inteiras para a linha de baixo, em vez de
  // espremer o título até partir o protocolo.
  return (
    <Box
      sx={{
        display: 'flex',
        flexWrap: 'wrap',
        alignItems: 'flex-start',
        justifyContent: 'space-between',
        columnGap: 3,
        rowGap: 2,
        mb: 3,
      }}
    >
      <Box
        sx={{
          minWidth: 0,
          display: 'flex',
          flexWrap: 'wrap',
          alignItems: 'center',
          columnGap: 1.5,
          rowGap: 0.75,
        }}
      >
        <Typography
          component="h1"
          sx={{ ...ESCALA_TITULOS.pagina, overflowWrap: 'anywhere' }}
        >
          {titulo}
        </Typography>
        {situacao && (
          <Chip
            size="small"
            variant="outlined"
            color={COR_DO_TOM[situacao.tom]}
            label={situacao.rotulo}
          />
        )}
      </Box>
      {acoes && (
        <Box
          sx={{
            display: 'flex',
            flexWrap: 'wrap',
            gap: 1.5,
            minWidth: 0,
            '& .MuiButton-root': { whiteSpace: 'nowrap' },
          }}
        >
          {acoes}
        </Box>
      )}
    </Box>
  );
}

/** Uma linha de apoio quando a seção não tem o que mostrar. */
export function LinhaVazia({ children }: { children: string }) {
  return (
    <Typography variant="body2" color="text.secondary">
      {children}
    </Typography>
  );
}

/** "← Solicitações": acima da ficha, de volta à lista de onde ela veio. */
export function LinkVoltar({ href, rotulo }: { href: string; rotulo: string }) {
  return (
    <Link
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
