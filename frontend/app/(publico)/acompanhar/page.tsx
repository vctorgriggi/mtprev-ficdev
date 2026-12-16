import type { Metadata } from 'next';
import { Suspense } from 'react';

import { Aviso, CabecalhoSecao, Trilha } from '@/core/publico/blocos';
import { TELEFONE } from '@/core/publico/contato';
import { classeBotao, DICA } from '@/core/publico/estilos';
import { obterServico } from '@/features/servicos/api';
import {
  complementarPedido,
  consultarOutroPedido,
} from '@/features/solicitacoes/acoes';
import { lerConsulta } from '@/features/solicitacoes/acompanhamento';
import { consultarAndamento } from '@/features/solicitacoes/api';
import { ehAvisoNoWhatsapp } from '@/features/solicitacoes/tipos';

import { AbrirPeloLink } from '../_componentes/abrir-pelo-link';
import {
  ComplementacaoEnviada,
  DetalhesDoPedido,
  ResumoDoPedido,
} from '../_componentes/andamento';
import { ConsultaPedido } from '../_componentes/consulta-pedido';
import { GuardarDados } from '../_componentes/guardar-dados';
import { SituacaoDoWhatsapp } from '../_componentes/whatsapp-do-pedido';

type Busca = PageProps<'/acompanhar'>['searchParams'];

function Consulta() {
  return (
    <div className="max-w-xl rounded-card border border-border bg-surface p-6 shadow-card">
      <p className={DICA}>
        Os dois estão na confirmação do pedido. O código vale só para este
        pedido; não o compartilhe. Sem o código, fale com o atendimento:{' '}
        {TELEFONE}.
      </p>
      <div className="mt-5">
        <ConsultaPedido prefixo="acompanhar" />
      </div>
    </div>
  );
}

function OutroPedido() {
  return (
    <form action={consultarOutroPedido} className="print:hidden">
      <button type="submit" className={classeBotao('ghost')}>
        Consultar outro pedido
      </button>
    </form>
  );
}

async function Resultado({ searchParams }: { searchParams: Busca }) {
  const consulta = await lerConsulta();
  if (!consulta) return <Consulta />;
  const { novo, complementado, whatsapp } = await searchParams;

  const r = await consultarAndamento(consulta);
  if (!r.ok) {
    return (
      <div className="space-y-6">
        <Aviso tom="atencao" titulo="Não foi possível consultar" id="resultado">
          <p>
            {r.falha.tipo === 'nao_encontrado'
              ? 'Protocolo e código não conferem. Confira os dois na confirmação do pedido.'
              : r.falha.mensagem}
          </p>
        </Aviso>
        <Consulta />
      </div>
    );
  }
  const a = r.dados;
  const servico = await obterServico(a.servico);

  return (
    <div className="space-y-8">
      {complementado === '1' && <ComplementacaoEnviada />}
      <div className="rounded-card border border-border bg-surface p-6 shadow-card">
        <dl className="grid gap-4 sm:grid-cols-2">
          <div>
            <dt className="text-sm font-semibold text-text-muted">Protocolo</dt>
            <dd className="mt-0.5 text-lg font-bold text-text-strong">
              {a.protocolo}
            </dd>
          </div>
          <div>
            <dt className="text-sm font-semibold text-text-muted">
              Código de acompanhamento
            </dt>
            <dd className="mt-0.5 font-mono text-lg font-bold text-text-strong">
              {consulta.codigo}
            </dd>
          </div>
        </dl>
        {novo === '1' && (
          <p className="mt-4 text-pretty text-text-strong">
            Guarde os dois: com eles você acompanha o pedido por aqui. Sem o
            código, não é possível consultar; em caso de dúvida, fale com o
            atendimento: {TELEFONE}.
          </p>
        )}
        {novo === '1' && ehAvisoNoWhatsapp(whatsapp) && (
          <SituacaoDoWhatsapp aviso={whatsapp} />
        )}
        <GuardarDados protocolo={a.protocolo} codigo={consulta.codigo} />
        <div className="mt-6 border-t border-border pt-5">
          <ResumoDoPedido andamento={a} servico={servico} />
        </div>
      </div>
      <DetalhesDoPedido andamento={a} complementar={complementarPedido} />
      <OutroPedido />
    </div>
  );
}

/** A confirmação do pedido é esta página, com `?novo=1`, e tem título próprio. */
const TITULO = {
  consulta: {
    titulo: 'Acompanhar pedido',
    lead: 'Veja em que etapa está o seu pedido. Use o protocolo e o código de acompanhamento.',
  },
  novo: {
    titulo: 'Pedido registrado',
    lead: 'O MTPrev recebeu o seu pedido. Guarde o protocolo e o código de acompanhamento abaixo.',
  },
};

const tituloDa = async (searchParams: Busca) =>
  (await searchParams).novo === '1' ? TITULO.novo : TITULO.consulta;

export async function generateMetadata({
  searchParams,
}: PageProps<'/acompanhar'>): Promise<Metadata> {
  return { title: (await tituloDa(searchParams)).titulo };
}

function Topo({ titulo, lead }: { titulo: string; lead: string }) {
  return (
    <>
      <Trilha trilha={[{ rotulo: titulo }]} />
      <div className="container-page pt-section">
        <CabecalhoSecao as="h1" titulo={titulo} lead={lead} />
      </div>
    </>
  );
}

async function TopoDaUrl({ searchParams }: { searchParams: Busca }) {
  return <Topo {...await tituloDa(searchParams)} />;
}

export default function PaginaAcompanhar(props: PageProps<'/acompanhar'>) {
  return (
    <>
      {/* O título depende da URL, que só existe na requisição. */}
      <Suspense fallback={<Topo {...TITULO.consulta} />}>
        <TopoDaUrl searchParams={props.searchParams} />
      </Suspense>
      <div className="container-page pb-section">
        <div className="mt-subsection max-w-3xl">
          <AbrirPeloLink />
          <Suspense fallback={<div className="min-h-40" aria-busy="true" />}>
            <Resultado searchParams={props.searchParams} />
          </Suspense>
        </div>
      </div>
    </>
  );
}
