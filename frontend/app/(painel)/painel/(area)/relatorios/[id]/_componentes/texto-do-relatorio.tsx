import Box from '@mui/material/Box';
import Typography from '@mui/material/Typography';

import { blocosDoTexto } from '@/features/relatorios/apresentacao';

export function TextoDoRelatorio({ texto }: { texto: string }) {
  return (
    <Box sx={{ overflowWrap: 'anywhere' }}>
      {blocosDoTexto(texto).map((bloco, i) => {
        switch (bloco.tipo) {
          case 'titulo':
            return (
              <Typography
                key={i}
                component="h3"
                variant="subtitle1"
                sx={{ fontWeight: 600, mt: i === 0 ? 0 : 2.5, mb: 0.5 }}
              >
                {bloco.texto}
              </Typography>
            );
          case 'lista':
            return (
              <Box component="ul" key={i} sx={{ my: 1, pl: 3 }}>
                {bloco.itens.map((item, j) => (
                  <Typography component="li" key={j}>
                    {item}
                  </Typography>
                ))}
              </Box>
            );
          case 'paragrafo':
            return (
              <Typography key={i} sx={{ whiteSpace: 'pre-line', mb: 1 }}>
                {bloco.texto}
              </Typography>
            );
        }
      })}
    </Box>
  );
}
