'use client';

import ChevronLeftRoundedIcon from '@mui/icons-material/ChevronLeftRounded';
import InboxRoundedIcon from '@mui/icons-material/InboxRounded';
import ManageAccountsRoundedIcon from '@mui/icons-material/ManageAccountsRounded';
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
import Link from 'next/link';
import { usePathname } from 'next/navigation';
import { Suspense, use } from 'react';

export const LARGURA_MENU = 240;

/** As seções do menu; cada rota nova do painel entra aqui. */
const SECOES = [
  {
    titulo: 'Atendimento',
    itens: [
      {
        href: '/painel/solicitacoes',
        rotulo: 'Solicitações',
        Icone: InboxRoundedIcon,
      },
    ],
  },
  {
    titulo: 'Administração',
    itens: [
      {
        href: '/painel/contas',
        rotulo: 'Contas do painel',
        Icone: ManageAccountsRoundedIcon,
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
  areas,
}: PropsItens & { atual: string | null; areas: readonly string[] }) {
  const secoes = SECOES.map((s) => ({
    ...s,
    itens: s.itens.filter((i) => areas.includes(i.href)),
  })).filter((s) => s.itens.length > 0);
  return (
    <List
      component="nav"
      aria-label="Seções do painel"
      disablePadding
      sx={{ py: 1 }}
    >
      {secoes.map((secao) => (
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
          {secao.itens.map(({ href, rotulo, Icone }) => {
            const selecionado =
              atual !== null &&
              (atual === href || atual.startsWith(`${href}/`));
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

type PropsComAreas = PropsItens & { areas: Promise<readonly string[]> };

function ItensComRota({ areas, ...props }: PropsComAreas) {
  return <ItensMenu {...props} atual={usePathname()} areas={use(areas)} />;
}

// Rota e perfil só existem na requisição: sem o Suspense, a moldura não pré-renderiza. Até o
// perfil chegar, o menu fica vazio; mostrar tudo seria oferecer o que a API vai recusar.
function ItensDoMenu(props: PropsComAreas) {
  return (
    <Suspense fallback={<ItensMenu {...props} atual={null} areas={[]} />}>
      <ItensComRota {...props} />
    </Suspense>
  );
}

export function Menu({
  abertoNoDesktop,
  aoRecolher,
  abertoNoCelular,
  aoFecharNoCelular,
  areas,
}: {
  abertoNoDesktop: boolean;
  aoRecolher: () => void;
  abertoNoCelular: boolean;
  aoFecharNoCelular: () => void;
  /** As rotas que o perfil abre; o menu só mostra estas. */
  areas: Promise<readonly string[]>;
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
        <ItensDoMenu aoNavegar={aoFecharNoCelular} areas={areas} />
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
            justifyContent: 'flex-end',
            pl: 2.5,
            pr: 1,
          }}
        >
          <IconButton
            onClick={aoRecolher}
            aria-label="Recolher navegação"
            sx={{ color: 'text.secondary' }}
          >
            <ChevronLeftRoundedIcon />
          </IconButton>
        </Toolbar>
        <Divider />
        <ItensDoMenu recolhido={!abertoNoDesktop} areas={areas} />
      </TrilhoMenu>
    </>
  );
}
