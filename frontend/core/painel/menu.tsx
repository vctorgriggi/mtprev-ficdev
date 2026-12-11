'use client';

import ChevronLeftRoundedIcon from '@mui/icons-material/ChevronLeftRounded';
import InboxRoundedIcon from '@mui/icons-material/InboxRounded';
import InsightsRoundedIcon from '@mui/icons-material/InsightsRounded';
import LibraryBooksRoundedIcon from '@mui/icons-material/LibraryBooksRounded';
import ManageAccountsRoundedIcon from '@mui/icons-material/ManageAccountsRounded';
import QuestionAnswerRoundedIcon from '@mui/icons-material/QuestionAnswerRounded';
import SummarizeRoundedIcon from '@mui/icons-material/SummarizeRounded';
import Badge from '@mui/material/Badge';
import Box from '@mui/material/Box';
import Divider from '@mui/material/Divider';
import MuiDrawer, { drawerClasses } from '@mui/material/Drawer';
import IconButton from '@mui/material/IconButton';
import List from '@mui/material/List';
import ListItem from '@mui/material/ListItem';
import ListItemButton from '@mui/material/ListItemButton';
import ListItemIcon from '@mui/material/ListItemIcon';
import ListItemText from '@mui/material/ListItemText';
import ListSubheader from '@mui/material/ListSubheader';
import Skeleton from '@mui/material/Skeleton';
import { type CSSObject, styled, type Theme } from '@mui/material/styles';
import Toolbar from '@mui/material/Toolbar';
import Tooltip from '@mui/material/Tooltip';
import Link from 'next/link';
import { usePathname } from 'next/navigation';
import { Suspense, use, useEffect, useState } from 'react';

import { useAjuda } from './ajuda';
import { MarcaPainel } from './marca';
import { VISUALMENTE_OCULTO } from './tema';

export const LARGURA_MENU = 240;

/** O número no item: quantos esperam ali. Sem número (falha, zero), sem selo. */
export type Selos = Partial<Record<string, number>>;

/**
 * As seções do menu; cada rota nova do painel entra aqui. A primeira não tem título: é o
 * trabalho do dia, logo abaixo da marca.
 */
type Secao = {
  chave: string;
  titulo?: string;
  itens: {
    href: string;
    rotulo: string;
    Icone: typeof InboxRoundedIcon;
    /** Fora do Next (o dashboard): navegação de página inteira, sem o `next/link`. */
    externo?: boolean;
  }[];
};

