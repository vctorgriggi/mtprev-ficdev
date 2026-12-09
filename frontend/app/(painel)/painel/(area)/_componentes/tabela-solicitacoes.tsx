'use client';

import SearchRoundedIcon from '@mui/icons-material/SearchRounded';
import Box from '@mui/material/Box';
import Button from '@mui/material/Button';
import Chip from '@mui/material/Chip';
import Link from '@mui/material/Link';
import MenuItem from '@mui/material/MenuItem';
import Paper from '@mui/material/Paper';
import Stack from '@mui/material/Stack';
import TextField from '@mui/material/TextField';
import { DataGrid, type GridColDef } from '@mui/x-data-grid';
import NextLink from 'next/link';
import { useRouter } from 'next/navigation';
import { useMemo, useState } from 'react';

import { dataHora, haQuantoTempo } from '@/core/lib/formatos';
import { avisarNavegacao } from '@/core/navegacao/barra-progresso';
import { COLUNAS, GRADE_PADRAO } from '@/core/painel/grade';
import { COR_DO_TOM } from '@/core/painel/tom';
import type { NomesServico } from '@/features/servicos/tipos';
import {
  type FiltroFila,
  ordemPadrao,
  ORDENS,
  type PaginaFila,
  POR_PAGINA,
  ROTULO_ORDEM,
  urlDaFila,
} from '@/features/solicitacoes/fila';
import {
  ROTULO_CANAL,
  ROTULO_SITUACAO,
  SITUACOES,
  type SolicitacaoResumo,
  TOM_SITUACAO,
} from '@/features/solicitacoes/tipos';

/** Duas linhas na mesma célula: o dado e, abaixo, o complemento em cinza. */
function DuasLinhas({
  principal,
  abaixo,
}: {
  principal: string;
  abaixo: string;
}) {
  return (
    <Box
      sx={{
        display: 'flex',
        flexDirection: 'column',
        justifyContent: 'center',
        height: '100%',
        lineHeight: 1.35,
        minWidth: 0,
      }}
    >
      <Box
        component="span"
        title={principal}
        sx={{ overflow: 'hidden', textOverflow: 'ellipsis' }}
      >
        {principal}
      </Box>
      <Box component="span" sx={{ color: 'text.secondary' }}>
        {abaixo}
      </Box>
    </Box>
  );
}

// A ordem vem da API, da fila inteira: ordenar a página aqui mostraria uma ordem que não é a
// da fila. Por isso nenhuma coluna ordena.
const colunasCom = (
  nomes: NomesServico,
  agora: Date,
): GridColDef<SolicitacaoResumo>[] => [
  {
    field: 'protocolo',
    headerName: 'Protocolo',
    ...COLUNAS.codigo,
    sortable: false,
    renderCell: ({ row }) => (
      <Link
        component={NextLink}
        href={`/painel/solicitacoes/${row.protocolo}`}
        sx={{ fontWeight: 600 }}
      >
        {row.protocolo}
      </Link>
    ),
  },
  {
    field: 'servico',
    headerName: 'Serviço',
    ...COLUNAS.nome,
    sortable: false,
    valueGetter: (_v, row) => nomes[row.servico] ?? row.servico,
    renderCell: ({ row, value }) => (
      <DuasLinhas principal={value} abaixo={ROTULO_CANAL[row.canal]} />
    ),
  },
  {
    field: 'situacao',
    headerName: 'Situação',
    ...COLUNAS.situacao,
    sortable: false,
    renderCell: ({ row }) => (
      <Chip
        size="small"
        variant="outlined"
        color={COR_DO_TOM[TOM_SITUACAO[row.situacao]]}
        label={ROTULO_SITUACAO[row.situacao]}
      />
    ),
  },
  {
    field: 'criadaEm',
    headerName: 'Aberta',
    ...COLUNAS.dataHora,
    sortable: false,
    renderCell: ({ row }) => (
      <DuasLinhas
        principal={dataHora(row.criadaEm)}
        abaixo={haQuantoTempo(row.criadaEm, agora)}
      />
    ),
  },
  {
    field: 'atualizadaEm',
    headerName: 'Última mudança',
    ...COLUNAS.dataHora,
    sortable: false,
    valueFormatter: (v: string) => dataHora(v),
  },
];

