'use client';

import MenuRoundedIcon from '@mui/icons-material/MenuRounded';
import OpenInNewRoundedIcon from '@mui/icons-material/OpenInNewRounded';
import QuestionAnswerRoundedIcon from '@mui/icons-material/QuestionAnswerRounded';
import MuiAppBar from '@mui/material/AppBar';
import Box from '@mui/material/Box';
import Button from '@mui/material/Button';
import Container from '@mui/material/Container';
import Divider from '@mui/material/Divider';
import IconButton from '@mui/material/IconButton';
import InputBase from '@mui/material/InputBase';
import Stack from '@mui/material/Stack';
import { alpha, styled } from '@mui/material/styles';
import Toolbar from '@mui/material/Toolbar';
import Tooltip from '@mui/material/Tooltip';
import Typography from '@mui/material/Typography';
import {
  type MouseEvent,
  type ReactNode,
  useId,
  useMemo,
  useRef,
  useState,
  ViewTransition,
} from 'react';

import { type Ajuda, ContextoAjuda, type Receptor } from './ajuda';
import { LARGURA_MENU, Menu, type Selos } from './menu';
import { RodapeDaPagina } from './rodape-da-pagina';
import { SeletorTema } from './seletor-tema';
import { ANEL_NA_MARCA, FOCO_NA_MARCA } from './tema';

// A barra é o petróleo da marca, o mesmo do cabeçalho das tabelas, nos dois temas; a logo colorida
// fica no menu, sobre a superfície. `enableColorOnDark` impede o MUI de trocá-la pelo cinza do escuro.
const Barra = styled(MuiAppBar, { shouldForwardProp: (p) => p !== 'open' })<{
  open?: boolean;
}>(({ theme, open }) => ({
  zIndex: theme.zIndex.drawer + 1,
  backgroundColor: theme.vars.palette.marca.main,
  color: theme.vars.palette.marca.contrastText,
  backgroundImage: 'none',
  borderBottom: `1px solid ${alpha('#fff', 0.12)}`,
  '& .MuiIconButton-root, & .MuiButton-text': {
    color: 'inherit',
    '&:hover': { backgroundColor: alpha('#fff', 0.12) },
  },
  // O anel de foco padrão some sobre o petróleo.
  '& .MuiButtonBase-root, & a': FOCO_NA_MARCA,
  // A barra acompanha o trilho do menu, na mesma curva e no mesmo tempo.
  transition: theme.transitions.create(['width', 'margin'], {
    easing: theme.transitions.easing.sharp,
    duration: theme.transitions.duration.leavingScreen,
  }),
  [theme.breakpoints.up('md')]: {
    ...(open && {
      marginLeft: LARGURA_MENU,
      width: `calc(100% - ${LARGURA_MENU}px)`,
      transition: theme.transitions.create(['width', 'margin'], {
        easing: theme.transitions.easing.sharp,
        duration: theme.transitions.duration.enteringScreen,
      }),
    }),
  },
}));

/** O site em nova aba; o nome acessível diz que abre em nova aba. */
const SITE = {
  href: '/',
  target: '_blank',
  rel: 'noopener noreferrer',
  'aria-label': 'Ver o site do MTPrev (abre em nova aba)',
} as const;

/** "Ver o site" com texto; no celular, só o ícone, com a dica. */
function VerOSite() {
  return (
    <>
      <Button
        component="a"
        {...SITE}
        size="small"
        endIcon={<OpenInNewRoundedIcon fontSize="small" />}
        sx={{
          display: { xs: 'none', sm: 'inline-flex' },
          textTransform: 'none',
          fontWeight: 500,
        }}
      >
        Ver o site
      </Button>
      <Tooltip title="Ver o site (abre em nova aba)">
        <IconButton
          component="a"
          {...SITE}
          size="small"
          sx={{ display: { xs: 'inline-flex', sm: 'none' } }}
        >
          <OpenInNewRoundedIcon fontSize="small" />
        </IconButton>
      </Tooltip>
    </>
  );
}

const ROTULO_AJUDA = 'Assistente de consulta';

/**
 * A pergunta ao assistente direto da barra, com cara de busca: é o que se espera ali, e a
 * pergunta já sai escrita. Enter vazio só abre a conversa.
 */
function CampoPergunta({ ajuda }: { ajuda: Ajuda }) {
  const [texto, setTexto] = useState('');
  const campo = useRef<HTMLInputElement>(null);
  return (
    <Box
      component="form"
      onSubmit={(e) => {
        e.preventDefault();
        if (!campo.current) return;
        const limpo = texto.trim();
        if (limpo) ajuda.perguntar(campo.current, limpo);
        else ajuda.abrir(campo.current);
        setTexto('');
      }}
      sx={{
        display: { xs: 'none', lg: 'flex' },
        alignItems: 'center',
        gap: 1,
        flex: '0 1 460px',
        minWidth: 0,
        height: 40,
        px: 1.5,
        borderRadius: 1,
        bgcolor: alpha('#fff', 0.12),
        transition: 'background-color 120ms',
        '&:hover': { bgcolor: alpha('#fff', 0.18) },
        '&:focus-within': { bgcolor: alpha('#fff', 0.2), ...ANEL_NA_MARCA },
      }}
    >
      <QuestionAnswerRoundedIcon fontSize="small" sx={{ opacity: 0.8 }} />
      <InputBase
        inputRef={campo}
        value={texto}
        onChange={(e) => setTexto(e.target.value)}
        placeholder="Pergunte ao assistente sobre regras e procedimentos"
        inputProps={{
          'aria-label': `Pergunta ao ${ROTULO_AJUDA.toLowerCase()}`,
          'aria-controls': ajuda.idPainel,
        }}
        sx={{
          flex: 1,
          color: 'inherit',
          fontSize: '0.9375rem',
          '& input::placeholder': { color: 'inherit', opacity: 0.75 },
        }}
      />
    </Box>
  );
}

