'use client';

import Box from '@mui/material/Box';
import Container from '@mui/material/Container';
import Stack from '@mui/material/Stack';
import { createContext, type ReactNode, use } from 'react';
import { createPortal } from 'react-dom';

/**
 * O pé da área de conteúdo: um elemento sticky, da largura do <main>, preso ao fim da janela
 * enquanto a página rola. `null` fora da moldura.
 */
export const RodapeDaPagina = createContext<HTMLElement | null>(null);

/**
 * A barra das ações que fecham uma página longa, como a decisão sobre a minuta: uma faixa de
 * largura inteira no rodapé, sempre à vista, com o conteúdo na mesma coluna da página. As
 * ações ficam à direita. Sem a moldura (teste), fica no lugar.
 */
export function BarraDoRodape({ children }: { children: ReactNode }) {
  const rodape = use(RodapeDaPagina);
  const barra = (
    <Box
      sx={(theme) => ({
        bgcolor: 'background.paper',
        borderTop: 1,
        borderColor: 'divider',
        boxShadow: '0 -2px 8px rgba(0,0,0,0.06)',
        // No escuro a sombra não aparece: a faixa sobe um degrau de superfície.
        ...theme.applyStyles('dark', {
          boxShadow: '0 -2px 8px rgba(0,0,0,0.4)',
          backgroundImage: theme.vars.overlays[4],
        }),
      })}
    >
      <Container maxWidth="xl" sx={{ px: { xs: 2, sm: 3 }, py: 1.5 }}>
        <Stack
          direction="row"
          useFlexGap
          sx={{
            alignItems: 'center',
            justifyContent: 'flex-end',
            flexWrap: 'wrap',
            gap: 1.5,
            // Botão nunca quebra em duas linhas: sem espaço, desce inteiro.
            '& .MuiButton-root': { whiteSpace: 'nowrap' },
          }}
        >
          {children}
        </Stack>
      </Container>
    </Box>
  );
  return rodape ? createPortal(barra, rodape) : barra;
}
