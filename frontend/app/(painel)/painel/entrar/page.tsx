import Box from '@mui/material/Box';
import Paper from '@mui/material/Paper';
import Typography from '@mui/material/Typography';
import type { Metadata } from 'next';

import { MarcaPainel } from '@/core/painel/marca';
import { ESCALA_TITULOS } from '@/core/painel/tema';

import { FormularioEntrada } from './formulario';

export const metadata: Metadata = { title: 'Entrar' };

export default function PaginaEntrar() {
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
          Entrar no painel
        </Typography>
        <Typography
          variant="body2"
          color="text.secondary"
          sx={{ mt: 0.5, mb: 3 }}
        >
          Painel de atendimento do MTPrev, para servidores.
        </Typography>
        <FormularioEntrada />
      </Paper>
    </Box>
  );
}
