import type { Metadata } from 'next';
import { io } from 'next/cache';
import { Suspense } from 'react';

import { CabecalhoSecao, Trilha } from '@/core/publico/blocos';
import { registrarMeuPedido } from '@/features/segurado/acoes';
import { listarServicos } from '@/features/servicos/api';
import { viraPedido } from '@/features/servicos/tipos';

import { FormularioPedido } from '../../_componentes/formulario-pedido';
import { ErroCarga } from '../../_componentes/servicos';
import { BarraDaSessao } from '../_componentes/sessao';

export const metadata: Metadata = { title: 'Fazer um pedido' };

async function Formulario({
  searchParams,
}: {
  searchParams: PageProps<'/minha-area/novo-pedido'>['searchParams'];
}) {
  const { servico } = await searchParams;
  const r = await listarServicos();
  if (!r.ok) return <ErroCarga falha={r.falha} />;
  // A chave de idempotência é por visita: sem o io(), o prerender a fixaria para todo mundo.
  await io();
  const opcoes = r.dados
    .filter((s) => s.codigo !== 'OUTROS' && viraPedido(s.codigo))
    .map((s) => ({ codigo: s.codigo, nome: s.nome }));
  return (
    <FormularioPedido
      acao={registrarMeuPedido}
      comCpf={false}
      servicos={opcoes}
      servicoInicial={typeof servico === 'string' ? servico : ''}
      chave={crypto.randomUUID()}
    />
  );
}

export default function PaginaNovoPedido(
  props: PageProps<'/minha-area/novo-pedido'>,
) {
  return (
    <>
      <Trilha
        trilha={[
          { href: '/minha-area', rotulo: 'Área do segurado' },
          { rotulo: 'Fazer um pedido' },
        ]}
      />
      <div className="container-page py-section">
        <CabecalhoSecao
          as="h1"
          titulo="Fazer um pedido"
          lead="O pedido fica ligado ao seu cadastro e aparece em Minhas solicitações, sem código de acompanhamento. Toda resposta é conferida por um servidor do MTPrev antes de chegar a você."
        />
        <div className="mt-subsection max-w-2xl space-y-6">
          <Suspense fallback={<div className="min-h-96" aria-busy="true" />}>
            <BarraDaSessao />
            <Formulario searchParams={props.searchParams} />
          </Suspense>
        </div>
      </div>
    </>
  );
}
