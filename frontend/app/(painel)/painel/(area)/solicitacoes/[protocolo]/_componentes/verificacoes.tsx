import CancelRoundedIcon from '@mui/icons-material/CancelRounded';
import CheckCircleRoundedIcon from '@mui/icons-material/CheckCircleRounded';
import WarningRoundedIcon from '@mui/icons-material/WarningRounded';
import Box from '@mui/material/Box';
import Stack from '@mui/material/Stack';
import Typography from '@mui/material/Typography';

import { ESCALA_TITULOS, VISUALMENTE_OCULTO } from '@/core/painel/tema';
import { emOrdemDeAtencao } from '@/features/solicitacoes/ficha';
import type { Minuta } from '@/features/solicitacoes/tipos';

/** Forma e cor dizem o resultado juntas: quem não distingue a cor ainda vê ✓, ! e ✕. */
const RESULTADO = {
  ok: { Icone: CheckCircleRoundedIcon, cor: 'success', rotulo: 'OK' },
  inconclusivo: {
    Icone: WarningRoundedIcon,
    cor: 'warning',
    rotulo: 'Inconclusiva',
  },
  falhou: { Icone: CancelRoundedIcon, cor: 'error', rotulo: 'Falhou' },
} as const;

/**
 * As checagens do código sobre a minuta, o que pede atenção no topo e com fundo; as que passaram
 * ficam embaixo, discretas. Nome da regra numa linha, o que se viu na outra.
 */
export function Verificacoes({
  verificacoes,
}: {
  verificacoes: Minuta['verificacoes'];
}) {
  const ok = verificacoes.filter((v) => v.resultado === 'ok').length;
  return (
    <>
      <Stack
        direction="row"
        sx={{
          alignItems: 'baseline',
          justifyContent: 'space-between',
          mb: 1.5,
        }}
      >
        <Typography component="h3" sx={ESCALA_TITULOS.secao}>
          Verificações
        </Typography>
        <Typography variant="body2" color="textSecondary">
          {ok} de {verificacoes.length} sem ressalva
        </Typography>
      </Stack>
      <Stack
        component="ul"
        spacing={0.5}
        sx={{ m: 0, p: 0, listStyle: 'none' }}
      >
        {emOrdemDeAtencao(verificacoes).map((v, i) => {
          const { Icone, cor, rotulo } = RESULTADO[v.resultado];
          const atencao = v.resultado !== 'ok';
          return (
            <Stack
              component="li"
              key={`${v.regra}-${i}`}
              direction="row"
              spacing={1.5}
              sx={{
                alignItems: 'flex-start',
                px: 1.5,
                py: 1,
                borderRadius: 1,
                bgcolor: atencao
                  ? `rgba(var(--mtprev-palette-${cor}-mainChannel) / 0.08)`
                  : 'transparent',
              }}
            >
              <Icone
                fontSize="small"
                color={cor}
                aria-hidden
                sx={{ mt: '2px', flexShrink: 0 }}
              />
              <Box sx={{ minWidth: 0 }}>
                <Typography
                  variant="body2"
                  sx={{ fontWeight: atencao ? 600 : 400 }}
                >
                  <Box component="span" sx={VISUALMENTE_OCULTO}>
                    {rotulo}:{' '}
                  </Box>
                  {v.regra}
                </Typography>
                {v.detalhe && (
                  <Typography variant="body2" color="textSecondary">
                    {v.detalhe}
                  </Typography>
                )}
              </Box>
            </Stack>
          );
        })}
      </Stack>
    </>
  );
}
