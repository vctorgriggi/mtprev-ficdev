'use client';

import Box from '@mui/material/Box';
import Chip from '@mui/material/Chip';
import Link from '@mui/material/Link';
import MenuItem from '@mui/material/MenuItem';
import Paper from '@mui/material/Paper';
import TextField from '@mui/material/TextField';
import { DataGrid, type GridColDef } from '@mui/x-data-grid';
import NextLink from 'next/link';
import { usePathname, useRouter } from 'next/navigation';
import { useMemo } from 'react';

import { dataHora } from '@/core/lib/formatos';
import { avisarNavegacao } from '@/core/navegacao/barra-progresso';
import { COLUNAS, GRADE_PADRAO } from '@/core/painel/grade';
import { COR_DO_TOM } from '@/core/painel/tom';
import type { NomesServico } from '@/features/servicos/tipos';
import {
  ROTULO_CANAL,
  ROTULO_SITUACAO,
  SITUACOES,
  type SolicitacaoResumo,
  TOM_SITUACAO,
} from '@/features/solicitacoes/tipos';

const colunasCom = (nomes: NomesServico): GridColDef<SolicitacaoResumo>[] => [
  {
    field: 'protocolo',
    headerName: 'Protocolo',
    ...COLUNAS.codigo,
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
    valueGetter: (_v, row) => nomes[row.servico] ?? row.servico,
    // Nome longo quebra em até duas linhas, que cabem na altura da linha, em vez de cortar.
    renderCell: ({ value }) => (
      <Box sx={{ display: 'flex', alignItems: 'center', height: '100%' }}>
        <Box
          component="span"
          title={value}
          sx={{
            whiteSpace: 'normal',
            lineHeight: 1.35,
            display: '-webkit-box',
            WebkitLineClamp: 2,
            WebkitBoxOrient: 'vertical',
            overflow: 'hidden',
          }}
        >
          {value}
        </Box>
      </Box>
    ),
  },
  {
    field: 'situacao',
    headerName: 'Situação',
    ...COLUNAS.situacao,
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
    field: 'canal',
    headerName: 'Canal',
    ...COLUNAS.tipo,
    valueGetter: (_v, row) => ROTULO_CANAL[row.canal],
  },
  {
    field: 'criadaEm',
    headerName: 'Aberta em',
    ...COLUNAS.dataHora,
    valueFormatter: (v: string) => dataHora(v),
  },
  {
    field: 'atualizadaEm',
    headerName: 'Atualizada em',
    ...COLUNAS.dataHora,
    valueFormatter: (v: string) => dataHora(v),
  },
];

export function FiltroSituacao({ valor }: { valor: string }) {
  const router = useRouter();
  const caminho = usePathname();
  return (
    <TextField
      select
      size="small"
      label="Situação"
      value={valor}
      onChange={(e) => {
        avisarNavegacao();
        router.push(
          e.target.value ? `${caminho}?situacao=${e.target.value}` : caminho,
        );
      }}
      sx={{ minWidth: 260 }}
    >
      <MenuItem value="">Todas as situações</MenuItem>
      {SITUACOES.map((s) => (
        <MenuItem key={s} value={s}>
          {ROTULO_SITUACAO[s]}
        </MenuItem>
      ))}
    </TextField>
  );
}

export function TabelaSolicitacoes({
  linhas,
  nomesServico,
}: {
  linhas: SolicitacaoResumo[];
  nomesServico: NomesServico;
}) {
  const colunas = useMemo(() => colunasCom(nomesServico), [nomesServico]);
  return (
    <Paper variant="outlined">
      <DataGrid
        {...GRADE_PADRAO}
        rows={linhas}
        columns={colunas}
        getRowId={(r) => r.protocolo}
        autoHeight
        initialState={{ pagination: { paginationModel: { pageSize: 25 } } }}
        pageSizeOptions={[25, 50, 100]}
        localeText={{
          ...GRADE_PADRAO.localeText,
          noRowsLabel: 'Nenhuma solicitação nesta situação.',
        }}
      />
    </Paper>
  );
}
