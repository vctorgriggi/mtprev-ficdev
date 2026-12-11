import Link from 'next/link';
import { Suspense } from 'react';

import { CabecalhoSecao } from '@/core/publico/blocos';
import { TELEFONE } from '@/core/publico/contato';
import { Icone, type NomeIcone } from '@/core/publico/icone';
import { SUGESTOES_DA_HOME } from '@/features/orientacao/sugestoes';
import { listarServicos } from '@/features/servicos/api';
import { servicosDoPedido } from '@/features/servicos/tipos';

import { AvatarAssistente } from './_componentes/avatar-assistente';
import { Conversa } from './_componentes/conversa';
import {
  ErroCarga,
  GradeServicos,
  GradeServicosCarregando,
} from './_componentes/servicos';

/** O que o assistente faz, cada coisa com uma frase que a pessoa poderia escrever. */
const FAZ: {
  icone: NomeIcone;
  titulo: string;
  exemplo: string;
  texto: string;
}[] = [
  {
    icone: 'busca',
    titulo: 'Tira dúvidas',
    exemplo: 'Quais documentos a pensão por morte exige?',
    texto:
      'Responde com os documentos oficiais do MTPrev e mostra de onde tirou cada informação.',
  },
  {
    icone: 'pedido',
    titulo: 'Abre o seu pedido',
    exemplo: 'Quero pedir a minha certidão de tempo de contribuição.',
    texto:
      'Prepara o pedido com o que você contou. Você confere, anexa os documentos e envia.',
  },
  {
    icone: 'etapas',
    titulo: 'Acompanha e responde',
    exemplo: 'O MTPrev pediu um documento no meu pedido.',
    texto:
      'Consulta o pedido pelo protocolo e pelo código, e você envia ali mesmo o que faltava.',
  },
];

/** Os limites do assistente, que o código impõe: é o que torna seguro conversar com ele. */
const LIMITES: { icone: NomeIcone; titulo: string; texto: string }[] = [
  {
    icone: 'conferido',
    titulo: 'Mostra a fonte',
    texto:
      'Cada resposta sai das leis, portarias e orientações oficiais do MTPrev, com o link do documento.',
  },
  {
    icone: 'alerta',
    titulo: 'Diz quando não sabe',
    texto:
      'Sem base nos documentos, ou com fontes que se contradizem, ele não arrisca: diz que não sabe e indica o pedido.',
  },
  {
    icone: 'pessoas',
    titulo: 'Um servidor decide',
    texto:
      'O assistente não aprova nem nega nada. Toda resposta a um pedido é conferida por um servidor do MTPrev.',
  },
];

const BOTAO_CLARO =
  'inline-flex items-center gap-2 rounded-btn bg-white px-5 py-3 font-semibold text-band-to shadow-card transition-colors hover:bg-white/90 focus-visible:outline-white';
const BOTAO_CONTORNO =
  'inline-flex items-center rounded-btn border border-white/70 px-5 py-3 font-semibold text-white transition-colors hover:bg-white/10 focus-visible:outline-white';

async function Servicos() {
  const r = await listarServicos();
  return r.ok ? (
    <GradeServicos servicos={r.dados.filter((s) => s.codigo !== 'OUTROS')} />
  ) : (
    <ErroCarga falha={r.falha} />
  );
}