const SECOES: Secao[] = [
  {
    chave: 'inicio',
    itens: [
      {
        href: '/painel/solicitacoes',
        rotulo: 'Solicitações',
        Icone: InboxRoundedIcon,
      },
    ],
  },
  {
    chave: 'conhecimento',
    titulo: 'Base de conhecimento',
    itens: [
      {
        href: '/painel/acervo',
        rotulo: 'Acervo',
        Icone: LibraryBooksRoundedIcon,
      },
    ],
  },
  {
    chave: 'gestao',
    titulo: 'Gestão',
    itens: [
      {
        href: '/painel/relatorios',
        rotulo: 'Relatórios',
        Icone: SummarizeRoundedIcon,
      },
    ],
  },
  {
    chave: 'administracao',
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

/** O que o selo diz ao leitor de tela, depois do nome do item. */
const DO_SELO: Partial<Record<string, string>> = {
  '/painel/solicitacoes': 'em aberto',
};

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
  dashboard,
  selos,
}: PropsItens & {
  atual: string | null;
  areas: readonly string[];
  dashboard: string | null;
  selos: Selos;
}) {
  const secoes: Secao[] = SECOES.map((s) => ({
    ...s,
    itens: s.itens.filter((i) => areas.includes(i.href)),
  })).filter((s) => s.itens.length > 0);
  if (dashboard) {
    // O dashboard roda fora do Next: entra na seção de gestão, antes dos relatórios.
    const item = {
      href: dashboard,
      rotulo: 'Dashboard',
      Icone: InsightsRoundedIcon,
      externo: true,
    };
    const gestao = secoes.find((s) => s.chave === 'gestao');
    if (gestao) gestao.itens = [item, ...gestao.itens];
    else secoes.push({ chave: 'gestao', titulo: 'Gestão', itens: [item] });
  }
  return (
    <List
      component="nav"
      aria-label="Seções do painel"
      disablePadding
      sx={{ py: 1 }}
    >
      {secoes.map((secao) => {
        // Seção sem título não tem cabeçalho; recolhido, o título vira só a divisória.
        const cabecalho = !secao.titulo ? null : recolhido ? (
          <Divider sx={{ my: 1 }} />
        ) : (
          // Sem sticky: com o fundo transparente, o rótulo grudado no topo ficava por cima
          // dos itens ao rolar o menu.
          <ListSubheader
            component="div"
            disableSticky
            sx={{
              px: 2.5,
              mt: 2,
              mb: 0.5,
              bgcolor: 'transparent',
              color: 'text.secondary',
              fontSize: '0.8125rem',
              fontWeight: 600,
              lineHeight: '24px',
            }}
          >
            {secao.titulo}
          </ListSubheader>
        );
        return (
          <div key={secao.chave}>
            {cabecalho}
            {secao.itens.map(({ href, rotulo, Icone, externo }) => {
              const selecionado =
                atual !== null &&
                (atual === href || atual.startsWith(`${href}/`));
              const selo = selos[href] ?? 0;
              return (
                <ListItem
                  key={href}
                  disablePadding
                  sx={{ display: 'block', mb: 0.5 }}
                >
                  <Tooltip title={recolhido ? rotulo : ''} placement="right">
                    <ListItemButton
                      component={externo ? 'a' : Link}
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
                        <Badge
                          badgeContent={selo}
                          color="primary"
                          max={99}
                          // O número vai no nome do item, abaixo.
                          slotProps={{ badge: { 'aria-hidden': true } }}
                        >
                          <Icone />
                        </Badge>
                      </ListItemIcon>
                      {!recolhido && (
                        <ListItemText
                          primary={rotulo}
                          // Título longo quebra, nunca trunca. O `whiteSpace` é obrigatório: o
                          // trilho põe `nowrap` no root, pela animação, e ele herda até aqui.
                          // 0,9375rem: nenhum item muda de número de linhas ao ganhar o peso
                          // do ativo.
                          slotProps={{
                            primary: {
                              sx: {
                                whiteSpace: 'normal',
                                lineHeight: 1.3,
                                fontSize: '0.9375rem',
                              },
                            },
                          }}
                        />
                      )}
                      {selo > 0 && (
                        <Box component="span" sx={VISUALMENTE_OCULTO}>
                          {`, ${selo} ${DO_SELO[href] ?? ''}`}
                        </Box>
                      )}
                    </ListItemButton>
                  </Tooltip>
                </ListItem>
              );
            })}
          </div>
        );
      })}
    </List>
  );
}

type PropsComAreas = PropsItens & {
  areas: Promise<readonly string[]>;
  dashboard: Promise<string | null>;
  selos: Promise<Selos>;
  fonteDosSelos: string;
};

/** O que chega pelo site não passa pelo painel: nada atualizaria o número sozinho. */
const INTERVALO_DOS_SELOS = 60_000;

/**
 * Os selos vêm do servidor com a página e, depois, de minuto em minuto e ao voltar para a aba.
 * Uma decisão no painel chama `refresh()`, que traz os do servidor de novo.
 */
function useSelosAoVivo(doServidor: Selos, fonte: string): Selos {
  const [selos, setSelos] = useState(doServidor);
  const [vistos, setVistos] = useState(doServidor);
  if (doServidor !== vistos) {
    setVistos(doServidor);
    setSelos(doServidor);
  }
  useEffect(() => {
    const buscar = async () => {
      if (document.visibilityState !== 'visible') return;
      try {
        const r = await fetch(fonte, { cache: 'no-store' });
        // Sessão vencida redireciona para a entrada, que não é JSON: fica o número que havia.
        if (r.ok && r.headers.get('content-type')?.includes('json'))
          setSelos((await r.json()) as Selos);
      } catch {
        // Sem rede: fica o número que havia até a próxima tentativa.
      }
    };
    const intervalo = setInterval(buscar, INTERVALO_DOS_SELOS);
    document.addEventListener('visibilitychange', buscar);
    return () => {
      clearInterval(intervalo);
      document.removeEventListener('visibilitychange', buscar);
    };
  }, [fonte]);
  return selos;
}

function ItensComRota({
  areas,
  dashboard,
  selos,
  fonteDosSelos,
  ...props
}: PropsComAreas) {
  return (
    <ItensMenu
      {...props}
      atual={usePathname()}
      areas={use(areas)}
      dashboard={use(dashboard)}
      selos={useSelosAoVivo(use(selos), fonteDosSelos)}
    />
  );
}

// Rota e perfil só existem na requisição: sem o Suspense, a moldura não pré-renderiza. Até o
// perfil chegar, o menu fica vazio; mostrar tudo seria oferecer o que a API vai recusar.
/**
 * Enquanto perfil e rota chegam: o lugar de dois itens, na altura e no recuo deles, em vez de
 * um menu vazio que depois "pula".
 */
