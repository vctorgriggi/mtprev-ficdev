import type {
  Components,
  CssVarsThemeOptions,
  Theme,
} from '@mui/material/styles';
import { createTheme } from '@mui/material/styles';
import type {} from '@mui/material/themeCssVarsAugmentation';
import type {} from '@mui/x-data-grid/themeAugmentation';

/**
 * A "assinatura azul" (barra do topo e cabeçalho das tabelas) é um token à parte do `primary`:
 * no escuro o primary clareia para virar texto legível, e a barra continua no azul de MT.
 */
declare module '@mui/material/styles' {
  interface Palette {
    marca: { main: string; contrastText: string };
  }
  interface PaletteOptions {
    marca?: { main: string; contrastText: string };
  }
}

// Os azuis do portal.mt.gov.br, os mesmos do site público.
const AZUL_MT = '#0048b6';
const AZUL_MT_CLARO = '#7ea9ff';

/** Contraste: #0048b6 sobre branco ≈ 8,6:1; #7ea9ff sobre o fundo escuro do MUI ≈ 8:1. */
const colorSchemes: CssVarsThemeOptions['colorSchemes'] = {
  light: {
    palette: {
      primary: { main: AZUL_MT },
      // O `dark` padrão do warning dá 3,79:1 sobre branco; é a cor do texto do chip.
      warning: { main: '#ed6c02', dark: '#a84300' },
      marca: { main: AZUL_MT, contrastText: '#ffffff' },
      background: { default: '#f3f5f9', paper: '#ffffff' },
    },
  },
  dark: {
    palette: {
      primary: { main: AZUL_MT_CLARO },
      marca: { main: AZUL_MT, contrastText: '#ffffff' },
    },
  },
};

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
        '*, *::before, *::after': {
          animationDuration: '0.01ms !important',
          transitionDuration: '0.01ms !important',
          scrollBehavior: 'auto !important',
        },
      },
    },
  },
  MuiButton: { styleOverrides: { root: { textTransform: 'none' } } },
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
