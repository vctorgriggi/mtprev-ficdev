import Skeleton from '@mui/material/Skeleton';
import type { Metadata } from 'next';
import { Suspense } from 'react';

import { Carregando, EsqueletoTabela } from '@/core/painel/esqueletos';
import { CabecalhoPagina, EstadoErro } from '@/core/painel/textos';
import { usuarioAtual } from '@/features/autenticacao/api';
import { listarContas } from '@/features/contas/api';

import { GestaoContas } from './_componentes/gestao-contas';

export const metadata: Metadata = { title: 'Contas do painel' };

async function Lista() {
  const [contas, eu] = await Promise.all([listarContas(), usuarioAtual()]);
  if (!contas.ok || !eu.ok) {
    const falha = !contas.ok ? contas.falha : !eu.ok ? eu.falha : undefined;
    return (
      <>
        <CabecalhoPagina titulo="Contas do painel" />
        <EstadoErro falha={falha} />
      </>
    );
  }
  return <GestaoContas contas={contas.dados} meuLogin={eu.dados.login} />;
}

const COLUNAS_DAS_CONTAS = [
  { titulo: 'Nome', tipo: 'nome' },
  { titulo: 'Perfil', tipo: 'tipo' },
  { titulo: 'Situação', tipo: 'situacao' },
  { titulo: 'Último acesso', tipo: 'dataHora' },
  { titulo: 'Ações', tipo: 'acoes', largura: 110 },
] as const;

export default function PaginaContas() {
  return (
    <Suspense
      fallback={
        <Carregando>
          <CabecalhoPagina
            titulo="Contas do painel"
            descricao={<Skeleton variant="text" width={420} />}
            acao={<Skeleton variant="rounded" width={330} height={36} />}
          />
          <EsqueletoTabela colunas={COLUNAS_DAS_CONTAS} linhas={5} />
        </Carregando>
      }
    >
      <Lista />
    </Suspense>
  );
}
