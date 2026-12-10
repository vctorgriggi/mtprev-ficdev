'use client';

import MenuItem from '@mui/material/MenuItem';
import Stack from '@mui/material/Stack';
import type { GridColDef } from '@mui/x-data-grid';
import { useRouter } from 'next/navigation';
import { useTransition } from 'react';

import { dataHora } from '@/core/lib/formatos';
import { avisarNavegacao } from '@/core/navegacao/barra-progresso';
import {
  CartaoFiltros,
  FiltroSelect,
  useFiltros,
} from '@/core/painel/cartao-filtros';
import {
  CelulaData,
  CelulaEmpilhada,
  CelulaSecundaria,
  CelulaSituacao,
} from '@/core/painel/celulas';
import { COLUNAS } from '@/core/painel/grade';
import { colunaVer, TabelaLista } from '@/core/painel/tabela-lista';
import { recorte } from '@/features/relatorios/apresentacao';
import { type FiltroRelatorios, urlDaLista } from '@/features/relatorios/lista';
import {
  type ResumoRelatorio,
  ROTULO_SITUACAO,
  type SituacaoRelatorio,
  SITUACOES_DO_RELATORIO,
  TOM_SITUACAO,
} from '@/features/relatorios/tipos';

const TODAS = '';

const href = (r: ResumoRelatorio) => `/painel/relatorios/${r.id}`;

const situacao = (r: ResumoRelatorio) => ({
  rotulo: ROTULO_SITUACAO[r.situacao],
  tom: TOM_SITUACAO[r.situacao],
});

const COLUNAS_RELATORIOS: GridColDef<ResumoRelatorio>[] = [
  {
    field: 'recorte',
    headerName: 'Relatório',
    ...COLUNAS.nome,
    renderCell: ({ row }) => (
      <CelulaEmpilhada
        principal={`Relatório nº ${row.id}`}
        apoio={recorte(row.filtros)}
      />
    ),
  },
  {
    field: 'situacao',
    headerName: 'Situação',
    ...COLUNAS.situacao,
    renderCell: ({ row }) => <CelulaSituacao {...situacao(row)} />,
  },
  {
    field: 'versaoAtual',
    headerName: 'Versão',
    ...COLUNAS.data,
    renderCell: ({ row }) => (
      <CelulaSecundaria valor={String(row.versaoAtual)} />
    ),
  },
  {
    field: 'atualizadoEm',
    headerName: 'Atualizado em',
    ...COLUNAS.dataHora,
    renderCell: ({ row }) => <CelulaData valor={dataHora(row.atualizadoEm)} />,
  },
  colunaVer(href),
];

export function TabelaRelatorios({
  filtro,
  itens,
  total,
  comFiltro,
}: {
  filtro: FiltroRelatorios;
  /** Só a página pedida, já filtrada no servidor. */
  itens: ResumoRelatorio[];
  total: number;
  /** O gestor vê só os aprovados: filtrar por situação não lhe diz nada. */
  comFiltro: boolean;
}) {
  const router = useRouter();
  const [atualizando, iniciar] = useTransition();
  const ir = (destino: FiltroRelatorios) => {
    avisarNavegacao();
    iniciar(() => router.push(urlDaLista(destino), { scroll: false }));
  };
  const filtros = useFiltros(
    { situacao: filtro.situacao as string },
    { situacao: '' },
    (c) =>
      ir({
        ...filtro,
        pagina: 1,
        situacao: c.situacao as SituacaoRelatorio | '',
      }),
  );

  return (
    <Stack spacing={2}>
      {comFiltro && (
        <CartaoFiltros
          {...filtros.barra}
          busca={
            <FiltroSelect
              id="filtro-situacao"
              rotulo="Situação"
              valor={filtros.rascunho.situacao}
              aoMudar={filtros.definir('situacao')}
            >
              <MenuItem value={TODAS}>Todas as situações</MenuItem>
              {SITUACOES_DO_RELATORIO.map((s) => (
                <MenuItem key={s} value={s}>
                  {ROTULO_SITUACAO[s]}
                </MenuItem>
              ))}
            </FiltroSelect>
          }
        />
      )}
      <TabelaLista
        rotulo="Relatórios gerenciais"
        linhas={itens}
        idDaLinha={(r) => String(r.id)}
        href={href}
        colunas={COLUNAS_RELATORIOS}
        vazio={
          filtro.situacao
            ? 'Nenhum relatório nesta situação.'
            : comFiltro
              ? 'Nenhum relatório gerado ainda. Gere o primeiro em “Gerar relatório”.'
              : 'Nenhum relatório aprovado ainda.'
        }
        movel={{
          titulo: (r) => `Relatório nº ${r.id}`,
          apoio: (r) => recorte(r.filtros),
          situacao,
        }}
        paginacao={{
          pagina: filtro.pagina,
          porPagina: filtro.porPagina,
          total,
          aoMudar: (p, porPagina) => ir({ ...filtro, pagina: p, porPagina }),
        }}
        atualizando={atualizando}
      />
    </Stack>
  );
}
