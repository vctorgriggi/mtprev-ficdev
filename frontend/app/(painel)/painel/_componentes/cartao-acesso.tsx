import Box from '@mui/material/Box';
import Paper from '@mui/material/Paper';
import Typography from '@mui/material/Typography';
import type { ReactNode } from 'react';

import { MarcaPainel } from '@/core/painel/marca';
import { ESCALA_TITULOS } from '@/core/painel/tema';

/** O cartão centrado das telas fora da moldura: entrar e trocar a senha temporária. */
export function CartaoAcesso({
  titulo,
  descricao,
  children,
}: {
  titulo: string;
  descricao: string;
  children: ReactNode;
}) {
  return (
    <Box
      component="main"
      sx={{
        minHeight: '100vh',
        display: 'grid',
        placeItems: 'center',
        bgcolor: 'background.default',
        px: 2,
      }}
    >
      <Paper
        variant="outlined"
        sx={{ width: '100%', maxWidth: 400, p: { xs: 3, sm: 4 } }}
      >
        <Box sx={{ display: 'flex', mb: 3 }}>
          <MarcaPainel altura={44} preload />
        </Box>
        <Typography component="h1" sx={ESCALA_TITULOS.pagina}>
          {titulo}
        </Typography>
        <Typography
          variant="body2"
          color="text.secondary"
          sx={{ mt: 0.5, mb: 3 }}
        >
          {descricao}
        </Typography>
        {children}
      </Paper>
    </Box>
  );
}
