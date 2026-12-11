import type {
  Components,
  CssVarsThemeOptions,
  Theme,
} from '@mui/material/styles';
import { createTheme } from '@mui/material/styles';
import type {} from '@mui/material/themeCssVarsAugmentation';
import type {} from '@mui/x-data-grid/themeAugmentation';

/**
 * A cor de marca (cabeçalho das tabelas) é um token à parte do `primary`: no escuro o primary
 * clareia para virar texto legível, e a marca continua no petróleo.
 */
declare module '@mui/material/styles' {
  interface Palette {
    marca: { main: string; contrastText: string };
  }
  interface PaletteOptions {
    marca?: { main: string; contrastText: string };
  }
}

// O petróleo da logo do MTPrev e o azul claro do link escuro, os mesmos do site público.
const PETROLEO = '#004868';
const AZUL_CLARO = '#6cc6ec';

/** Contraste: #004868 sobre #f3f5f9 ≈ 9:1; #6cc6ec sobre o fundo escuro do MUI ≈ 9,7:1. */
const colorSchemes: CssVarsThemeOptions['colorSchemes'] = {
  light: {
    palette: {
      primary: { main: PETROLEO },
      // O `dark` padrão do warning dá 3,79:1 sobre branco; é a cor do texto do chip.
      warning: { main: '#ed6c02', dark: '#a84300' },
      marca: { main: PETROLEO, contrastText: '#ffffff' },
      background: { default: '#f3f5f9', paper: '#ffffff' },
    },
  },
  dark: {
    palette: {
      primary: { main: AZUL_CLARO },
      marca: { main: PETROLEO, contrastText: '#ffffff' },
      // O padrão do MUI pinta página e card com o mesmo #121212: o card só se separava pela borda.
      background: { default: '#0e1114', paper: '#171b20' },
    },
  },
};

/** Some da tela e fica para o leitor de tela. */
export const VISUALMENTE_OCULTO = {
  position: 'absolute',
  width: '1px',
  height: '1px',
  padding: 0,
  margin: '-1px',
  overflow: 'hidden',
  clip: 'rect(0 0 0 0)',
  clipPath: 'inset(50%)',
  whiteSpace: 'nowrap',
  border: 0,
} as const;

/** Anel de foco sobre o azul de marca: o anel padrão some sobre ele. */
export const ANEL_NA_MARCA = {
  outline: '2px solid #ffffff',
  outlineOffset: 2,
} as const;
export const FOCO_NA_MARCA = {
  '&:focus-visible, &.Mui-focusVisible': ANEL_NA_MARCA,
} as const;

/** Três degraus: o h1 da página, o título de grupo e o h2 de seção/card. */
export const ESCALA_TITULOS = {
  pagina: { fontSize: '1.375rem', fontWeight: 600, lineHeight: 1.3 },
  grupo: { fontSize: '1.125rem', fontWeight: 600, lineHeight: 1.35 },
  secao: { fontSize: '1rem', fontWeight: 600, lineHeight: 1.4 },
} as const;

const components: Components<Theme> = {
  MuiCssBaseline: {
    styleOverrides: {
      '@media (prefers-reduced-motion: reduce)': {
        '*, *::before, *::after, ::view-transition-group(*), ::view-transition-old(*), ::view-transition-new(*)':
          {
            animationDuration: '0.01ms !important',
            // Sem isto, o que gira para sempre (carregando) repete o quadro sem parar.
            animationIterationCount: '1 !important',
            transitionDuration: '0.01ms !important',
            scrollBehavior: 'auto !important',
          },
      },
    },
  },
  MuiButton: { styleOverrides: { root: { textTransform: 'none' } } },
  // O rótulo acima do campo (filtros, grupo de opções): o tamanho do texto de apoio, em peso
  // médio e na cor do texto, com folga até o campo. O rótulo flutuante do TextField também é um
  // FormLabel por baixo e fica como o MUI o desenha.
  MuiFormLabel: {
    styleOverrides: {
      root: ({ theme }) => ({
        '&:not(.MuiInputLabel-root)': {
          fontSize: theme.typography.body2.fontSize,
          fontWeight: 500,
          marginBottom: 4,
          color: theme.vars.palette.text.primary,
          '& .MuiFormLabel-asterisk': { color: 'inherit' },
          '&.Mui-error .MuiFormLabel-asterisk': {
            color: theme.vars.palette.error.main,
          },
        },
      }),
    },
  },
  MuiChip: {
    // Chip outlined pinta o texto com o `main`, que no claro reprova 4,5:1: usa o dark (claro) e o light (escuro).
    styleOverrides: {
      root: ({ theme }) => ({
        variants: (['success', 'info', 'warning', 'error'] as const).map(
          (cor) => ({
            props: { variant: 'outlined', color: cor },
            style: {
              color: theme.vars.palette[cor].dark,
              ...theme.applyStyles('dark', {
                color: theme.vars.palette[cor].light,
              }),
            },
          }),
        ),
      }),
    },
  },
};

export const tema = createTheme({
  cssVariables: {
    colorSchemeSelector: 'data-mui-color-scheme',
    cssVarPrefix: 'mtprev',
  },
  colorSchemes,
  typography: {
    fontFamily: 'var(--font-rawline), "Segoe UI", system-ui, sans-serif',
  },
  components,
});
