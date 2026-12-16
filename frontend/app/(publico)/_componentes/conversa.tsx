'use client';

import Link from 'next/link';
import { usePathname } from 'next/navigation';
import { useEffect, useId, useRef, useState } from 'react';

import { dataHora } from '@/core/lib/formatos';
import { LinkExterno, Pill } from '@/core/publico/blocos';
import { classeBotao, CONTROLE, DICA, ROTULO } from '@/core/publico/estilos';
import { destinoDoPedido } from '@/core/publico/links';
import { type Orientacao, PERGUNTA_MAXIMO } from '@/features/orientacao/tipos';
import { viraPedido } from '@/features/servicos/tipos';
import {
  complementarPedidoNaConversa,
  consultarPedidoNoChat,
} from '@/features/solicitacoes/acoes';
import {
  type Andamento,
  type PedidoRegistrado,
  ROTULO_ETAPA,
  TOM_ETAPA,
} from '@/features/solicitacoes/tipos';

import { type Mensagem, useAssistente } from './assistente-do-site';
import { AvatarAssistente } from './avatar-assistente';
import { FormularioComplementacao } from './complementacao';
import { ConsultaPedido } from './consulta-pedido';
import { PedidoNaConversa, type ServicoDoPedido } from './pedido-na-conversa';
import { PerguntaFalada } from './pergunta-falada';

/** O formulário do pedido para onde a conversa manda: o da conta, se ela corre dentro da área. */
function useFormularioDoPedido(): (codigo?: string) => string {
  const destino = destinoDoPedido(usePathname());
  return (codigo) => (codigo ? `${destino}?servico=${codigo}` : destino);
}

/** As falas da pessoa antes da resposta `ate`, na ordem em que escreveu. */
const palavrasAte = (mensagens: Mensagem[], ate: number) =>
  mensagens
    .slice(0, ate)
    .flatMap((m) => (m.papel === 'cidadao' ? [m.texto] : []))
    .join('\n\n');

function Fontes({ orientacao }: { orientacao: Orientacao }) {
  if (orientacao.fontes.length === 0) return null;
  return (
    <div className="mt-4 border-t border-border pt-3">
      <p className="text-sm font-semibold text-text-muted">Com base em</p>
      <ul className="mt-1 space-y-2 text-sm">
        {orientacao.fontes.map((f) => (
          <li key={f.documento}>
            <LinkExterno href={f.url}>{f.titulo}</LinkExterno>
            {f.lugares.length > 0 && (
              <span className="text-text-muted"> · {f.lugares.join(', ')}</span>
            )}
            {f.trechos.length > 0 && (
              <details className="group mt-1">
                <summary className="cursor-pointer text-text-muted underline-offset-2 hover:underline">
                  Ver o que o documento diz
                </summary>
                <ul className="mt-2 space-y-2">
                  {f.trechos.map((t) => (
                    <li key={t.texto}>
                      <blockquote className="border-l-2 border-accent pl-3 text-pretty text-text-strong">
                        “{t.texto}”
                      </blockquote>
                      {t.lugar && (
                        <p className="mt-0.5 pl-3.5 text-xs text-text-muted">
                          {t.lugar}
                        </p>
                      )}
                    </li>
                  ))}
                </ul>
              </details>
            )}
          </li>
        ))}
      </ul>
      <p className={`mt-2 ${DICA}`}>
        Os trechos são copiados do documento oficial; um programa confere que
        cada um está lá antes de a resposta aparecer.
      </p>
    </div>
  );
}

