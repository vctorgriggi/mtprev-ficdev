import type { Metadata } from 'next';
import Form from 'next/form';
import { Suspense } from 'react';

import { dataHora } from '@/core/lib/formatos';
import {
  Aviso,
  CabecalhoSecao,
  FichaSecao,
  Pill,
  Trilha,
} from '@/core/publico/blocos';
import { classeBotao, CONTROLE, DICA, ROTULO } from '@/core/publico/estilos';
import { obterServico } from '@/features/servicos/api';
import { consultarAndamento } from '@/features/solicitacoes/api';
import { ROTULO_SITUACAO, TOM_SITUACAO } from '@/features/solicitacoes/tipos';

import { ErroCarga } from '../_componentes/servicos';

export const metadata: Metadata = { title: 'Acompanhar pedido' };

type Busca = PageProps<'/acompanhar'>['searchParams'];

async function Resultado({ searchParams }: { searchParams: Busca }) {
  const { protocolo, novo } = await searchParams;
  if (typeof protocolo !== 'string' || protocolo.trim() === '') return null;
  const numero = protocolo.trim().toUpperCase();

  const r = await consultarAndamento(numero);
  if (!r.ok) {
    return r.falha.tipo === 'nao_encontrado' ? (
      <Aviso
        tom="atencao"
        titulo="Não encontramos esse protocolo"
        id="resultado"
      >
        <p>Confira o número. Ele tem o formato MTP-2026-000001.</p>
      </Aviso>
    ) : (
      <ErroCarga falha={r.falha} />
    );
  }
  const a = r.dados;
  const servico = await obterServico(a.servico);
  const nomeServico = servico.ok ? servico.dados.nome : a.servico;

  return (
    <div className="space-y-8">
      {novo === '1' && (
        <Aviso tom="sucesso" titulo="Pedido registrado" id="pedido-registrado">
          <p>
            Guarde o protocolo{' '}
            <strong className="font-bold">{a.protocolo}</strong>. Com ele você
            acompanha o pedido nesta página.
          </p>
        </Aviso>
      )}
      <div className="rounded-card border border-border bg-surface p-6 shadow-card">
        <p className="text-sm font-semibold text-text-muted">
          Protocolo {a.protocolo}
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
    </div>
  );
}

// `key`: com outro protocolo na URL o campo remonta; `defaultValue` sozinho não atualiza.
function CampoProtocolo({ valor }: { valor?: string }) {
  return (
    <input
      key={valor}
      name="protocolo"
      required
      defaultValue={valor}
      placeholder="MTP-2026-000001"
      className={`mt-1.5 ${CONTROLE}`}
    />
  );
}

async function CampoComBusca({ searchParams }: { searchParams: Busca }) {
  const { protocolo } = await searchParams;
  return (
    <CampoProtocolo
      valor={typeof protocolo === 'string' ? protocolo.trim() : undefined}
    />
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
          lead="Veja em que etapa está o seu pedido."
        />
        <Form
          action="/acompanhar"
          className="mt-subsection flex max-w-xl flex-col gap-3 sm:flex-row sm:items-end"
        >
          <label className="flex-1">
            <span className={ROTULO}>Protocolo</span>
            <span className={`block ${DICA}`}>
              Está na confirmação do pedido.
            </span>
            <Suspense fallback={<CampoProtocolo />}>
              <CampoComBusca searchParams={props.searchParams} />
            </Suspense>
          </label>
          <button type="submit" className={classeBotao()}>
            Acompanhar
          </button>
        </Form>
        <div className="mt-subsection max-w-3xl">
          <Suspense fallback={<div className="min-h-40" aria-busy="true" />}>
            <Resultado searchParams={props.searchParams} />
          </Suspense>
        </div>
      </div>
    </>
  );
}
