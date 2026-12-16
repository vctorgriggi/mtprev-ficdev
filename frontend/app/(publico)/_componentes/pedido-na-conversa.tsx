'use client';

import Link from 'next/link';
import { usePathname } from 'next/navigation';
import { useActionState, useEffect, useId, useRef, useState } from 'react';

import { Aviso, ErroDoCampo } from '@/core/publico/blocos';
import {
  classeBotao,
  CONTROLE,
  CONTROLE_ERRO,
  DICA,
  ROTULO,
} from '@/core/publico/estilos';
import { naAreaDoSegurado } from '@/core/publico/links';
import { registrarMeuPedidoNaConversa } from '@/features/segurado/acoes';
import { caminhoDoPedido } from '@/features/segurado/tipos';
import { ACOMPANHAR } from '@/features/servicos/tipos';
import {
  type EstadoPedidoNaConversa,
  registrarPedidoNaConversa,
} from '@/features/solicitacoes/acoes';
import { EXTENSOES_DOCUMENTOS } from '@/features/solicitacoes/anexos';
import type {
  MeuPedidoRegistrado,
  PedidoRegistrado,
} from '@/features/solicitacoes/tipos';
import { TEXTO_MAXIMO } from '@/features/solicitacoes/validacao';

import { useAssistente } from './assistente-do-site';
import { CampoArquivos } from './campo-arquivos';
import { GravadorDeAudio, type SituacaoDoGravador } from './gravador-audio';
import { GuardarDados } from './guardar-dados';
import { CampoWhatsapp, SituacaoDoWhatsapp } from './whatsapp-do-pedido';

type Passo = 1 | 2 | 3;
const TITULO: Record<Passo, string> = {
  1: 'O que separar',
  2: 'Conte o seu caso',
  3: 'Anexe e envie',
};

/** O que o cartão precisa de cada serviço: o nome e os documentos que a ficha oficial lista. */
export interface ServicoDoPedido {
  codigo: string;
  nome: string;
  documentos: string[];
}

function Registrado({ pedido }: { pedido: PedidoRegistrado }) {
  const titulo = useRef<HTMLParagraphElement>(null);
  // Quem enviou pelo teclado sai do botão, que some: o foco vai para a confirmação.
  useEffect(() => titulo.current?.focus(), []);
  return (
    <div className="space-y-3">
      <p
        ref={titulo}
        tabIndex={-1}
        className="font-bold text-text-strong outline-none"
      >
        Pedido registrado.
      </p>
      <dl className="grid gap-3 sm:grid-cols-2">
        <div>
          <dt className="text-sm font-semibold text-text-muted">Protocolo</dt>
          <dd className="font-mono text-lg font-bold text-text-strong">
            {pedido.protocolo}
          </dd>
        </div>
        <div>
          <dt className="text-sm font-semibold text-text-muted">
            Código de acompanhamento
          </dt>
          <dd className="font-mono text-lg font-bold text-text-strong">
            {pedido.codigo}
          </dd>
        </div>
      </dl>
      <p className="text-pretty text-text-strong">
        Guarde os dois: com eles você acompanha o pedido pelo site. Um servidor
        do MTPrev analisa e responde por escrito.
      </p>
      <SituacaoDoWhatsapp aviso={pedido.avisoNoWhatsapp} />
      <GuardarDados protocolo={pedido.protocolo} codigo={pedido.codigo} />
      <Link href={ACOMPANHAR} className={classeBotao('ghost')}>
        Ver o pedido
      </Link>
    </div>
  );
}

function RegistradoNaConta({ pedido }: { pedido: MeuPedidoRegistrado }) {
  const titulo = useRef<HTMLParagraphElement>(null);
  useEffect(() => titulo.current?.focus(), []);
  return (
    <div className="space-y-3">
      <p
        ref={titulo}
        tabIndex={-1}
        className="font-bold text-text-strong outline-none"
      >
        Pedido registrado na sua conta.
      </p>
      <div>
        <p className="text-sm font-semibold text-text-muted">Protocolo</p>
        <p className="font-mono text-lg font-bold text-text-strong">
          {pedido.protocolo}
        </p>
      </div>
      <p className="text-pretty text-text-strong">
        Ele está em Meus pedidos, sem código de acompanhamento. Um servidor do
        MTPrev analisa e responde por escrito.
      </p>
      <SituacaoDoWhatsapp aviso={pedido.avisoNoWhatsapp} />
      <Link
        href={caminhoDoPedido(pedido.protocolo)}
        className={classeBotao('ghost')}
      >
        Ver o pedido
      </Link>
    </div>
  );
}

/**
 * O pedido feito na conversa, um passo por vez. O assistente só sugere o serviço; o texto parte das palavras da
 * própria pessoa, e quem registra é o clique dela, pela mesma ação do formulário do site.
 */
