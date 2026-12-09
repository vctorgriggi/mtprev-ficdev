import { type DataGridProps, gridClasses } from '@mui/x-data-grid';
import { ptBR } from '@mui/x-data-grid/locales';

import { ANEL_NA_MARCA, FOCO_NA_MARCA } from './tema';

/** Larguras por TIPO de coluna; as telas fazem spread em vez de escolher número. */
export const COLUNAS = {
  nome: { flex: 1, minWidth: 180 },
  codigo: { width: 170 },
  tipo: { width: 130 },
  situacao: { width: 200 },
  dataHora: { width: 150 },
} as const;

/** Os padrões de toda tabela do painel: cabeçalho na cor de marca, sem menu de coluna, em pt-BR. */
export const GRADE_PADRAO = {
  disableRowSelectionOnClick: true,
  disableColumnMenu: true,
  rowHeight: 56,
  localeText: ptBR.components.MuiDataGrid.defaultProps.localeText,
  sx: {
    // O contorno do clique some; fica só para quem navega pelo teclado.
    [`& .${gridClasses.cell}:focus, & .${gridClasses.cell}:focus-within, & .${gridClasses.columnHeader}:focus, & .${gridClasses.columnHeader}:focus-within`]:
      { outline: 'none' },
    [`& .${gridClasses.cell}:focus-visible`]: {
      outline: '2px solid',
      outlineColor: 'primary.main',
      outlineOffset: '-2px',
    },
    [`& .${gridClasses.columnHeader}:focus-visible`]: {
      ...ANEL_NA_MARCA,
      outlineOffset: '-3px',
    },
    [`& .${gridClasses.columnHeader}`]: {
      backgroundColor: 'marca.main',
      color: 'marca.contrastText',
    },
    [`& .${gridClasses.columnHeaderTitle}`]: { fontWeight: 600 },
    [`& .${gridClasses.columnSeparator}`]: {
      color: 'rgba(255, 255, 255, 0.24)',
    },
    // O separador da última coluna passa da borda e cria rolagem lateral quando as colunas
    // ocupam a largura exata da tabela.
    [`& .${gridClasses['columnHeader--last']} .${gridClasses.columnSeparator}`]:
      {
        display: 'none',
      },
    [`& .${gridClasses.columnHeader} .MuiSvgIcon-root`]: {
      color: 'rgba(255, 255, 255, 0.85)',
    },
    [`& .${gridClasses.columnHeader} .MuiIconButton-root`]: {
      backgroundColor: 'transparent',
      '&:hover': { backgroundColor: 'rgba(255, 255, 255, 0.12)' },
      ...FOCO_NA_MARCA,
    },
  },
} satisfies Partial<DataGridProps>;