/** Para onde a resposta leva. Com o catálogo, o pedido abre na própria conversa (`aoPedir`). */
function Caminhos({
  orientacao,
  aoPedir,
  aoConsultar,
}: {
  orientacao: Orientacao;
  aoPedir?: () => void;
  /** Abre a consulta por protocolo e código na conversa, como no assunto "andamento". */
  aoConsultar: () => void;
}) {
  const { situacao, servico } = orientacao;
  const formulario = useFormularioDoPedido();
  if (situacao !== 'respondida' && situacao !== 'sem_base') return null;
  if (aoPedir && (!servico || viraPedido(servico.codigo)))
    return (
      <button type="button" onClick={aoPedir} className={classeBotao('ghost')}>
        {servico ? `Pedir aqui: ${servico.nome}` : 'Fazer um pedido aqui'}
      </button>
    );
  return (
    <>
      {servico && viraPedido(servico.codigo) && (
        <Link
          href={formulario(servico.codigo)}
          className={classeBotao('ghost')}
        >
          Pedir: {servico.nome}
        </Link>
      )}
      {servico && !viraPedido(servico.codigo) && (
        <button
          type="button"
          onClick={aoConsultar}
          className={classeBotao('ghost')}
        >
          Consultar o meu pedido aqui
        </button>
      )}
      {!servico && situacao === 'sem_base' && (
        <Link href={formulario()} className={classeBotao('ghost')}>
          Fazer um pedido
        </Link>
      )}
    </>
  );
}

/**
 * O pedido do cidadão, lido pela mesma consulta da página Acompanhar. Se ele espera
 * complementação, a resposta vai daqui mesmo, com o protocolo e o código desta consulta.
 */
function Pedido({
  andamento,
  pedido,
}: {
  andamento: Andamento;
  pedido: PedidoRegistrado;
}) {
  const atualizado = andamento.etapas.at(-1)?.em ?? andamento.criadaEm;
  const pendencias = andamento.pendencias.length;
  return (
    <div className="space-y-2">
      <p className="flex flex-wrap items-center gap-2 text-text-strong">
        Pedido <strong className="font-bold">{andamento.protocolo}</strong>
        <Pill tom={TOM_ETAPA[andamento.etapa]}>
          {ROTULO_ETAPA[andamento.etapa]}
        </Pill>
      </p>
      <p className={DICA}>Última atualização em {dataHora(atualizado)}.</p>
      {andamento.resposta && (
        <p className="text-text-strong">O MTPrev já respondeu ao seu pedido.</p>
      )}
      {pendencias > 0 && (
        <div className="rounded-card bg-surface-muted px-4 py-3">
          <p className="text-sm font-semibold text-text-strong">
            {pendencias === 1
              ? 'O MTPrev pediu uma informação'
              : `O MTPrev pediu ${pendencias} informações`}
          </p>
          <ul className="mt-1 list-disc space-y-0.5 pl-5 text-sm text-text-strong">
            {andamento.pendencias.map((p, i) => (
              <li key={`${p}-${i}`}>{p}</li>
            ))}
          </ul>
        </div>
      )}
      {andamento.etapa === 'aguardando_complementacao' && (
        <div className="border-t border-border pt-4">
          <p className="mb-3 text-text-strong">
            Você pode responder aqui mesmo. Quando enviar, o pedido volta para
            análise.
          </p>
          <FormularioComplementacao
            acao={complementarPedidoNaConversa}
            emCartao={false}
            pedido={pedido}
          />
        </div>
      )}
      <Link href="/acompanhar" className={classeBotao('ghost')}>
        Ver o pedido completo
      </Link>
    </div>
  );
}

