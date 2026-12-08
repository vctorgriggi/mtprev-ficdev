import Form from 'next/form';
import Link from 'next/link';
import { Suspense } from 'react';

import { CabecalhoSecao } from '@/core/publico/blocos';
import { classeBotao, CONTROLE, DICA, ROTULO } from '@/core/publico/estilos';
import { Icone, type NomeIcone } from '@/core/publico/icone';
import { listarServicos } from '@/features/servicos/api';

import {
  ErroCarga,
  GradeServicos,
  GradeServicosCarregando,
} from './_componentes/servicos';

const PASSOS: { icone: NomeIcone; titulo: string; texto: string }[] = [
  {
    icone: 'busca',
    titulo: 'Escolha o serviço',
    texto: 'Leia as orientações e confira se já tem os documentos.',
  },
  {
    icone: 'pedido',
    titulo: 'Faça o pedido',
    texto: 'Conte com as suas palavras o que precisa e receba um protocolo.',
  },
  {
    icone: 'conferido',
    titulo: 'Acompanhe',
    texto:
      'Consulte a etapa pelo protocolo. Toda resposta é conferida por um servidor do MTPrev.',
  },
];

const BOTAO_CLARO =
  'inline-flex items-center gap-2 rounded-btn bg-white px-5 py-3 font-semibold text-band-to shadow-card transition-colors hover:bg-white/90 focus-visible:outline-white';

async function Servicos() {
  const r = await listarServicos();
  return r.ok ? (
    <GradeServicos servicos={r.dados.filter((s) => s.codigo !== 'OUTROS')} />
  ) : (
    <ErroCarga falha={r.falha} />
  );
}

const POSICAO_CIRCULOS = {
  direita: '-top-28 -right-32',
  esquerda: '-bottom-48 -left-40 rotate-180',
};

/** Ecoa as cabeças das figuras da logo; só decoração. */
function Circulos({ lado }: { lado: keyof typeof POSICAO_CIRCULOS }) {
  return (
    <svg
      aria-hidden="true"
      viewBox="0 0 400 400"
      fill="none"
      strokeWidth={26}
      className={`pointer-events-none absolute -z-10 size-[34rem] opacity-20 lg:opacity-30 ${POSICAO_CIRCULOS[lado]}`}
    >
      <circle cx="150" cy="150" r="70" stroke="#40c0f0" />
      <circle cx="292" cy="128" r="58" stroke="#38b898" />
      <circle cx="236" cy="262" r="48" stroke="#b8d888" />
    </svg>
  );
}

function ConsultaProtocolo() {
  return (
    <div className="rounded-card bg-surface p-6 shadow-card-hover sm:p-8">
      <div className="flex items-center gap-3">
        <span className="grid size-11 place-items-center rounded-card bg-primary-tint text-link">
          <Icone nome="busca" className="size-5" />
        </span>
        <h2 className="text-xl font-bold">Já fez um pedido?</h2>
      </div>
      <p className={`mt-3 ${DICA}`}>
        Digite o protocolo para ver em que etapa ele está.
      </p>
      <Form action="/acompanhar" className="mt-5 flex flex-col gap-3">
        <label>
          <span className={ROTULO}>Protocolo</span>
          <input
            name="protocolo"
            required
            placeholder="MTP-2026-000001"
            className={`mt-1.5 ${CONTROLE}`}
          />
        </label>
        <button type="submit" className={`${classeBotao()} w-full`}>
          Acompanhar
        </button>
      </Form>
    </div>
  );
}

/**
 * A home conta uma história em faixas que alternam o tom: a pergunta (escuro), o assunto
 * (branco), o caminho (claro) e a saída para quem não se achou (verde, a outra cor da marca).
 */