/** Onde a barra não tem largura para o campo: abre a conversa pelo ícone. */
function BotaoAjuda({ ajuda }: { ajuda: Ajuda }) {
  return (
    <Tooltip title={ROTULO_AJUDA}>
      <IconButton
        aria-label={ROTULO_AJUDA}
        aria-expanded={ajuda.aberto}
        aria-controls={ajuda.idPainel}
        onClick={(e: MouseEvent<HTMLElement>) =>
          ajuda.aberto ? ajuda.fechar() : ajuda.abrir(e.currentTarget)
        }
        size="small"
        sx={{ display: { lg: 'none' } }}
      >
        <QuestionAnswerRoundedIcon fontSize="small" />
      </IconButton>
    </Tooltip>
  );
}

export function MolduraPainel({
  children,
  usuario,
  ajuda,
  areas,
  dashboard,
  selos,
  fonteDosSelos,
}: {
  children: ReactNode;
  /** Quem está logado; vem do servidor, que é quem lê a sessão. */
  usuario?: ReactNode;
  /**
   * O assistente de consulta, numa coluna à direita do conteúdo, que se estreita: solto por cima,
   * cobriria a tabela e as ações do rodapé.
   */
  ajuda?: ReactNode;
  /** As rotas do menu para o perfil de quem está logado. */
  areas: Promise<readonly string[]>;
  /** O endereço do dashboard, se o perfil o abre. */
  dashboard: Promise<string | null>;
  /** O número de cada item do menu: quantos esperam ali. */
  selos: Promise<Selos>;
  /** Onde o menu busca os selos de novo. */
  fonteDosSelos: string;
}) {
  const [abertoNoDesktop, setAbertoNoDesktop] = useState(true);
  const [abertoNoCelular, setAbertoNoCelular] = useState(false);
  const [rodape, setRodape] = useState<HTMLElement | null>(null);
  const [ajudaAberta, setAjudaAberta] = useState(false);
  const idPainel = useId();
  const gatilho = useRef<HTMLElement | null>(null);
  const receptor = useRef<Receptor | null>(null);
  const contextoAjuda = useMemo(
    () => ({
      aberto: ajudaAberta,
      abrir: (quem: HTMLElement, rascunho?: string) => {
        gatilho.current = quem;
        setAjudaAberta(true);
        if (rascunho) receptor.current?.rascunhar(rascunho);
      },
      perguntar: (quem: HTMLElement, texto: string) => {
        gatilho.current = quem;
        setAjudaAberta(true);
        receptor.current?.perguntar(texto);
      },
      registrar: (r: Receptor | null) => {
        receptor.current = r;
      },
      fechar: () => {
        setAjudaAberta(false);
        gatilho.current?.focus();
      },
      idPainel,
    }),
    [ajudaAberta, idPainel],
  );

  return (
    <ContextoAjuda value={ajuda ? contextoAjuda : null}>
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
            {/* O nome da aplicação, fixo: não é título (o h1 é o da página) nem link (a marca e
              o menu já levam ao início). */}
            <Typography
              sx={{
                fontWeight: 600,
                ml: 0.5,
                minWidth: 0,
                fontSize: { xs: '1.0625rem', sm: '1.25rem' },
                lineHeight: 1.25,
              }}
            >
              MTPrev
              <Box
                component="span"
                sx={{
                  display: { xs: 'none', sm: 'inline' },
                  fontWeight: 400,
                  opacity: 0.8,
                }}
              >
                {' · Painel de atendimento'}
              </Box>
            </Typography>
            <Box sx={{ flexGrow: 1 }} />
            {ajuda && <CampoPergunta ajuda={contextoAjuda} />}
            <Box sx={{ flexGrow: 1 }} />
            {/* À direita: o link para fora (o site) e, depois do divisor, o tema e a conta. */}
            {ajuda && <BotaoAjuda ajuda={contextoAjuda} />}
            <VerOSite />
            <Divider
              orientation="vertical"
              flexItem
              sx={{ borderColor: alpha('#fff', 0.24), my: 1.5, mx: 0.5 }}
            />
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
          dashboard={dashboard}
          selos={selos}
          fonteDosSelos={fonteDosSelos}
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
        {ajuda}
      </Box>
    </ContextoAjuda>
  );
}