function Resposta({
  id,
  mensagem,
  chavePedido,
  orientacao,
  servicos,
  palavras,
}: {
  id: string;
  mensagem: number;
  chavePedido: string;
  orientacao: Orientacao;
  servicos: readonly ServicoDoPedido[];
  /** O que a pessoa escreveu até esta resposta: o começo do texto do pedido. */
  palavras: string;
}) {
  const [pedindo, setPedindo] = useState(false);
  const [consultando, setConsultando] = useState(
    orientacao.situacao === 'andamento',
  );
  const [peloBotao, setPeloBotao] = useState(false);
  const comCatalogo = servicos.length > 0;
  const { servico } = orientacao;
  const formulario = useFormularioDoPedido();
  return (
    <div className="max-w-prose rounded-card border border-border bg-surface p-5 shadow-card">
      <p className="mb-3 flex items-center gap-2.5 text-sm font-semibold text-text-muted">
        <AvatarAssistente tamanho="p" />
        Assistente virtual
      </p>
      <p className="whitespace-pre-line text-text-strong">{orientacao.texto}</p>
      <Fontes orientacao={orientacao} />
      {consultando && (
        <div className="mt-4 border-t border-border pt-4">
          <ConsultaPedido
            prefixo={`conversa-${id}`}
            focar={peloBotao}
            acao={consultarPedidoNoChat}
            resultado={(andamento, pedido) => (
              <Pedido andamento={andamento} pedido={pedido} />
            )}
          />
        </div>
      )}
      {pedindo && comCatalogo ? (
        <div className="mt-4 border-t border-border pt-4">
          <PedidoNaConversa
            mensagem={mensagem}
            chave={chavePedido}
            servicos={servicos}
            servicoInicial={
              servico && viraPedido(servico.codigo) ? servico.codigo : ''
            }
            textoInicial={palavras}
            focar={peloBotao}
          />
        </div>
      ) : (
        <div className="mt-4 flex flex-wrap gap-3 empty:hidden">
          {orientacao.situacao === 'pedido' && comCatalogo ? (
            <button
              type="button"
              onClick={() => {
                setPeloBotao(true);
                setPedindo(true);
              }}
              className={classeBotao()}
            >
              Começar o pedido
            </button>
          ) : orientacao.situacao === 'pedido' ? (
            // Sem o catálogo, o cartão não sabe os serviços: o pedido segue pelo formulário.
            <Link href={formulario(servico?.codigo)} className={classeBotao()}>
              Abrir o formulário do pedido
            </Link>
          ) : (
            !consultando && (
              <Caminhos
                orientacao={orientacao}
                aoConsultar={() => {
                  setPeloBotao(true);
                  setConsultando(true);
                }}
                aoPedir={
                  comCatalogo
                    ? () => {
                        setPeloBotao(true);
                        setPedindo(true);
                      }
                    : undefined
                }
              />
            )
          )}
        </div>
      )}
    </div>
  );
}

/**
 * A conversa com o assistente: na página Dúvidas e no chat flutuante do site. `compacta` é a
 * versão do painel flutuante, com a caixa de pergunta menor.
 */
