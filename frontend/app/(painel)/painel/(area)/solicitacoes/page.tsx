import Skeleton from '@mui/material/Skeleton';
import Stack from '@mui/material/Stack';
import type { Metadata } from 'next';
import { redirect } from 'next/navigation';
import { Suspense } from 'react';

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
          <Stack spacing={3}>
            <Skeleton variant="rounded" height={48} />
            <Skeleton variant="rounded" height={160} />
            <Skeleton variant="rounded" height={420} />
          </Stack>
        }
      >
        <Fila searchParams={props.searchParams} />
      </Suspense>
    </Stack>
  );
}
