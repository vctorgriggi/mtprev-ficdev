'use client';

import MenuRoundedIcon from '@mui/icons-material/MenuRounded';
import MuiAppBar from '@mui/material/AppBar';
import Box from '@mui/material/Box';
import Container from '@mui/material/Container';
import Divider from '@mui/material/Divider';
import IconButton from '@mui/material/IconButton';
import Stack from '@mui/material/Stack';
import { styled } from '@mui/material/styles';
import Toolbar from '@mui/material/Toolbar';
import Typography from '@mui/material/Typography';
import Link from 'next/link';
import { type ReactNode, useState, ViewTransition } from 'react';

import { MarcaPainel } from './marca';
import { LARGURA_MENU, Menu } from './menu';
import { RodapeDaPagina } from './rodape-da-pagina';
import { SeletorTema } from './seletor-tema';

// Barra na superfície, como o cabeçalho do site: a logo colorida pede fundo claro (ou o escuro do tema).
const Barra = styled(MuiAppBar, { shouldForwardProp: (p) => p !== 'open' })<{
  open?: boolean;
}>(({ theme, open }) => ({
  zIndex: theme.zIndex.drawer + 1,
  backgroundColor: theme.vars.palette.background.paper,
  color: theme.vars.palette.text.primary,
  backgroundImage: 'none',
  borderBottom: `1px solid ${theme.vars.palette.divider}`,
  [theme.breakpoints.up('md')]: {
    ...(open && {
      marginLeft: LARGURA_MENU,
      width: `calc(100% - ${LARGURA_MENU}px)`,
    }),
  },
}));

export function MolduraPainel({
  children,
  usuario,
  areas,
}: {
  children: ReactNode;
  /** Quem está logado; vem do servidor, que é quem lê a sessão. */
  usuario?: ReactNode;
  /** As rotas do menu para o perfil de quem está logado. */
  areas: Promise<readonly string[]>;
}) {
  const [abertoNoDesktop, setAbertoNoDesktop] = useState(true);
  const [abertoNoCelular, setAbertoNoCelular] = useState(false);
  const [rodape, setRodape] = useState<HTMLElement | null>(null);

  return (
    <Box sx={{ display: 'flex', minHeight: '100vh' }}>
      <Barra position="fixed" open={abertoNoDesktop} elevation={0}>
        <Toolbar sx={{ gap: 1 }}>
          <IconButton
            edge="start"
            aria-label="Abrir navegação"
            onClick={() => setAbertoNoCelular(true)}
            sx={{ display: { md: 'none' } }}
          >
            <MenuRoundedIcon />
          </IconButton>
          <IconButton
            edge="start"
            aria-label="Abrir navegação"
            onClick={() => setAbertoNoDesktop(true)}
            sx={{
              display: abertoNoDesktop
                ? 'none'
                : { xs: 'none', md: 'inline-flex' },
            }}
          >
            <MenuRoundedIcon />
          </IconButton>
          <Box
            component={Link}
            href="/painel"
            aria-label="MTPrev, painel de atendimento"
            sx={{ display: 'flex', ml: 0.5, borderRadius: 1 }}
          >
            <MarcaPainel altura={36} preload />
          </Box>
          <Divider
            orientation="vertical"
            flexItem
            sx={{ mx: 1.5, my: 2, display: { xs: 'none', sm: 'block' } }}
          />
          <Typography
            sx={{
              display: { xs: 'none', sm: 'block' },
              color: 'text.secondary',
              fontWeight: 600,
            }}
          >
            Painel de atendimento
          </Typography>
          <Box sx={{ flexGrow: 1 }} />
          <SeletorTema />
          {usuario}
        </Toolbar>
      </Barra>
      <Menu
        abertoNoDesktop={abertoNoDesktop}
        aoRecolher={() => setAbertoNoDesktop(false)}
        abertoNoCelular={abertoNoCelular}
        aoFecharNoCelular={() => setAbertoNoCelular(false)}
        areas={areas}
      />
      <Box
        component="main"
        sx={{
          flexGrow: 1,
          minWidth: 0,
          display: 'flex',
          flexDirection: 'column',
          bgcolor: 'background.default',
          // `clip`, não `auto`: corta o que vazar de lado sem virar contêiner de rolagem, senão o
          // rodapé sticky grudaria no <main>, que não rola, e não na janela.
          overflowX: 'clip',
        }}
      >
        <Toolbar />
        <Container
          maxWidth="xl"
          sx={{ my: { xs: 2, sm: 4 }, px: { xs: 2, sm: 3 }, flexGrow: 1 }}
        >
          <RodapeDaPagina value={rodape}>
            <ViewTransition>
              <Stack spacing={3}>{children}</Stack>
            </ViewTransition>
          </RodapeDaPagina>
        </Container>
        <Box
          ref={setRodape}
          sx={{
            position: 'sticky',
            bottom: 0,
            zIndex: (theme) => theme.zIndex.appBar,
          }}
        />
      </Box>
    </Box>
  );
}