function ItensCarregando({ recolhido = false }: { recolhido?: boolean }) {
  return (
    <List aria-hidden disablePadding sx={{ py: 1 }}>
      {[0, 1].map((i) => (
        <ListItem
          key={i}
          sx={{
            minHeight: 44,
            mb: 0.5,
            px: 2.5,
            gap: 2,
            justifyContent: recolhido ? 'center' : 'flex-start',
          }}
        >
          <Skeleton variant="circular" width={24} height={24} />
          {!recolhido && <Skeleton variant="text" width="60%" />}
        </ListItem>
      ))}
    </List>
  );
}

function ItensDoMenu(props: PropsComAreas) {
  return (
    <Suspense fallback={<ItensCarregando recolhido={props.recolhido} />}>
      <ItensComRota {...props} />
    </Suspense>
  );
}

/** O assistente de consulta, no pé do menu: sempre no mesmo lugar, com nome, em toda tela. */
function ItemAjuda({
  recolhido = false,
  aoAbrir,
}: {
  recolhido?: boolean;
  aoAbrir?: () => void;
}) {
  const ajuda = useAjuda();
  if (!ajuda) return null;
  const rotulo = 'Assistente de consulta';
  return (
    <Box sx={{ mt: 'auto' }}>
      <Divider />
      <List disablePadding sx={{ py: 1 }}>
        <ListItem disablePadding sx={{ display: 'block' }}>
          <Tooltip title={recolhido ? rotulo : ''} placement="right">
            <ListItemButton
              selected={ajuda.aberto}
              aria-expanded={ajuda.aberto}
              aria-controls={ajuda.idPainel}
              aria-label={recolhido ? rotulo : undefined}
              onClick={(e) => {
                if (ajuda.aberto) return ajuda.fechar();
                aoAbrir?.();
                ajuda.abrir(e.currentTarget);
              }}
              sx={{
                minHeight: 52,
                px: 2.5,
                color: 'text.secondary',
                justifyContent: recolhido ? 'center' : 'flex-start',
                '&.Mui-selected': { color: 'primary.main' },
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
                <QuestionAnswerRoundedIcon />
              </ListItemIcon>
              {!recolhido && (
                <ListItemText
                  primary={rotulo}
                  secondary="Dúvidas sobre regras e serviços"
                  slotProps={{
                    primary: {
                      sx: {
                        whiteSpace: 'normal',
                        lineHeight: 1.3,
                        fontSize: '0.9375rem',
                      },
                    },
                    secondary: {
                      sx: { whiteSpace: 'normal', fontSize: '0.75rem' },
                    },
                  }}
                />
              )}
            </ListItemButton>
          </Tooltip>
        </ListItem>
      </List>
    </Box>
  );
}

export function Menu({
  abertoNoDesktop,
  aoRecolher,
  abertoNoCelular,
  aoFecharNoCelular,
  areas,
  dashboard,
  selos,
  fonteDosSelos,
}: {
  abertoNoDesktop: boolean;
  aoRecolher: () => void;
  abertoNoCelular: boolean;
  aoFecharNoCelular: () => void;
  /** As rotas que o perfil abre; o menu só mostra estas. */
  areas: Promise<readonly string[]>;
  /** O endereço do dashboard, se o perfil o abre. */
  dashboard: Promise<string | null>;
  selos: Promise<Selos>;
  /** Onde buscar os selos de novo, sem recarregar a página. */
  fonteDosSelos: string;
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
            backgroundColor: 'background.paper',
          },
        }}
      >
        {/* A barra do topo fica por cima da gaveta no celular: a marca aqui não apareceria. */}
        <Toolbar />
        <Divider />
        <ItensDoMenu
          aoNavegar={aoFecharNoCelular}
          areas={areas}
          dashboard={dashboard}
          selos={selos}
          fonteDosSelos={fonteDosSelos}
        />
        <ItemAjuda aoAbrir={aoFecharNoCelular} />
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
          {/* Recolhido, o trilho não tem largura para a marca. */}
          {abertoNoDesktop && <MarcaPainel altura={36} preload />}
          <IconButton
            onClick={aoRecolher}
            aria-label="Recolher navegação"
            sx={{ color: 'text.secondary' }}
          >
            <ChevronLeftRoundedIcon />
          </IconButton>
        </Toolbar>
        <Divider />
        <ItensDoMenu
          recolhido={!abertoNoDesktop}
          areas={areas}
          dashboard={dashboard}
          selos={selos}
          fonteDosSelos={fonteDosSelos}
        />
        <ItemAjuda recolhido={!abertoNoDesktop} />
      </TrilhoMenu>
    </>
  );
}
