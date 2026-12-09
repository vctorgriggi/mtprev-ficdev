import Skeleton from '@mui/material/Skeleton';
import Stack from '@mui/material/Stack';
import type { Metadata } from 'next';
import { redirect } from 'next/navigation';
import { Suspense } from 'react';

import { EsqueletoFiltros } from '@/core/painel/cartao-filtros';
import {
  Carregando,
  EsqueletoAbas,
  EsqueletoTabela,
} from '@/core/painel/esqueletos';
import { CabecalhoPagina, EstadoErro } from '@/core/painel/textos';
import { nomesDosServicos } from '@/features/servicos/api';
import {
  contarEmAberto,
  listarSolicitacoes,
} from '@/features/solicitacoes/api';
import { filtroDaUrl, urlDaFila } from '@/features/solicitacoes/fila';

import { FilaDeSolicitacoes } from '../_componentes/tabela-solicitacoes';

export const metadata: Metadata = { title: 'Solicitações' };

async function Fila({
  searchParams,
}: {
  searchParams: PageProps<'/painel/solicitacoes'>['searchParams'];
}) {
  const filtro = filtroDaUrl(await searchParams);
  const [r, emAberto, nomes] = await Promise.all([
    listarSolicitacoes(filtro),
    contarEmAberto(),
    nomesDosServicos(),
  ]);
  if (!r.ok) return <EstadoErro falha={r.falha} />;
  // A página pedida passou do fim (decisões tiraram itens da fila, ou o link é antigo): vai à
  // última que existe, em vez de dizer que não há nada.
  const ultima = Math.max(1, Math.ceil(r.dados.total / filtro.porPagina));
  if (filtro.pagina > ultima)
    redirect(urlDaFila({ ...filtro, pagina: ultima }));
  return (
    <FilaDeSolicitacoes
      filtro={filtro}
      pagina={r.dados}
      emAberto={emAberto.ok ? emAberto.dados : null}
      nomesServico={nomes}
      agora={new Date().toISOString()}
    />
  );
}

/** As colunas da aba "Em aberto", a que abre por padrão. */
const COLUNAS_DA_FILA = [
  { titulo: 'Solicitação', tipo: 'nome' },
  { titulo: 'Canal', tipo: 'tipo' },
  { titulo: 'Situação', tipo: 'situacao' },
  { titulo: 'Aberta em', tipo: 'dataHora' },
  { titulo: 'Ações', tipo: 'acoes' },
] as const;

export default function PaginaSolicitacoes(
  props: PageProps<'/painel/solicitacoes'>,
) {
  return (
    <Stack spacing={3}>
      <CabecalhoPagina
        titulo="Solicitações"
        descricao="Os pedidos que chegam pelo site e pelos outros canais. Nenhuma resposta vai ao solicitante sem a revisão de um analista."
      />
      <Suspense
        fallback={
          <Carregando espaco={0}>
            <EsqueletoAbas abas={2} />
            <Stack spacing={2} sx={{ pt: 3 }}>
              <Skeleton
                variant="text"
                width="70%"
                sx={{ typography: 'body2' }}
              />
              <EsqueletoFiltros filtros={2} />
              <EsqueletoTabela colunas={COLUNAS_DA_FILA} situacao />
            </Stack>
          </Carregando>
        }
      >
        <Fila searchParams={props.searchParams} />
      </Suspense>
    </Stack>
  );
}
