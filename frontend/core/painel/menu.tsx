'use client';

import ChevronLeftRoundedIcon from '@mui/icons-material/ChevronLeftRounded';
import InboxRoundedIcon from '@mui/icons-material/InboxRounded';
import Divider from '@mui/material/Divider';
import MuiDrawer, { drawerClasses } from '@mui/material/Drawer';
import IconButton from '@mui/material/IconButton';
import List from '@mui/material/List';
import ListItem from '@mui/material/ListItem';
import ListItemButton from '@mui/material/ListItemButton';
import ListItemIcon from '@mui/material/ListItemIcon';
import ListItemText from '@mui/material/ListItemText';
import ListSubheader from '@mui/material/ListSubheader';
import { type CSSObject, styled, type Theme } from '@mui/material/styles';
import Toolbar from '@mui/material/Toolbar';
import Tooltip from '@mui/material/Tooltip';
import Typography from '@mui/material/Typography';
import Link from 'next/link';
import { usePathname } from 'next/navigation';
import { Suspense } from 'react';

export const LARGURA_MENU = 240;

/** As seções do menu; cada rota nova do painel entra aqui. */
const SECOES = [
  {
    titulo: 'Atendimento',
    itens: [
      {
        href: '/painel',
        rotulo: 'Solicitações',
        Icone: InboxRoundedIcon,
        prefixo: '/painel/solicitacoes',
      },
    ],
  },
];

const aberto = (theme: Theme): CSSObject => ({
  width: LARGURA_MENU,
  transition: theme.transitions.create('width', {
    easing: theme.transitions.easing.sharp,
    duration: theme.transitions.duration.enteringScreen,
  }),
  overflowX: 'hidden',
});

const fechado = (theme: Theme): CSSObject => ({
  width: theme.spacing(7),
  [theme.breakpoints.up('sm')]: { width: theme.spacing(9) },
  transition: theme.transitions.create('width', {
    easing: theme.transitions.easing.sharp,
    duration: theme.transitions.duration.leavingScreen,
  }),
  overflowX: 'hidden',
});

// Mini-variant (md+): anima entre o trilho de 240px e o de ícones; `open` não vaza para o DOM.
const TrilhoMenu = styled(MuiDrawer, {
  shouldForwardProp: (p) => p !== 'open',
})(({ theme, open }) => ({
  width: LARGURA_MENU,
  flexShrink: 0,
  whiteSpace: 'nowrap',
  boxSizing: 'border-box',
  ...(open ? aberto(theme) : fechado(theme)),
  [`& .${drawerClasses.paper}`]: {
    ...(open ? aberto(theme) : fechado(theme)),
    backgroundColor: theme.vars.palette.background.paper,
    borderRight: `1px solid ${theme.vars.palette.divider}`,
  },
}));

interface PropsItens {
  recolhido?: boolean;
  aoNavegar?: () => void;
}

function ItensMenu({
  recolhido = false,
  aoNavegar,
  atual,
}: PropsItens & { atual: string | null }) {
  return (
    <List
      component="nav"
      aria-label="Seções do painel"
      disablePadding
      sx={{ py: 1 }}
    >
      {SECOES.map((secao) => (
        <div key={secao.titulo}>
          {recolhido ? (
            <Divider sx={{ my: 1 }} />
          ) : (
            <ListSubheader
              component="div"
              disableSticky
              sx={{
                px: 2.5,
                mt: 1,
                bgcolor: 'transparent',
                color: 'text.secondary',
                fontSize: '0.8125rem',
                fontWeight: 600,
                lineHeight: '24px',
              }}
            >
              {secao.titulo}
            </ListSubheader>
          )}
          {secao.itens.map(({ href, rotulo, Icone, prefixo }) => {
            const selecionado =
              atual !== null && (atual === href || atual.startsWith(prefixo));
            return (
              <ListItem
                key={href}
                disablePadding
                sx={{ display: 'block', mb: 0.5 }}
              >
                <Tooltip title={recolhido ? rotulo : ''} placement="right">
                  <ListItemButton
                    component={Link}
                    href={href}
                    selected={selecionado}
                    aria-current={selecionado ? 'page' : undefined}
                    onClick={aoNavegar}
                    sx={{
                      minHeight: 44,
                      px: 2.5,
                      color: 'text.secondary',
                      justifyContent: recolhido ? 'center' : 'flex-start',
                      // Ativo: cor, fundo e peso; o estado não depende só da cor.
                      '&.Mui-selected': {
                        color: 'primary.main',
                        '& .MuiListItemText-primary': { fontWeight: 600 },
                      },
                    }}
                  >
                    <ListItemIcon
                      sx={{
                        minWidth: 0,
                        mr: recolhido ? 0 : 2,
                        justifyContent: 'center',
                        color: 'inherit',
                      }}
                    >
                      <Icone />
                    </ListItemIcon>
                    {!recolhido && <ListItemText primary={rotulo} />}
                  </ListItemButton>
                </Tooltip>
              </ListItem>
            );
          })}
        </div>
      ))}
    </List>
  );
}

function ItensComRota(props: PropsItens) {
  return <ItensMenu {...props} atual={usePathname()} />;
}

// A rota só existe na requisição: sem o Suspense, a página dinâmica não pré-renderiza a moldura.
function ItensDoMenu(props: PropsItens) {
  return (
    <Suspense fallback={<ItensMenu {...props} atual={null} />}>
      <ItensComRota {...props} />
    </Suspense>
  );
}

export function Menu({
  abertoNoDesktop,
  aoRecolher,
  abertoNoCelular,
  aoFecharNoCelular,
}: {
  abertoNoDesktop: boolean;
  aoRecolher: () => void;
  abertoNoCelular: boolean;
  aoFecharNoCelular: () => void;
}) {
  return (
    <>
      <MuiDrawer
        variant="temporary"
        open={abertoNoCelular}
        onClose={aoFecharNoCelular}
        ModalProps={{ keepMounted: true }}
        sx={{
          display: { xs: 'block', md: 'none' },
          [`& .${drawerClasses.paper}`]: {
            width: LARGURA_MENU,
            boxSizing: 'border-box',
          },
        }}
      >
        <Toolbar />
        <Divider />
        <ItensDoMenu aoNavegar={aoFecharNoCelular} />
      </MuiDrawer>
      <TrilhoMenu
        variant="permanent"
        open={abertoNoDesktop}
        sx={{ display: { xs: 'none', md: 'block' } }}
      >
        <Toolbar
          disableGutters
          sx={{
            display: 'flex',
            alignItems: 'center',
            justifyContent: abertoNoDesktop ? 'space-between' : 'flex-end',
            pl: 2.5,
            pr: 1,
          }}
        >
          {abertoNoDesktop && (
            <Typography
              sx={{
                fontWeight: 700,
                color: 'primary.main',
                letterSpacing: '-0.01em',
              }}
            >
              MTPrev
            </Typography>
          )}
          <IconButton
            onClick={aoRecolher}
            aria-label="Recolher navegação"
            sx={{ color: 'text.secondary' }}
          >
            <ChevronLeftRoundedIcon />
          </IconButton>
        </Toolbar>
        <Divider />
        <ItensDoMenu recolhido={!abertoNoDesktop} />
      </TrilhoMenu>
    </>
  );
}
