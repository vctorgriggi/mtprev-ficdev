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
import Image from 'next/image';
import Link from 'next/link';
import { type ReactNode, useState, ViewTransition } from 'react';

import { MARCA_CLARA, MARCA_ESCURA } from '@/core/marca';

import { LARGURA_MENU, Menu } from './menu';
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

export function MolduraPainel({ children }: { children: ReactNode }) {
  const [abertoNoDesktop, setAbertoNoDesktop] = useState(true);
  const [abertoNoCelular, setAbertoNoCelular] = useState(false);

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
            <Box
              sx={[
                { display: 'flex' },
                (t) => t.applyStyles('dark', { display: 'none' }),
              ]}
            >
              <Image
                src={MARCA_CLARA}
                alt="MTPrev"
                preload
                style={{ height: 36, width: 'auto' }}
              />
            </Box>
            <Box
              sx={[
                { display: 'none' },
                (t) => t.applyStyles('dark', { display: 'flex' }),
              ]}
            >
              <Image
                src={MARCA_ESCURA}
                alt="MTPrev"
                style={{ height: 36, width: 'auto' }}
              />
            </Box>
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
        </Toolbar>
      </Barra>
      <Menu
        abertoNoDesktop={abertoNoDesktop}
        aoRecolher={() => setAbertoNoDesktop(false)}
        abertoNoCelular={abertoNoCelular}
        aoFecharNoCelular={() => setAbertoNoCelular(false)}
      />
      <Box
        component="main"
        sx={{
          flexGrow: 1,
          minWidth: 0,
          bgcolor: 'background.default',
          overflowX: 'clip',
        }}
      >
        <Toolbar />
        <Container
          maxWidth="xl"
          sx={{ my: { xs: 2, sm: 4 }, px: { xs: 2, sm: 3 } }}
        >
          <ViewTransition>
            <Stack spacing={3}>{children}</Stack>
          </ViewTransition>
        </Container>
      </Box>
    </Box>
  );
}
