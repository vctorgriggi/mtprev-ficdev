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
import { classeBotao, DICA } from '@/core/publico/estilos';
import { obterServico } from '@/features/servicos/api';
import { consultarOutroPedido } from '@/features/solicitacoes/acoes';
import { lerConsulta } from '@/features/solicitacoes/acompanhamento';
import { consultarAndamento } from '@/features/solicitacoes/api';
import { ROTULO_SITUACAO, TOM_SITUACAO } from '@/features/solicitacoes/tipos';

import { ConsultaPedido } from '../_componentes/consulta-pedido';

import { FormularioComplementacao } from './complementacao';

export const metadata: Metadata = { title: 'Acompanhar pedido' };

type Busca = PageProps<'/acompanhar'>['searchParams'];

function Consulta() {
  return (
    <div className="max-w-xl rounded-card border border-border bg-surface p-6 shadow-card">
      <p className={DICA}>
        Os dois estão na confirmação do pedido. O código vale só para este
        pedido; não o compartilhe.
      </p>
      <div className="mt-5">
        <ConsultaPedido prefixo="acompanhar" />
      </div>
    </div>
  );
}

function OutroPedido() {
  return (
    <form action={consultarOutroPedido}>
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
      {novo === '1' && (
        <Aviso tom="sucesso" titulo="Pedido registrado" id="pedido-registrado">
          <p>
            Anote o protocolo{' '}
            <strong className="font-bold">{a.protocolo}</strong> e o código{' '}
            <strong className="font-mono font-bold">{consulta.codigo}</strong>.
            Você precisa dos dois para acompanhar o pedido.
          </p>
        </Aviso>
      )}
      <div className="rounded-card border border-border bg-surface p-6 shadow-card">
        <p className="text-sm font-semibold text-text-muted">
          Protocolo {a.protocolo} · Código{' '}
          <span className="font-mono">{consulta.codigo}</span>
        </p>
        <p className="mt-1 text-xl font-bold text-text-strong">{nomeServico}</p>
        <div className="mt-3 flex flex-wrap items-center gap-3">
          <Pill tom={TOM_SITUACAO[a.situacao]}>
            {ROTULO_SITUACAO[a.situacao]}
          </Pill>
          <span className="text-sm text-text-muted">
            Aberto em {dataHora(a.criadaEm)}
          </span>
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
      {a.situacao === 'aguardando_complementacao' && (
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
            <li key={`${e.situacao}-${i}`} className="relative">
              <span
                className="absolute top-1.5 -left-[1.6rem] size-3 rounded-full bg-primary"
                aria-hidden="true"
              />
              <p className="font-semibold text-text-strong">
                {ROTULO_SITUACAO[e.situacao]}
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

export default function PaginaAcompanhar(props: PageProps<'/acompanhar'>) {
  return (
    <>
      <Trilha trilha={[{ rotulo: 'Acompanhar pedido' }]} />
      <div className="container-page py-section">
        <CabecalhoSecao
          as="h1"
          titulo="Acompanhar pedido"
          lead="Veja em que etapa está o seu pedido. Use o protocolo e o código de acompanhamento."
        />
        <div className="mt-subsection max-w-3xl">
          <Suspense fallback={<div className="min-h-40" aria-busy="true" />}>
            <Resultado searchParams={props.searchParams} />
          </Suspense>
        </div>
      </div>
    </>
  );
}