export function Conversa({
  sugestoes,
  servicos,
  compacta = false,
  ativa = true,
}: {
  sugestoes: readonly string[];
  /** Os serviços que viram pedido; vazio, o pedido segue pelo formulário do site. */
  servicos: readonly ServicoDoPedido[];
  /** Altura de quem a contém: só a conversa rola, e a pergunta fica presa embaixo. */
  compacta?: boolean;
  /** Falso enquanto está escondida (o chat flutuante fechado): não rola o que ninguém vê. */
  ativa?: boolean;
}) {
  // A conversa pode estar no HTML em dois lugares ao mesmo tempo: os ids não se repetem.
  const id = useId();
  const { mensagens, pensando, erro, pergunta, setPergunta, enviar } =
    useAssistente();
  const rolagem = useRef<HTMLDivElement>(null);
  const fim = useRef<HTMLDivElement>(null);
  const respostaNova = useRef<HTMLDivElement>(null);
  const ultima = mensagens.at(-1);

  // Resposta nova: vai ao começo dela, não ao fim; numa resposta longa, quem lê cairia nas
  // fontes e teria de subir para achar onde começa. Enquanto espera, mostra o aviso. Compacta,
  // rola só a caixa da conversa: a página fica onde está.
  useEffect(() => {
    if (!ativa) return;
    const alvo = pensando
      ? fim.current
      : ultima?.papel === 'assistente'
        ? respostaNova.current
        : null;
    if (!alvo) return;
    const caixa = rolagem.current;
    if (caixa)
      caixa.scrollTo({
        top: pensando ? caixa.scrollHeight : alvo.offsetTop - 16,
        behavior: 'smooth',
      });
    else
      alvo.scrollIntoView({
        block: pensando ? 'nearest' : 'start',
        behavior: 'smooth',
      });
  }, [ultima, pensando, ativa]);

  const registro = (
    <div
      role="log"
      aria-live="polite"
      aria-label="Conversa com o assistente virtual"
      className="space-y-4"
    >
      {mensagens.map((m, i) =>
        m.papel === 'cidadao' ? (
          <div key={m.id} className="flex justify-end">
            <p className="max-w-prose rounded-card bg-primary-tint px-4 py-3 whitespace-pre-line text-text-strong">
              <span className="sr-only">Você: </span>
              {m.texto}
            </p>
          </div>
        ) : (
          <div
            key={m.id}
            ref={m === ultima ? respostaNova : undefined}
            className="scroll-mt-4"
          >
            <Resposta
              id={`${id}-${m.id}`}
              mensagem={m.id}
              chavePedido={m.chavePedido}
              orientacao={m.orientacao}
              servicos={servicos}
              palavras={palavrasAte(mensagens, i)}
            />
          </div>
        ),
      )}
      {pensando && (
        <p
          className="flex items-center gap-3 rounded-card border border-border bg-surface px-5 py-4 font-semibold text-text-strong"
          aria-busy="true"
        >
          <span
            aria-hidden="true"
            className="size-5 shrink-0 rounded-full border-2 border-border border-t-primary motion-safe:animate-spin"
          />
          O assistente está consultando os documentos. Isso leva alguns
          segundos.
        </p>
      )}
    </div>
  );
  const inicio = mensagens.length === 0 && (
    <div className={compacta ? '' : 'mb-6'}>
      <p className={ROTULO}>Experimente perguntar</p>
      <ul className="mt-2 flex flex-wrap gap-3">
        {sugestoes.map((s) => (
          <li key={s}>
            <button
              type="button"
              onClick={() => enviar(s)}
              className={`min-h-12 rounded-pill border border-border bg-surface px-4 py-2.5 text-left text-text-strong hover:border-primary ${compacta ? 'text-sm' : 'text-base'}`}
            >
              {s}
            </button>
          </li>
        ))}
      </ul>
    </div>
  );
  const formulario = (
    <form
      className={compacta ? '' : 'mt-6'}
      onSubmit={(e) => {
        e.preventDefault();
        enviar(pergunta);
      }}
    >
      <label htmlFor={`${id}-pergunta`} className={ROTULO}>
        Sua pergunta
      </label>
      <p id={`${id}-dica`} className={DICA}>
        {compacta
          ? 'Escreva ou fale. Não informe CPF, telefone nem outros dados pessoais.'
          : 'Escreva ou fale, como preferir. Não informe CPF, telefone nem outros dados pessoais: para tirar dúvidas, eles não são necessários.'}
      </p>
      <textarea
        id={`${id}-pergunta`}
        rows={compacta ? 2 : 3}
        maxLength={PERGUNTA_MAXIMO}
        value={pergunta}
        onChange={(e) => setPergunta(e.target.value)}
        onKeyDown={(e) => {
          if (e.key === 'Enter' && !e.shiftKey && !e.nativeEvent.isComposing) {
            e.preventDefault();
            enviar(pergunta);
          }
        }}
        aria-invalid={Boolean(erro)}
        aria-describedby={erro ? `${id}-dica ${id}-erro` : `${id}-dica`}
        className={`mt-1.5 ${CONTROLE}`}
      />
      {erro && (
        <p
          id={`${id}-erro`}
          role="alert"
          className="mt-1.5 text-sm font-semibold text-danger"
        >
          {erro}
        </p>
      )}
      <div className="mt-3 flex flex-wrap items-center gap-3">
        <button type="submit" disabled={pensando} className={classeBotao()}>
          {pensando ? 'Aguarde…' : 'Perguntar'}
        </button>
        <PerguntaFalada
          ocupado={pensando}
          // O que já estava escrito vai junto: falar não apaga o rascunho.
          aoEntender={(falado) =>
            enviar([pergunta.trim(), falado].filter(Boolean).join('\n'))
          }
        />
      </div>
    </form>
  );

  // Compacta (o chat flutuante): só a conversa rola; a pergunta fica presa no rodapé.
  if (compacta)
    return (
      <div className="flex min-h-0 flex-1 flex-col">
        <div
          ref={rolagem}
          className="relative min-h-0 flex-1 space-y-4 overflow-y-auto overscroll-contain px-4 py-4"
        >
          {inicio}
          {registro}
          <div ref={fim} />
        </div>
        <div className="border-t border-border px-4 py-3">{formulario}</div>
      </div>
    );

  return (
    <div className="max-w-3xl">
      {registro}
      <div ref={fim} />
      {inicio}
      {formulario}
    </div>
  );
}
