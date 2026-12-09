import Skeleton from '@mui/material/Skeleton';
import Stack from '@mui/material/Stack';
import { Suspense } from 'react';

import { CabecalhoPagina, EstadoErro } from '@/core/painel/textos';
import { nomesDosServicos } from '@/features/servicos/api';
import {
  contarEmAberto,
  listarSolicitacoes,
} from '@/features/solicitacoes/api';
import { filtroDaUrl } from '@/features/solicitacoes/fila';

import { FilaDeSolicitacoes } from '../_componentes/tabela-solicitacoes';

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
  if (!r.ok) return <EstadoErro mensagem={r.falha.mensagem} />;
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