const EM_ABERTO = 'em_aberto';
const TODAS = 'todas';

export function FiltrosDaFila({ filtro }: { filtro: FiltroFila }) {
  const router = useRouter();
  const [busca, setBusca] = useState(filtro.protocolo);
  const ir = (mudanca: Partial<FiltroFila>) => {
    avisarNavegacao();
    router.push(urlDaFila({ ...filtro, pagina: 1, ...mudanca }));
  };
  return (
    <Stack
      direction={{ xs: 'column', md: 'row' }}
      spacing={2}
      sx={{ alignItems: { md: 'center' } }}
    >
      <TextField
        select
        size="small"
        label="Situação"
        value={filtro.situacao ?? TODAS}
        onChange={(e) => {
          const valor = e.target.value;
          const situacao =
            valor === TODAS ? null : (valor as FiltroFila['situacao']);
          ir({ situacao, ordem: ordemPadrao(situacao) });
        }}
        sx={{ minWidth: 260 }}
      >
        <MenuItem value={EM_ABERTO}>
          Em aberto (todas menos respondidas)
        </MenuItem>
        <MenuItem value={TODAS}>Todas as situações</MenuItem>
        {SITUACOES.map((s) => (
          <MenuItem key={s} value={s}>
            {ROTULO_SITUACAO[s]}
          </MenuItem>
        ))}
      </TextField>
      <TextField
        select
        size="small"
        label="Ordem"
        value={filtro.ordem}
        onChange={(e) => ir({ ordem: e.target.value as FiltroFila['ordem'] })}
        sx={{ minWidth: 230 }}
      >
        {ORDENS.map((o) => (
          <MenuItem key={o} value={o}>
            {ROTULO_ORDEM[o]}
          </MenuItem>
        ))}
      </TextField>
      <Box
        component="form"
        role="search"
        onSubmit={(e) => {
          e.preventDefault();
          ir({ protocolo: busca.trim().toUpperCase() });
        }}
        sx={{ display: 'flex', gap: 1, alignItems: 'center' }}
      >
        <TextField
          size="small"
          label="Protocolo"
          placeholder="MTP-2026-000013 ou 13"
          value={busca}
          onChange={(e) => setBusca(e.target.value)}
          slotProps={{ htmlInput: { maxLength: 20 } }}
          sx={{ minWidth: 220 }}
        />
        <Button
          type="submit"
          variant="outlined"
          startIcon={<SearchRoundedIcon />}
        >
          Buscar
        </Button>
        {filtro.protocolo && (
          <Button
            onClick={() => {
              setBusca('');
              ir({ protocolo: '' });
            }}
          >
            Limpar
          </Button>
        )}
      </Box>
    </Stack>
  );
}

export function TabelaSolicitacoes({
  pagina,
  filtro,
  nomesServico,
  agora,
}: {
  pagina: PaginaFila;
  filtro: FiltroFila;
  nomesServico: NomesServico;
  /** A hora do servidor: servidor e navegador contam os mesmos dias. */
  agora: string;
}) {
  const router = useRouter();
  const colunas = useMemo(
    () => colunasCom(nomesServico, new Date(agora)),
    [nomesServico, agora],
  );
  return (
    <Paper variant="outlined">
      <DataGrid
        {...GRADE_PADRAO}
        rows={pagina.itens}
        columns={colunas}
        getRowId={(r) => r.protocolo}
        autoHeight
        paginationMode="server"
        rowCount={pagina.total}
        paginationModel={{
          page: filtro.pagina - 1,
          pageSize: filtro.porPagina,
        }}
        onPaginationModelChange={({ page, pageSize }) => {
          avisarNavegacao();
          router.push(
            urlDaFila({
              ...filtro,
              // Trocar o tamanho da página volta ao começo, como em toda tabela.
              pagina: pageSize === filtro.porPagina ? page + 1 : 1,
              porPagina: pageSize,
            }),
          );
        }}
        pageSizeOptions={[...POR_PAGINA]}
        localeText={{
          ...GRADE_PADRAO.localeText,
          noRowsLabel: filtro.protocolo
            ? `Nenhuma solicitação com "${filtro.protocolo}" no protocolo.`
            : 'Nenhuma solicitação nesta situação.',
        }}
      />
    </Paper>
  );
}
