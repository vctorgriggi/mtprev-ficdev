'use client';

import MenuRoundedIcon from '@mui/icons-material/MenuRounded';
import MuiAppBar from '@mui/material/AppBar';
import Box from '@mui/material/Box';
import Container from '@mui/material/Container';
import IconButton from '@mui/material/IconButton';
import Stack from '@mui/material/Stack';
import { alpha, styled } from '@mui/material/styles';
import Toolbar from '@mui/material/Toolbar';
import Typography from '@mui/material/Typography';
import { type ReactNode, useState } from 'react';

import { LARGURA_MENU, Menu } from './menu';
import { SeletorTema } from './seletor-tema';
import { FOCO_NA_MARCA } from './tema';

// A barra é a assinatura azul nos dois esquemas; `enableColorOnDark` impede o MUI de trocá-la pelo cinza.
const Barra = styled(MuiAppBar, { shouldForwardProp: (p) => p !== 'open' })<{
  open?: boolean;
}>(({ theme, open }) => ({
  zIndex: theme.zIndex.drawer + 1,
  backgroundColor: theme.vars.palette.marca.main,
  color: theme.vars.palette.marca.contrastText,
  backgroundImage: 'none',
  borderBottom: `1px solid ${alpha('#fff', 0.12)}`,
  '& .MuiIconButton-root': {
    color: '#fff',
    '&:hover': { backgroundColor: alpha('#fff', 0.12) },
  },
  '& .MuiButtonBase-root, & a': FOCO_NA_MARCA,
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
      <Barra
        position="fixed"
        open={abertoNoDesktop}
        elevation={0}
        enableColorOnDark
      >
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
          <Typography
            sx={{
              color: '#fff',
              fontWeight: 600,
              ml: 0.5,
              fontSize: { xs: '1.0625rem', sm: '1.25rem' },
            }}
          >
            Atendimento MTPrev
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
          <Stack spacing={3}>{children}</Stack>
        </Container>
      </Box>
    </Box>
  );
}