export default function Inicio() {
  return (
    <>
      <section className="relative isolate overflow-hidden bg-linear-to-br from-band-from to-band-to">
        <Circulos lado="direita" />
        <div className="container-page grid items-center gap-10 py-14 lg:grid-cols-12 lg:py-20">
          <div className="rise-in lg:col-span-7">
            <p className="text-sm font-semibold tracking-wider text-white/85 uppercase">
              Atendimento ao segurado
            </p>
            <h1 className="mt-3 text-display font-bold tracking-tight text-white">
              Como podemos ajudar?
            </h1>
            <p className="mt-4 max-w-2xl text-hero-lead text-white/90">
              Orientação sobre aposentadoria, pensão, certidões e o andamento do
              seu pedido no Mato Grosso Previdência.
            </p>
            <div className="mt-8 flex flex-wrap gap-3">
              <Link href="/solicitar" className={BOTAO_CLARO}>
                Fazer um pedido
                <Icone nome="seta" className="size-4" />
              </Link>
              <Link
                href="/servicos"
                className="inline-flex items-center rounded-btn border border-white/70 px-5 py-3 font-semibold text-white transition-colors hover:bg-white/10 focus-visible:outline-white"
              >
                Ver os serviços
              </Link>
            </div>
          </div>
          <div className="rise-in [animation-delay:120ms] lg:col-span-5">
            <ConsultaProtocolo />
          </div>
        </div>
        <div
          className="h-1.5 bg-linear-to-r from-primary via-primary to-accent"
          aria-hidden="true"
        />
      </section>

      <section className="container-page py-section">
        <CabecalhoSecao
          titulo="Encontre o seu assunto"
          lead="Cada serviço mostra quem pode pedir, os documentos, o prazo e os canais, com a fonte oficial."
        />
        <div className="mt-subsection">
          <Suspense fallback={<GradeServicosCarregando />}>
            <Servicos />
          </Suspense>
        </div>
      </section>

      <section className="bg-primary-tint">
        <div className="container-page py-section">
          <CabecalhoSecao
            titulo="Do pedido à resposta"
            lead="Três passos, e você acompanha cada um deles."
          />
          <ol className="mt-subsection grid gap-6 md:grid-cols-3">
            {PASSOS.map((p, i) => (
              <li
                key={p.titulo}
                className="rounded-card border border-border bg-surface p-6 shadow-card"
              >
                <div className="flex items-center justify-between">
                  <span className="grid size-11 place-items-center rounded-card bg-primary text-primary-fg">
                    <Icone nome={p.icone} className="size-5" />
                  </span>
                  <span className="text-sm font-semibold text-text-muted">
                    Passo {i + 1}
                  </span>
                </div>
                <h3 className="mt-5 text-lg font-semibold">{p.titulo}</h3>
                <p className="mt-2 text-pretty">{p.texto}</p>
              </li>
            ))}
          </ol>
        </div>
      </section>

      <section className="relative isolate overflow-hidden bg-linear-to-br from-verde-from to-verde-to">
        <Circulos lado="esquerda" />
        <div className="container-page grid items-center gap-8 py-section lg:grid-cols-12">
          <div className="lg:col-span-7">
            <h2 className="text-2xl font-bold tracking-tight text-white sm:text-3xl">
              Não encontrou o seu assunto?
            </h2>
            <p className="mt-3 max-w-xl text-lg text-white/90">
              Faça um pedido em &ldquo;Outro assunto&rdquo; e conte o que
              precisa. Se preferir falar com alguém, ligue ou mande mensagem.
            </p>
          </div>
          <div className="flex flex-col items-start gap-4 lg:col-span-5 lg:items-end">
            <Link href="/solicitar?servico=OUTROS" className={BOTAO_CLARO}>
              Fazer um pedido
              <Icone nome="seta" className="size-4" />
            </Link>
            <p className="flex items-center gap-2 text-white/90">
              <Icone nome="canal" className="size-5" />
              Telefone e WhatsApp:
              <strong className="font-semibold text-white">
                (65) 3363-5300
              </strong>
            </p>
          </div>
        </div>
      </section>
    </>
  );
}
