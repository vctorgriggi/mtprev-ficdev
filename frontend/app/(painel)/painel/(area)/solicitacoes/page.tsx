import Skeleton from '@mui/material/Skeleton';
import { Suspense } from 'react';

import { CabecalhoPagina, EstadoErro } from '@/core/painel/textos';
import { nomesDosServicos } from '@/features/servicos/api';
import { listarSolicitacoes } from '@/features/solicitacoes/api';
import { ehSituacao } from '@/features/solicitacoes/tipos';

import {
  FiltroSituacao,
  TabelaSolicitacoes,
} from '../_componentes/tabela-solicitacoes';

async function Lista({
  searchParams,
}: {
  searchParams: PageProps<'/painel/solicitacoes'>['searchParams'];
}) {
  const { situacao } = await searchParams;
  const filtro =
    typeof situacao === 'string' && ehSituacao(situacao) ? situacao : undefined;
  const [r, nomes] = await Promise.all([
    listarSolicitacoes(filtro),
    nomesDosServicos(),
  ]);
  return (
    <>
      <FiltroSituacao valor={filtro ?? ''} />
      {r.ok ? (
        <TabelaSolicitacoes linhas={r.dados} nomesServico={nomes} />
      ) : (
        <EstadoErro mensagem={r.falha.mensagem} />
      )}
    </>
  );
}

export default function PaginaSolicitacoes(
  props: PageProps<'/painel/solicitacoes'>,
) {
  return (
    <>
      <CabecalhoPagina
        titulo="Solicitações"
        descricao="As 200 mais recentes, da mais nova para a mais antiga."
      />
      <Suspense fallback={<Skeleton variant="rounded" height={420} />}>
        <Lista searchParams={props.searchParams} />
      </Suspense>
    </>
  );
}