export function PedidoNaConversa({
  mensagem,
  chave,
  servicos,
  servicoInicial,
  textoInicial,
  focar = false,
}: {
  /** A resposta do assistente de onde o cartão saiu. */
  mensagem: number;
  /** Da resposta, não do cartão: a mesma nas duas cópias da conversa, e o reenvio não duplica. */
  chave: string;
  servicos: readonly ServicoDoPedido[];
  servicoInicial: string;
  textoInicial: string;
  /** Aberto por um botão, que some: o foco vai para o primeiro campo, e não para a página. */
  focar?: boolean;
}) {
  const id = useId();
  const primeiro = useRef<HTMLSelectElement>(null);
  useEffect(() => {
    if (focar) primeiro.current?.focus();
  }, [focar]);
  // O cookie da área só vai a `/minha-area`: lá dentro, o pedido sai pela conta. Fixado ao abrir,
  // para o cartão não trocar de destino se a pessoa mudar de página com ele aberto.
  const caminho = usePathname();
  const [naArea] = useState(() => naAreaDoSegurado(caminho));
  const [estado, enviar, enviando] = useActionState<
    EstadoPedidoNaConversa,
    FormData
  >(naArea ? registrarMeuPedidoNaConversa : registrarPedidoNaConversa, {});
  // Controlados: o React limpa o formulário depois de cada envio, e um erro de validação não
  // pode apagar o que a pessoa escreveu.
  const [servico, setServico] = useState(servicoInicial);
  const [texto, setTexto] = useState(textoInicial);
  const [passo, setPasso] = useState<Passo>(1);
  const [separados, setSeparados] = useState<string[]>([]);
  const [gravador, setGravador] = useState<SituacaoDoGravador>('vazio');
  const [falta, setFalta] = useState<string | null>(null);
  // Passo novo: quem usa teclado ou leitor de tela começa pelo título dele.
  const titulo = useRef<HTMLParagraphElement>(null);
  const trocou = useRef(false);
  useEffect(() => {
    if (trocou.current) titulo.current?.focus();
  }, [passo]);
  // A recusa do servidor leva ao passo do campo que ela aponta.
  const [respondido, setRespondido] = useState(estado);
  const [envios, setEnvios] = useState(0);
  if (estado !== respondido) {
    setRespondido(estado);
    setEnvios((n) => n + 1);
    if (estado.erros?.servico) setPasso(1);
    else if (estado.erros?.texto) setPasso(2);
  }
  const { pedidos, guardarPedido } = useAssistente();
  useEffect(() => {
    if (estado.registrado)
      guardarPedido(mensagem, { registrado: estado.registrado });
    else if (estado.meuPedido)
      guardarPedido(mensagem, { meuPedido: estado.meuPedido });
  }, [estado, mensagem, guardarPedido]);

  const feito = pedidos[mensagem];
  if (feito && 'registrado' in feito)
    return <Registrado pedido={feito.registrado} />;
  if (feito) return <RegistradoNaConta pedido={feito.meuPedido} />;
  // O registro chega um render antes do efeito que o guarda: sem isto, o formulário voltaria
  // por um instante.
  if (estado.registrado) return <Registrado pedido={estado.registrado} />;
  if (estado.meuPedido) return <RegistradoNaConta pedido={estado.meuPedido} />;

  const erros = estado.erros ?? {};
  const borda = (campo: keyof typeof erros) =>
    erros[campo] ? CONTROLE_ERRO : '';
  const documentos = servicos.find((s) => s.codigo === servico)?.documentos;
  const faltam = documentos?.filter((d) => !separados.includes(d)) ?? [];

  function irPara(proximo: Passo) {
    setFalta(null);
    setPasso(proximo);
    trocou.current = true;
  }
  function continuar() {
    if (passo === 1 && !servico) return setFalta('Escolha o serviço.');
    if (passo === 2 && !texto.trim() && gravador !== 'gravado')
      return setFalta('Conte o que você precisa, por escrito ou por áudio.');
    irPara(passo === 1 ? 2 : 3);
  }

  return (
    <form action={enviar} noValidate className="space-y-5">
      <input type="hidden" name="chave" value={chave} />
      <div>
        <p className="text-sm font-semibold text-text-muted">
          Passo {passo} de 3
        </p>
        <p
          ref={titulo}
          tabIndex={-1}
          className="font-bold text-text-strong outline-none"
        >
          {TITULO[passo]}
        </p>
      </div>
      {estado.erro && (
        <Aviso tom="erro" titulo="O pedido não foi enviado" id={`${id}-envio`}>
          <p>{estado.erro}</p>
        </Aviso>
      )}

      {/* Os passos ficam todos no formulário, escondidos: o envio leva os campos dos três. */}
      {/* Depois do envio o React limpa o formulário, e o `select` e as caixas voltam ao valor da
          montagem, mesmo controlados: a chave os monta de novo com o que a pessoa escolheu. */}
      <div key={envios} hidden={passo !== 1}>
        <label htmlFor={`${id}-servico`} className={ROTULO}>
          Serviço
        </label>
        <select
          ref={primeiro}
          id={`${id}-servico`}
          name="servico"
          value={servico}
          onChange={(e) => {
            setServico(e.target.value);
            setSeparados([]);
            setFalta(null);
          }}
          aria-invalid={Boolean(erros.servico)}
          aria-describedby={erros.servico ? `${id}-servico-erro` : undefined}
          className={`mt-1.5 ${CONTROLE} ${borda('servico')}`}
        >
          <option value="">Escolha o serviço</option>
          {servicos.map((s) => (
            <option key={s.codigo} value={s.codigo}>
              {s.nome}
            </option>
          ))}
          <option value="OUTROS">Outro assunto</option>
        </select>
        <ErroDoCampo id={`${id}-servico-erro`} texto={erros.servico} />
        {documentos && documentos.length > 0 && (
          <fieldset className="mt-4 rounded-card bg-surface-muted px-4 py-3">
            <legend className="sr-only">Documentos que você já tem</legend>
            <p
              aria-hidden="true"
              className="text-sm font-semibold text-text-strong"
            >
              Marque o que você já tem
            </p>
            <ul className="mt-2 space-y-2 text-sm text-text-strong">
              {documentos.map((d) => (
                <li key={d}>
                  <label className="flex items-start gap-2.5">
                    <input
                      type="checkbox"
                      checked={separados.includes(d)}
                      onChange={(e) =>
                        setSeparados((atual) =>
                          e.target.checked
                            ? [...atual, d]
                            : atual.filter((x) => x !== d),
                        )
                      }
                      className="mt-0.5 size-5 shrink-0 accent-primary"
                    />
                    {d}
                  </label>
                </li>
              ))}
            </ul>
            <p className={`mt-3 ${DICA}`}>
              É só para você se organizar. Nem todos valem para todo caso, e o
              que faltar o MTPrev pede depois.
            </p>
          </fieldset>
        )}
      </div>

      <div hidden={passo !== 2} className="space-y-5">
        <div>
          <label htmlFor={`${id}-texto`} className={ROTULO}>
            O que você precisa?
          </label>
          <p id={`${id}-texto-dica`} className={DICA}>
            Começa com o que você contou na conversa. Ajuste se quiser: é isto
            que o servidor do MTPrev vai ler.
          </p>
          <textarea
            id={`${id}-texto`}
            name="texto"
            rows={4}
            maxLength={TEXTO_MAXIMO}
            value={texto}
            onChange={(e) => {
              setTexto(e.target.value);
              setFalta(null);
            }}
            aria-invalid={Boolean(erros.texto)}
            aria-describedby={
              erros.texto
                ? `${id}-texto-dica ${id}-texto-erro`
                : `${id}-texto-dica`
            }
            className={`mt-1.5 ${CONTROLE} ${borda('texto')}`}
          />
          <ErroDoCampo id={`${id}-texto-erro`} texto={erros.texto} />
        </div>
        <GravadorDeAudio aoMudar={setGravador} />
      </div>

      <div hidden={passo !== 3} className="space-y-5">
        <CampoArquivos
          rotulo="Documentos"
          extensoes={EXTENSOES_DOCUMENTOS}
          recusasDoServidor={estado.recusas}
          jaAnexados={gravador === 'gravado' ? 1 : 0}
        />
        {faltam.length > 0 && faltam.length < (documentos?.length ?? 0) && (
          <div className="text-sm text-text-strong">
            <p className="font-semibold">Você ainda não marcou:</p>
            <ul className="mt-1 list-disc space-y-0.5 pl-5">
              {faltam.map((d) => (
                <li key={d}>{d}</li>
              ))}
            </ul>
            <p className={`mt-1 ${DICA}`}>
              Se algum deles vale para o seu caso, pode enviar assim mesmo: o
              MTPrev pede depois.
            </p>
          </div>
        )}
        <CampoWhatsapp erro={erros.whatsapp} />
      </div>

      {falta && (
        <p role="alert" className="text-sm font-semibold text-danger">
          {falta}
        </p>
      )}
      <div className="flex flex-wrap gap-3">
        {/* As chaves impedem o React de virar "Continuar" em "Enviar" no mesmo botão, e o clique
            de um valer para o outro. */}
        {passo === 3 ? (
          <button
            key="enviar"
            type="submit"
            disabled={enviando}
            className={classeBotao()}
          >
            {enviando ? 'Enviando…' : 'Enviar pedido'}
          </button>
        ) : (
          <button
            key="continuar"
            type="button"
            onClick={continuar}
            disabled={gravador === 'gravando'}
            className={classeBotao()}
          >
            {gravador === 'gravando' ? 'Pare a gravação' : 'Continuar'}
          </button>
        )}
        {passo > 1 && (
          <button
            type="button"
            onClick={() => irPara(passo === 3 ? 2 : 1)}
            disabled={enviando || gravador === 'gravando'}
            className={classeBotao('ghost')}
          >
            Voltar
          </button>
        )}
      </div>
    </form>
  );
}
