'use client';

import ChevronRightRoundedIcon from '@mui/icons-material/ChevronRightRounded';
import VisibilityRoundedIcon from '@mui/icons-material/VisibilityRounded';
import Box from '@mui/material/Box';
import IconButton from '@mui/material/IconButton';
import List from '@mui/material/List';
import ListItem from '@mui/material/ListItem';
import ListItemButton from '@mui/material/ListItemButton';
import Pagination from '@mui/material/Pagination';
import Paper from '@mui/material/Paper';
import Stack from '@mui/material/Stack';
import { useTheme } from '@mui/material/styles';
import Tooltip from '@mui/material/Tooltip';
import Typography from '@mui/material/Typography';
import useMediaQuery from '@mui/material/useMediaQuery';
import {
  DataGrid,
  type GridColDef,
  type GridValidRowModel,
} from '@mui/x-data-grid';
import NextLink from 'next/link';
import { useRouter } from 'next/navigation';
import { type ReactNode, useMemo } from 'react';

import { numero } from '@/core/lib/formatos';
import type { Tom } from '@/core/lib/tipos';
import { avisarNavegacao } from '@/core/navegacao/barra-progresso';

import { ChipSituacao } from './celulas';
import { COLUNAS, GRADE_PADRAO } from './grade';
import { POR_PAGINA } from './paginacao';

/**
 * Como cada linha aparece no celular: título, apoio, situação. Com `href`, a linha inteira abre a
 * ficha; sem ele, `acao` fica à direita (o menu da linha).
 */
interface LinhaMovel<T> {
  titulo: (linha: T) => string;
  apoio?: (linha: T) => string | null | undefined;
  situacao?: (linha: T) => { rotulo: string; tom: Tom };
  acao?: (linha: T) => ReactNode;
}

/** A página que a lista mostra; `pagina` começa em 1, como na URL e na API. */
interface Paginacao {
  pagina: number;
  porPagina: number;
  total: number;
  aoMudar: (pagina: number, porPagina: number) => void;
}

function Vazio({ texto }: { texto: string }) {
  return (
    <Stack sx={{ alignItems: 'center', justifyContent: 'center', py: 6 }}>
      <Typography variant="body2" color="text.secondary">
        {texto}
      </Typography>
    </Stack>
  );
}

/** A coluna "Ações" com "Ver": o caminho de teclado até a ficha, além do clique na linha. */
export function colunaVer<T extends GridValidRowModel>(
  href: (linha: T) => string,
): GridColDef<T> {
  return {
    field: 'acoes',
    headerName: 'Ações',
    ...COLUNAS.acoes(1),
    renderCell: ({ row }) => (
      <Box
        sx={{
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          height: '100%',
        }}
      >
        <Tooltip title="Ver">
          <IconButton
            size="small"
            aria-label="Ver"
            component={NextLink}
            href={href(row)}
            onClick={(e) => e.stopPropagation()}
          >
            <VisibilityRoundedIcon fontSize="small" />
          </IconButton>
        </Tooltip>
      </Box>
    ),
  };
}

/**
 * A tabela de toda lista do painel: mesma altura de linha, mesmas larguras por tipo de coluna; com
 * `href`, a linha inteira abre a ficha. No celular vira lista: título, apoio e situação. Quem usa
 * entrega a página já recortada, venha ela da API ou da lista inteira; a ordem é a de quem
 * entrega, e ordenar pelo título ordenaria só a página.
 */
