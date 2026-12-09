import type { Metadata } from 'next';
import { Suspense } from 'react';

import { dataHora } from '@/core/lib/formatos';
import {
  Aviso,
  CabecalhoSecao,
  FichaSecao,
  Pill,
  Trilha,
} from '@/core/publico/blocos';
import { TELEFONE } from '@/core/publico/contato';
import { classeBotao, DICA } from '@/core/publico/estilos';
import { obterServico } from '@/features/servicos/api';
import { consultarOutroPedido } from '@/features/solicitacoes/acoes';
import { lerConsulta } from '@/features/solicitacoes/acompanhamento';
import { consultarAndamento } from '@/features/solicitacoes/api';
import {
  type Etapa,
  ROTULO_ETAPA,
  TOM_ETAPA,
} from '@/features/solicitacoes/tipos';

import { ConsultaPedido } from '../_componentes/consulta-pedido';

import { FormularioComplementacao } from './complementacao';
import { GuardarDados } from './guardar-dados';

type Busca = PageProps<'/acompanhar'>['searchParams'];

/** O que acontece a seguir, em cada etapa; na complementação, o formulário diz. */
const PROXIMO_PASSO: Partial<Record<Etapa, string>> = {
  protocolado:
    'O pedido chegou ao MTPrev e entra na fila de análise. Um servidor confere tudo antes de responder.',
  em_analise:
    'Um servidor do MTPrev está analisando o pedido. Se faltar algum documento, o pedido aparece aqui como "Aguardando complementação". A resposta também aparece aqui.',
};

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
  const { novo, complementado } = await searchParams;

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
  const nomeServico = servico.ok ? servico.dados.nome : a.servico;
  const prazo = servico.ok ? servico.dados.prazo : null;

  return (
    <div className="space-y-8">
      {complementado === '1' && (
        <Aviso
          tom="sucesso"
          titulo="Complementação enviada"
          id="complementacao-enviada"
        >
          <p>
            Recebemos o que você enviou. O pedido voltou para análise; acompanhe
            por aqui.
          </p>
        </Aviso>
      )}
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
        <GuardarDados protocolo={a.protocolo} codigo={consulta.codigo} />
        <div className="mt-6 border-t border-border pt-5">
          <p className="text-xl font-bold text-text-strong">{nomeServico}</p>
          <div className="mt-3 flex flex-wrap items-center gap-3">
            <Pill tom={TOM_ETAPA[a.etapa]}>{ROTULO_ETAPA[a.etapa]}</Pill>
            <span className="text-sm text-text-muted">
              Aberto em {dataHora(a.criadaEm)}
            </span>
          </div>
          {PROXIMO_PASSO[a.etapa] && (
            <p className="mt-4 text-pretty text-text-strong">
              {PROXIMO_PASSO[a.etapa]}
            </p>
          )}
          {prazo && a.etapa !== 'respondido' && (
            <p className="mt-2 text-sm text-pretty text-text-muted">
              Prazo informado pelo MTPrev para este serviço: {prazo}.
            </p>
          )}
        </div>
      </div>
      {a.resposta && (
        <FichaSecao id="resposta" titulo="Resposta do MTPrev">
          <p className="whitespace-pre-line text-text-strong">{a.resposta}</p>
          {a.fontes.length > 0 && (
            <div className="mt-5">
              <p className="text-sm font-semibold text-text-muted">
                Com base em
              </p>
              <ul className="mt-1 list-disc space-y-1 pl-5 text-sm text-text-muted">
                {a.fontes.map((f, i) => (
                  <li key={`${f}-${i}`}>{f}</li>
                ))}
              </ul>
            </div>
          )}
        </FichaSecao>
      )}
      {a.pendencias.length > 0 && (
        <Aviso tom="atencao" titulo="O que falta" id="pendencias">
          <ul className="list-disc space-y-1 pl-5">
            {a.pendencias.map((p, i) => (
              <li key={`${p}-${i}`}>{p}</li>
            ))}
          </ul>
        </Aviso>
      )}
      {a.etapa === 'aguardando_complementacao' && (
        <FichaSecao
          id="complementar"
          titulo="Enviar o que falta"
          lead="Quando você enviar, o pedido volta para análise. Um servidor do MTPrev confere tudo antes de responder."
        >
          <FormularioComplementacao />
        </FichaSecao>
      )}
      <FichaSecao id="etapas" titulo="Etapas">
        <ol className="space-y-4 border-l-2 border-border pl-5">
          {a.etapas.map((e, i) => (
            <li key={`${e.etapa}-${i}`} className="relative">
              <span
                className="absolute top-1.5 -left-[1.6rem] size-3 rounded-full bg-primary"
                aria-hidden="true"
              />
              <p className="font-semibold text-text-strong">
                {ROTULO_ETAPA[e.etapa]}
              </p>
              <p className="text-sm text-text-muted">{dataHora(e.em)}</p>
            </li>
          ))}
        </ol>
      </FichaSecao>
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
          <Suspense fallback={<div className="min-h-40" aria-busy="true" />}>
            <Resultado searchParams={props.searchParams} />
          </Suspense>
        </div>
      </div>
    </>
  );
}
