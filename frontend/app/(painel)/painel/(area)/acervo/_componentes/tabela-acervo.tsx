'use client';

import MenuItem from '@mui/material/MenuItem';
import Stack from '@mui/material/Stack';
import type { GridColDef } from '@mui/x-data-grid';
import { useRouter } from 'next/navigation';
import { useTransition } from 'react';

import { dataHora, numero, plural } from '@/core/lib/formatos';
import { avisarNavegacao } from '@/core/navegacao/barra-progresso';
import {
  CartaoFiltros,
  FiltroSelect,
  FiltroTexto,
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
import { type FiltroAcervo, urlDaLista } from '@/features/acervo/lista';
import {
  type DocumentoNoAcervo,
  type Estado,
  estadoDe,
  ESTADOS,
  ROTULO_ESTADO,
  TOM_ESTADO,
} from '@/features/acervo/tipos';

const TODOS = '';

const href = (d: DocumentoNoAcervo) =>
  `/painel/acervo/${d.documento.identificador}`;

const situacao = (d: DocumentoNoAcervo) => {
  const e = estadoDe(d.estado);
  return { rotulo: ROTULO_ESTADO[e], tom: TOM_ESTADO[e] };
};

const COLUNAS_ACERVO: GridColDef<DocumentoNoAcervo>[] = [
  {
    field: 'documento',
    headerName: 'Documento',
    ...COLUNAS.nome,
    renderCell: ({ row }) => (
      <CelulaEmpilhada
        principal={row.documento.titulo}
        apoio={`${row.documento.identificador} · ${row.documento.tipo}`}
      />
    ),
  },
  {
    field: 'estado',
    headerName: 'Estado',
    ...COLUNAS.situacao,
    renderCell: ({ row }) => <CelulaSituacao {...situacao(row)} />,
  },
  {
    field: 'trechos',
    headerName: 'Trechos',
    ...COLUNAS.data,
    renderCell: ({ row }) => (
      <CelulaSecundaria valor={numero(row.estado.trechos)} />
    ),
  },
  {
    field: 'indexadoEm',
    headerName: 'Indexado em',
    ...COLUNAS.dataHora,
    renderCell: ({ row }) => (
      <CelulaData valor={dataHora(row.estado.indexadoEm)} />
    ),
  },
  colunaVer(href),
];

export function TabelaAcervo({
  filtro,
  itens,
  total,
}: {
  filtro: FiltroAcervo;
  /** Só a página pedida, já filtrada no servidor. */
  itens: DocumentoNoAcervo[];
  /** Quantos passam no filtro, em todas as páginas. */
  total: number;
}) {
  const router = useRouter();
  const [atualizando, iniciar] = useTransition();
  const ir = (destino: FiltroAcervo) => {
    avisarNavegacao();
    iniciar(() => router.push(urlDaLista(destino), { scroll: false }));
  };
  const filtros = useFiltros(
    { busca: filtro.busca, estado: filtro.estado as string },
    { busca: '', estado: '' },
    (c) =>
      ir({
        ...filtro,
        pagina: 1,
        busca: c.busca.trim(),
        estado: c.estado as Estado | '',
      }),
  );
  const filtrado = Boolean(filtro.busca || filtro.estado);

  return (
    <Stack spacing={2}>
      <CartaoFiltros
        {...filtros.barra}
        busca={
          <FiltroTexto
            id="filtro-busca"
            rotulo="Buscar por título ou identificador"
            exemplo="Ex.: pensão ou DOC-12…"
            valor={filtros.rascunho.busca}
            aoMudar={filtros.definir('busca')}
            maximo={80}
          />
        }
      >
        <FiltroSelect
          id="filtro-estado"
          rotulo="Estado"
          valor={filtros.rascunho.estado}
          aoMudar={filtros.definir('estado')}
        >
          <MenuItem value={TODOS}>Todos os estados</MenuItem>
          {ESTADOS.map((e) => (
            <MenuItem key={e} value={e}>
              {ROTULO_ESTADO[e]}
            </MenuItem>
          ))}
        </FiltroSelect>
      </CartaoFiltros>
      <TabelaLista
        rotulo="Documentos do acervo"
        linhas={itens}
        idDaLinha={(d) => d.documento.identificador}
        href={href}
        colunas={COLUNAS_ACERVO}
        vazio={
          filtrado
            ? 'Nenhum documento com esses filtros.'
            : 'O manifesto do acervo está vazio.'
        }
        movel={{
          titulo: (d) => d.documento.titulo,
          apoio: (d) =>
            `${d.documento.identificador} · ${plural(d.estado.trechos, 'trecho', 'trechos')}`,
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