async function ConversaDaHome() {
  const r = await listarServicos();
  return (
    <Conversa
      compacta
      sugestoes={SUGESTOES_DA_HOME}
      servicos={r.ok ? servicosDoPedido(r.dados) : []}
    />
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

/**
 * A conversa do site no próprio cartão, com altura fixa: as respostas rolam dentro dele e o hero
 * não cresce. É a mesma do chat flutuante, que some nesta página e a leva para as outras.
 */
function Assistente() {
  return (
    <div className="flex h-[min(38rem,calc(100dvh-8rem))] flex-col overflow-hidden rounded-card bg-surface text-text-strong shadow-card-hover">
      <div className="flex items-start gap-3 border-b border-border px-5 py-4">
        <AvatarAssistente tamanho="g" />
        <div>
          <h2 className="text-lg font-bold">Assistente virtual do MTPrev</h2>
          <p className="mt-0.5 text-sm text-pretty text-text-muted">
            Um programa de computador, não um servidor. Responde com os
            documentos oficiais.
          </p>
        </div>
      </div>
      <Suspense fallback={<div className="flex-1" aria-busy="true" />}>
        <ConversaDaHome />
      </Suspense>
    </div>
  );
}

/**
 * A home abre com a conversa: o assistente é o caminho principal, e as faixas seguintes dizem o
 * que ele faz, quais são os limites dele e como seguir sem ele.
 */
export default function Inicio() {
  return (
    <>
      <section className="relative isolate overflow-hidden bg-linear-to-br from-band-from to-band-to">
        <Circulos lado="direita" />
        <div className="container-page grid items-start gap-8 py-10 lg:grid-cols-12 lg:gap-10 lg:py-20">
          <div className="rise-in lg:col-span-5 lg:pt-6">
            <p className="text-sm font-semibold tracking-wider text-white/85 uppercase">
              Atendimento ao segurado
            </p>
            <h1 className="mt-3 text-display font-bold tracking-tight text-white">
              Como podemos ajudar?
            </h1>
            <p className="mt-4 max-w-xl text-hero-lead text-white/90">
              Conte com as suas palavras. O assistente virtual tira dúvidas
              sobre aposentadoria, pensão e certidões, abre o seu pedido e
              consulta o andamento.
            </p>
            {/* No celular a conversa vem antes; os limites seguem na faixa "Como o assistente trabalha". */}
            <ul className="mt-8 hidden space-y-3 text-white/90 lg:block">
              {LIMITES.map((l) => (
                <li key={l.titulo} className="flex items-center gap-3">
                  <Icone
                    nome={l.icone}
                    className="size-5 shrink-0 text-accent"
                  />
                  {l.titulo}
                </li>
              ))}
            </ul>
          </div>
          <div className="rise-in [animation-delay:120ms] lg:col-span-7">
            <Assistente />
          </div>
        </div>
        <div
          className="h-1.5 bg-linear-to-r from-primary via-primary to-accent"
          aria-hidden="true"
        />
      </section>

      <section className="container-page py-section">
        <CabecalhoSecao
          titulo="O que o assistente faz por você"
          lead="Você escreve como falaria no balcão. Ele entende o assunto e segue com você até o fim."
        />
        <ul className="mt-subsection grid gap-6 md:grid-cols-3">
          {FAZ.map((f) => (
            <li
              key={f.titulo}
              className="flex flex-col rounded-card border border-border bg-surface p-6 shadow-card"
            >
              <span className="grid size-11 place-items-center rounded-card bg-primary-tint text-link">
                <Icone nome={f.icone} className="size-5" />
              </span>
              <h3 className="mt-5 text-lg font-semibold">{f.titulo}</h3>
              <p className="mt-2 text-pretty">{f.texto}</p>
              <p className="mt-4 rounded-card bg-surface-muted px-4 py-3 text-sm text-text-strong italic">
                <span className="sr-only">Exemplo: </span>“{f.exemplo}”
              </p>
            </li>
          ))}
        </ul>
      </section>

      <section className="bg-primary-tint">
        <div className="container-page py-section">
          <CabecalhoSecao
            titulo="Como o assistente trabalha"
            lead="Ele usa inteligência artificial, com regras que o sistema confere antes de cada resposta chegar a você."
          />
          <ol className="mt-subsection grid gap-6 md:grid-cols-3">
            {LIMITES.map((l) => (
              <li
                key={l.titulo}
                className="rounded-card border border-border bg-surface p-6 shadow-card"
              >
                <span className="grid size-11 place-items-center rounded-card bg-primary text-primary-fg">
                  <Icone nome={l.icone} className="size-5" />
                </span>
                <h3 className="mt-5 text-lg font-semibold">{l.titulo}</h3>
                <p className="mt-2 text-pretty">{l.texto}</p>
              </li>
            ))}
          </ol>
          <p className="mt-6 max-w-prose text-pretty text-text">
            Na conversa, não informe CPF nem telefone. Se você fizer um pedido,
            o CPF vai num campo próprio, que o assistente não vê.
          </p>
        </div>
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

      <section className="relative isolate overflow-hidden bg-linear-to-br from-verde-from to-verde-to">
        <Circulos lado="esquerda" />
        <div className="container-page grid items-center gap-8 py-section lg:grid-cols-12">
          <div className="lg:col-span-7">
            <h2 className="text-2xl font-bold tracking-tight text-white sm:text-3xl">
              Prefere sem o assistente?
            </h2>
            <p className="mt-3 max-w-xl text-lg text-white/90">
              Faça o pedido pelo formulário, acompanhe com o protocolo e o
              código, ou fale com o atendimento.
            </p>
          </div>
          <div className="flex flex-col items-start gap-4 lg:col-span-5 lg:items-end">
            <div className="flex flex-wrap gap-3 lg:justify-end">
              <Link href="/solicitar" className={BOTAO_CLARO}>
                Fazer um pedido
                <Icone nome="seta" className="size-4" />
              </Link>
              <Link href="/acompanhar" className={BOTAO_CONTORNO}>
                Acompanhar pedido
              </Link>
            </div>
            <p className="flex items-center gap-2 text-white/90">
              <Icone nome="canal" className="size-5" />
              Telefone e WhatsApp:
              <strong className="font-semibold text-white">{TELEFONE}</strong>
            </p>
          </div>
        </div>
      </section>
    </>
  );
}