export function TabelaLista<T extends GridValidRowModel>({
  rotulo,
  linhas,
  idDaLinha,
  href,
  colunas,
  vazio,
  movel,
  paginacao,
  atualizando = false,
}: {
  /** Nome acessível da tabela. */
  rotulo: string;
  linhas: readonly T[];
  idDaLinha: (linha: T) => string;
  /** A ficha da linha; sem ficha, as ações ficam numa coluna (e em `movel.acao`). */
  href?: (linha: T) => string;
  colunas: GridColDef<T>[];
  vazio: string;
  movel: LinhaMovel<T>;
  paginacao: Paginacao;
  /** A próxima página está a caminho: barra no topo da tabela, sem apagar as linhas. */
  atualizando?: boolean;
}) {
  const theme = useTheme();
  const router = useRouter();
  const celular = useMediaQuery(theme.breakpoints.down('md'));
  const SemLinhas = useMemo(
    () =>
      function SemLinhas() {
        return <Vazio texto={vazio} />;
      },
    [vazio],
  );
  const { pagina, porPagina, total, aoMudar } = paginacao;

  if (celular) {
    const paginas = Math.max(1, Math.ceil(total / porPagina));
    const inicio = (pagina - 1) * porPagina;
    return (
      <Paper variant="outlined" sx={{ overflow: 'hidden' }}>
        {total === 0 ? (
          <Vazio texto={vazio} />
        ) : (
          <List disablePadding aria-label={rotulo}>
            {linhas.map((linha, i) => {
              const situacao = movel.situacao?.(linha);
              const apoio = movel.apoio?.(linha);
              const conteudo = (
                <Box sx={{ minWidth: 0, flex: 1 }}>
                  <Typography variant="body2" sx={{ fontWeight: 500 }}>
                    {movel.titulo(linha)}
                  </Typography>
                  {apoio && (
                    <Typography variant="body2" color="text.secondary">
                      {apoio}
                    </Typography>
                  )}
                  {situacao && <ChipSituacao {...situacao} sx={{ mt: 0.75 }} />}
                </Box>
              );
              return (
                <ListItem
                  key={idDaLinha(linha)}
                  disablePadding={Boolean(href)}
                  divider={i < linhas.length - 1}
                  secondaryAction={href ? undefined : movel.acao?.(linha)}
                  sx={href ? undefined : { py: 1.5 }}
                >
                  {href ? (
                    <ListItemButton
                      component={NextLink}
                      href={href(linha)}
                      sx={{ gap: 2, py: 1.5 }}
                    >
                      {conteudo}
                      <ChevronRightRoundedIcon color="action" aria-hidden />
                    </ListItemButton>
                  ) : (
                    conteudo
                  )}
                </ListItem>
              );
            })}
          </List>
        )}
        {total > 0 && (
          <Stack
            direction="row"
            sx={{
              px: 2,
              py: 1,
              borderTop: '1px solid',
              borderColor: 'divider',
              alignItems: 'center',
              justifyContent: 'space-between',
              flexWrap: 'wrap',
              gap: 1,
            }}
          >
            <Typography variant="body2" color="text.secondary">
              {numero(inicio + 1)}–{numero(Math.min(inicio + porPagina, total))}{' '}
              de {numero(total)}
            </Typography>
            {paginas > 1 && (
              <Pagination
                size="small"
                count={paginas}
                page={pagina}
                onChange={(_e, p) => aoMudar(p, porPagina)}
              />
            )}
          </Stack>
        )}
      </Paper>
    );
  }

  return (
    <DataGrid
      {...GRADE_PADRAO}
      aria-label={rotulo}
      rows={linhas}
      getRowId={idDaLinha}
      columns={colunas}
      autoHeight
      loading={atualizando}
      slots={{ noRowsOverlay: SemLinhas }}
      slotProps={{ loadingOverlay: { variant: 'linear-progress' } }}
      onRowClick={
        href &&
        (({ row }) => {
          avisarNavegacao();
          router.push(href(row));
        })
      }
      sx={
        href
          ? { ...GRADE_PADRAO.sx, '& .MuiDataGrid-row': { cursor: 'pointer' } }
          : GRADE_PADRAO.sx
      }
      paginationMode="server"
      rowCount={total}
      paginationModel={{ page: pagina - 1, pageSize: porPagina }}
      onPaginationModelChange={({ page, pageSize }) =>
        // Trocar o tamanho da página volta ao começo.
        aoMudar(pageSize === porPagina ? page + 1 : 1, pageSize)
      }
      pageSizeOptions={[...POR_PAGINA]}
      disableColumnSorting
    />
  );
}
