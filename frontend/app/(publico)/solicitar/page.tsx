import type { Metadata } from 'next';
import { io } from 'next/cache';
import Link from 'next/link';
import { Suspense } from 'react';

import { NOVO_PEDIDO_NA_AREA } from '@/core/auth/cookie';
import { CabecalhoSecao, Trilha } from '@/core/publico/blocos';
import { listarServicos } from '@/features/servicos/api';
import { viraPedido } from '@/features/servicos/tipos';
import { registrarPedido } from '@/features/solicitacoes/acoes';

import { FormularioPedido } from '../_componentes/formulario-pedido';
import { ErroCarga } from '../_componentes/servicos';

export const metadata: Metadata = { title: 'Fazer um pedido' };

async function Formulario({
  searchParams,
}: {
  searchParams: PageProps<'/solicitar'>['searchParams'];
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
      acao={registrarPedido}
      comCpf
      servicos={opcoes}
      servicoInicial={typeof servico === 'string' ? servico : ''}
      chave={crypto.randomUUID()}
    />
  );
}

export default function PaginaSolicitar(props: PageProps<'/solicitar'>) {
  return (
    <>
      <Trilha trilha={[{ rotulo: 'Fazer um pedido' }]} />
      <div className="container-page py-section">
        <CabecalhoSecao
          as="h1"
          titulo="Fazer um pedido"
          lead="Você recebe um protocolo e um código para acompanhar. Toda resposta é conferida por um servidor do MTPrev antes de chegar a você."
        />
        <p className="mt-4 max-w-prose text-pretty text-text">
          Tem acesso à Área do segurado?{' '}
          <Link href={NOVO_PEDIDO_NA_AREA} className="link-texto">
            Entre antes de pedir
          </Link>
          : o pedido fica na sua conta, em Meus pedidos, sem código de
          acompanhamento.
        </p>
        <div className="mt-subsection">
          <Suspense fallback={<div className="min-h-96" aria-busy="true" />}>
            <Formulario searchParams={props.searchParams} />
          </Suspense>
        </div>
      </div>
    </>
  );
}
