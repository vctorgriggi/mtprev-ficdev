import Skeleton from '@mui/material/Skeleton';
import type { Metadata } from 'next';
import { Suspense } from 'react';

import { CabecalhoPagina, EstadoErro } from '@/core/painel/textos';
import { usuarioAtual } from '@/features/autenticacao/api';
import { listarContas } from '@/features/contas/api';

import { GestaoContas } from './_componentes/gestao-contas';

export const metadata: Metadata = { title: 'Contas do painel' };

async function Lista() {
  const [contas, eu] = await Promise.all([listarContas(), usuarioAtual()]);
  if (!contas.ok || !eu.ok) {
    const falha = !contas.ok ? contas.falha : !eu.ok ? eu.falha : null;
    return (
      <>
        <CabecalhoPagina titulo="Contas do painel" />
        <EstadoErro mensagem={falha?.mensagem} />
      </>
    );
  }
  return <GestaoContas contas={contas.dados} meuLogin={eu.dados.login} />;
}

export default function PaginaContas() {
  return (
    <Suspense fallback={<Skeleton variant="rounded" height={420} />}>
      <Lista />
    </Suspense>
  );
}
