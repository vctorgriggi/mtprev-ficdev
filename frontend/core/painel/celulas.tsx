'use client';

import Box from '@mui/material/Box';
import Chip from '@mui/material/Chip';
import Stack from '@mui/material/Stack';
import type { SxProps, Theme } from '@mui/material/styles';
import Tooltip from '@mui/material/Tooltip';
import Typography from '@mui/material/Typography';

import { TRACO } from '@/core/lib/formatos';
import type { Tom } from '@/core/lib/tipos';

import { COR_DO_TOM } from './tom';

const CENTRO = {
  display: 'flex',
  alignItems: 'center',
  height: '100%',
} as const;

/**
 * O dado principal e uma linha de apoio, na altura da linha da tabela. O texto que não cabe
 * termina em reticências e aparece inteiro ao passar o mouse.
 */
export function CelulaEmpilhada({
  principal,
  apoio,
}: {
  principal: string;
  apoio?: string | null;
}) {
  return (
    <Stack
      sx={{ justifyContent: 'center', gap: 0.25, minWidth: 0, height: '100%' }}
    >
      <Tooltip title={principal} enterDelay={500}>
        <Typography
          variant="body2"
          noWrap
          sx={{ fontWeight: 500, lineHeight: 1.4 }}
        >
          {principal}
        </Typography>
      </Tooltip>
      {apoio && (
        <Tooltip title={apoio} enterDelay={500}>
          <Typography
            variant="body2"
            noWrap
            sx={{ color: 'text.secondary', lineHeight: 1.4 }}
          >
            {apoio}
          </Typography>
        </Tooltip>
      )}
    </Stack>
  );
}

/** Texto de apoio numa coluna própria; vazio vira traço; cortado, aparece inteiro ao passar o mouse. */
export function CelulaSecundaria({ valor }: { valor?: string | null }) {
  const texto = valor?.trim();
  return (
    <Box sx={{ ...CENTRO, minWidth: 0 }}>
      <Tooltip title={texto ?? ''} enterDelay={500}>
        <Typography variant="body2" noWrap sx={{ color: 'text.secondary' }}>
          {texto || TRACO}
        </Typography>
      </Tooltip>
    </Box>
  );
}

/** O chip de situação do painel, o mesmo dentro e fora da tabela: pequeno e com contorno. */
export function ChipSituacao({
  rotulo,
  tom,
  sx,
}: {
  rotulo: string;
  tom: Tom;
  sx?: SxProps<Theme>;
}) {
  return (
    <Chip
      size="small"
      variant="outlined"
      color={COR_DO_TOM[tom]}
      label={rotulo}
      sx={sx}
    />
  );
}

export function CelulaSituacao({ rotulo, tom }: { rotulo: string; tom: Tom }) {
  return (
    <Box sx={CENTRO}>
      <ChipSituacao rotulo={rotulo} tom={tom} />
    </Box>
  );
}

/** Data da linha, no tamanho e na cor do texto de apoio; `apoio` abaixo (ex.: "há 3 dias"). */
export function CelulaData({
  valor,
  apoio,
}: {
  valor: string;
  apoio?: string;
}) {
  return (
    <Stack sx={{ justifyContent: 'center', gap: 0.25, height: '100%' }}>
      <Typography
        variant="body2"
        sx={{ color: 'text.secondary', lineHeight: 1.4 }}
      >
        {valor}
      </Typography>
      {apoio && (
        <Typography
          variant="body2"
          sx={{ color: 'text.secondary', lineHeight: 1.4 }}
        >
          {apoio}
        </Typography>
      )}
    </Stack>
  );
}
