import Skeleton from '@mui/material/Skeleton';
import { Suspense } from 'react';

import { CabecalhoPagina, EstadoErro } from '@/core/painel/textos';
import { nomesDosServicos } from '@/features/servicos/api';
import { listarSolicitacoes } from '@/features/solicitacoes/api';
import { filtroDaUrl } from '@/features/solicitacoes/fila';

import {
  FiltrosDaFila,
  TabelaSolicitacoes,
} from '../_componentes/tabela-solicitacoes';

async function Lista({
  searchParams,
}: {
  searchParams: PageProps<'/painel/solicitacoes'>['searchParams'];
}) {
  const filtro = filtroDaUrl(await searchParams);
  const [r, nomes] = await Promise.all([
    listarSolicitacoes(filtro),
    nomesDosServicos(),
  ]);
  return (
    <>
      <FiltrosDaFila filtro={filtro} />
      {r.ok ? (
        <TabelaSolicitacoes
          pagina={r.dados}
          filtro={filtro}
          nomesServico={nomes}
          agora={new Date().toISOString()}
        />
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
        descricao="Abre nas que estão em aberto, da mais antiga para a mais nova: quem espera há mais tempo vem primeiro."
      />
      <Suspense fallback={<Skeleton variant="rounded" height={420} />}>
        <Lista searchParams={props.searchParams} />
      </Suspense>
    </>
  );
}
