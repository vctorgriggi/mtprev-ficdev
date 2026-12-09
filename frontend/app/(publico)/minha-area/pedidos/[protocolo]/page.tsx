import type { Metadata } from 'next';
import Link from 'next/link';
import { Suspense } from 'react';

import { Aviso, CabecalhoSecao, Trilha } from '@/core/publico/blocos';
import { complementarMeuPedido } from '@/features/segurado/acoes';
import { obterMeuPedido } from '@/features/segurado/api';
import { caminhoDoAudio } from '@/features/segurado/tipos';
import { obterServico } from '@/features/servicos/api';

import {
  ComplementacaoEnviada,
  DetalhesDoPedido,
  ResumoDoPedido,
} from '../../../_componentes/andamento';
import { BarraDaSessao } from '../../_componentes/sessao';

type Props = PageProps<'/minha-area/pedidos/[protocolo]'>;

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  return { title: `Pedido ${(await params).protocolo}` };
}

async function Pedido({ params, searchParams }: Props) {
  const { protocolo } = await params;
  const { novo, complementado } = await searchParams;
  const r = await obterMeuPedido(protocolo);
  if (!r.ok)
    return (
      <Aviso
        tom="atencao"
        titulo="Não foi possível abrir o pedido"
        id="erro-pedido"
      >
        <p>
          {r.falha.tipo === 'nao_encontrado'
            ? 'Não encontramos este pedido entre os seus.'
            : r.falha.mensagem}
        </p>
        <p>
          <Link href="/minha-area" className="link-texto">
            Voltar para Minhas solicitações
          </Link>
        </p>
      </Aviso>
    );
  const a = r.dados;
  const servico = await obterServico(a.servico);
  return (
    <div className="space-y-8">
      {novo === '1' && (
        <Aviso tom="sucesso" titulo="Pedido registrado" id="pedido-registrado">
          <p>
            O MTPrev recebeu o seu pedido. Ele já aparece em Minhas
            solicitações; acompanhe por aqui.
          </p>
        </Aviso>
      )}
      {complementado === '1' && <ComplementacaoEnviada />}
      <div className="rounded-card border border-border bg-surface p-6 shadow-card">
        <p className="text-sm font-semibold text-text-muted">Protocolo</p>
        <p className="mt-0.5 text-lg font-bold text-text-strong">
          {a.protocolo}
        </p>
        <div className="mt-6 border-t border-border pt-5">
          <ResumoDoPedido andamento={a} servico={servico} />
        </div>
      </div>
      <DetalhesDoPedido
        andamento={a}
        complementar={complementarMeuPedido.bind(null, a.protocolo)}
        audioDaResposta={caminhoDoAudio(a.protocolo)}
      />
    </div>
  );
}

export default function PaginaMeuPedido(props: Props) {
  return (
    <>
      <Trilha
        trilha={[
          { href: '/minha-area', rotulo: 'Área do segurado' },
          { rotulo: 'Pedido' },
        ]}
      />
      <div className="container-page py-section">
        <CabecalhoSecao as="h1" titulo="Acompanhar pedido" />
        <div className="mt-subsection max-w-3xl space-y-6">
          <Suspense fallback={<div className="min-h-40" aria-busy="true" />}>
            <BarraDaSessao />
            <Pedido {...props} />
          </Suspense>
        </div>
      </div>
    </>
  );
}
