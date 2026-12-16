import type { Metadata } from 'next';
import Link from 'next/link';
import { Suspense } from 'react';

import { dataHora } from '@/core/lib/formatos';
import {
  Aviso,
  CabecalhoSecao,
  FichaSecao,
  Trilha,
} from '@/core/publico/blocos';
import {
  avaliarMeuAtendimento,
  complementarMeuPedido,
} from '@/features/segurado/acoes';
import { obterMeuPedido } from '@/features/segurado/api';
import {
  caminhoDoAudio,
  type MeuAndamento,
  ROTULO_NOTA,
} from '@/features/segurado/tipos';
import { obterServico } from '@/features/servicos/api';
import { ehAvisoNoWhatsapp } from '@/features/solicitacoes/tipos';

import {
  ComplementacaoEnviada,
  DetalhesDoPedido,
  ResumoDoPedido,
} from '../../../_componentes/andamento';
import { SituacaoDoWhatsapp } from '../../../_componentes/whatsapp-do-pedido';
import { BarraDaSessao } from '../../_componentes/sessao';

import { FormularioAvaliacao } from './avaliacao';

type Props = PageProps<'/minha-area/pedidos/[protocolo]'>;

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  return { title: `Pedido ${(await params).protocolo}` };
}

function Avaliacao({ andamento: a }: { andamento: MeuAndamento }) {
  return (
    <FichaSecao
      id="avaliacao"
      titulo="Avaliar o atendimento"
      lead={
        a.avaliacao
          ? undefined
          : 'A sua nota ajuda o MTPrev a melhorar o atendimento. Ela é enviada uma vez e não pode ser trocada.'
      }
    >
      {a.avaliacao ? (
        <div className="rounded-card border border-border bg-surface p-6 shadow-card">
          <p className="text-text-strong">
            Obrigado. Você avaliou este atendimento como{' '}
            <span className="font-bold">{ROTULO_NOTA[a.avaliacao.nota]}</span>{' '}
            em {dataHora(a.avaliacao.criadaEm)}.
          </p>
          {a.avaliacao.comentario && (
            <p className="mt-2 whitespace-pre-line text-text-muted">
              {a.avaliacao.comentario}
            </p>
          )}
        </div>
      ) : (
        <FormularioAvaliacao
          acao={avaliarMeuAtendimento.bind(null, a.protocolo)}
        />
      )}
    </FichaSecao>
  );
}

async function Pedido({ params, searchParams }: Props) {
  const { protocolo } = await params;
  const { novo, complementado, whatsapp } = await searchParams;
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
            Voltar para Meus pedidos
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
          {ehAvisoNoWhatsapp(whatsapp) && (
            <SituacaoDoWhatsapp aviso={whatsapp} />
          )}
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
        aposResposta={a.etapa === 'respondido' && <Avaliacao andamento={a} />}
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
