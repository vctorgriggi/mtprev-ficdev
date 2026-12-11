import Box from '@mui/material/Box';
import Paper from '@mui/material/Paper';
import Stack from '@mui/material/Stack';
import Typography from '@mui/material/Typography';
import type { ReactNode } from 'react';

import type { Tom } from '@/core/lib/tipos';

import { ChipSituacao } from './celulas';
import { Trilha } from './links';
import { ESCALA_TITULOS } from './tema';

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

/**
 * Um bloco da ficha. Com `titulo`, abre com o h2 e, à direita dele, as ações que mexem só neste
 * bloco (como "Editar minuta" na resposta).
 */
export function Cartao({
  titulo,
  acoes,
  children,
}: {
  titulo?: string;
  acoes?: ReactNode;
  children: ReactNode;
}) {
  return (
    <Paper variant="outlined" sx={{ p: 3, minWidth: 0 }}>
      {titulo && (
        <Box
          sx={{
            display: 'flex',
            flexWrap: 'wrap',
            alignItems: 'center',
            justifyContent: 'space-between',
            columnGap: 2,
            rowGap: 1,
            mb: 2,
          }}
        >
          <Typography component="h2" sx={ESCALA_TITULOS.grupo}>
            {titulo}
          </Typography>
          {acoes && (
            <Box
              sx={{
                display: 'flex',
                gap: 1.5,
                '& .MuiButton-root': { whiteSpace: 'nowrap' },
              }}
            >
              {acoes}
            </Box>
          )}
        </Box>
      )}
      {children}
    </Paper>
  );
}

/**
 * O topo de toda ficha, acima da grade e fora dos cartões: a trilha (de que lista ela veio), o
 * nome (h1) com o chip de situação, as ações da ficha inteira à direita e, embaixo, a orientação
 * do que fazer agora. Os botões descem de linha inteiros e nunca quebram o próprio texto.
 */
export function CabecalhoFicha({
  trilha,
  titulo,
  situacao,
  acoes,
  orientacao,
}: {
  trilha: { href: string; rotulo: string };
  titulo: string;
  situacao?: { rotulo: string; tom: Tom };
  acoes?: ReactNode;
  orientacao?: ReactNode;
}) {
  return (
    <Box component="header" sx={{ mb: 3 }}>
      <Trilha href={trilha.href} rotulo={trilha.rotulo} atual={titulo} />
      {/* Ações que não cabem ao lado do nome descem inteiras para a linha de baixo, em vez de
          espremer o título até partir o protocolo. */}
      <Box
        sx={{
          display: 'flex',
          flexWrap: 'wrap',
          alignItems: 'flex-start',
          justifyContent: 'space-between',
          columnGap: 3,
          rowGap: 2,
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
            <ChipSituacao rotulo={situacao.rotulo} tom={situacao.tom} />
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
      {orientacao && (
        <Typography color="textSecondary" sx={{ mt: 1, maxWidth: '75ch' }}>
          {orientacao}
        </Typography>
      )}
    </Box>
  );
}

/** Uma linha de apoio quando a seção não tem o que mostrar. */
export function LinhaVazia({ children }: { children: string }) {
  return (
    <Typography variant="body2" color="textSecondary">
      {children}
    </Typography>
  );
}
