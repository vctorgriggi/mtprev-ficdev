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
import type { PedidoRegistrado } from '@/features/solicitacoes/tipos';
import { TEXTO_MAXIMO } from '@/features/solicitacoes/validacao';

import { useAssistente } from './assistente-do-site';
import { CampoArquivos } from './campo-arquivos';
import { GuardarDados } from './guardar-dados';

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
      <GuardarDados protocolo={pedido.protocolo} codigo={pedido.codigo} />
      <Link href={ACOMPANHAR} className={classeBotao('ghost')}>
        Ver o pedido
      </Link>
    </div>
  );
}

function RegistradoNaConta({ protocolo }: { protocolo: string }) {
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
          {protocolo}
        </p>
      </div>
      <p className="text-pretty text-text-strong">
        Ele está em Meus pedidos, sem código de acompanhamento. Um servidor do
        MTPrev analisa e responde por escrito.
      </p>
      <Link href={caminhoDoPedido(protocolo)} className={classeBotao('ghost')}>
        Ver o pedido
      </Link>
    </div>
  );
}

/**
 * O pedido feito na conversa. O assistente só sugere o serviço; o texto parte das palavras da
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
  const [cpf, setCpf] = useState('');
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
  if (feito) return <RegistradoNaConta protocolo={feito.meuPedido} />;
  // O registro chega um render antes do efeito que o guarda: sem isto, o formulário voltaria
  // por um instante.
  if (estado.registrado) return <Registrado pedido={estado.registrado} />;
  if (estado.meuPedido)
    return <RegistradoNaConta protocolo={estado.meuPedido} />;

  const erros = estado.erros ?? {};
  const borda = (campo: keyof typeof erros) =>
    erros[campo] ? CONTROLE_ERRO : '';
  const documentos = servicos.find((s) => s.codigo === servico)?.documentos;

  return (
    <form action={enviar} noValidate className="space-y-5">
      <input type="hidden" name="chave" value={chave} />
      {estado.erro && (
        <Aviso tom="erro" titulo="O pedido não foi enviado" id={`${id}-envio`}>
          <p>{estado.erro}</p>
        </Aviso>
      )}

      <div>
        <label htmlFor={`${id}-servico`} className={ROTULO}>
          Serviço
        </label>
        <select
          ref={primeiro}
          id={`${id}-servico`}
          name="servico"
          value={servico}
          onChange={(e) => setServico(e.target.value)}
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
          <div className="mt-3 rounded-card bg-surface-muted px-4 py-3">
            <p className="text-sm font-semibold text-text-strong">
              Documentos que o MTPrev pede para este serviço
            </p>
            <ul className="mt-1 list-disc space-y-0.5 pl-5 text-sm text-text-strong">
              {documentos.map((d) => (
                <li key={d}>{d}</li>
              ))}
            </ul>
            <p className={`mt-2 ${DICA}`}>
              Anexe os que tiver. Se faltar algum, o MTPrev pede depois.
            </p>
          </div>
        )}
      </div>

      <div>
        <label htmlFor={`${id}-texto`} className={ROTULO}>
          O que você precisa?
        </label>
        <p id={`${id}-texto-dica`} className={DICA}>
          Começa com o que você escreveu na conversa. Ajuste se quiser.
        </p>
        <textarea
          id={`${id}-texto`}
          name="texto"
          rows={4}
          maxLength={TEXTO_MAXIMO}
          value={texto}
          onChange={(e) => setTexto(e.target.value)}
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

      {!naArea && (
        <div>
          <label htmlFor={`${id}-cpf`} className={ROTULO}>
            CPF <span className="font-normal text-text-muted">(opcional)</span>
          </label>
          <p id={`${id}-cpf-dica`} className={DICA}>
            Vai só para o pedido, não para o assistente. Ajuda o servidor a
            achar o seu cadastro; não liga o pedido a uma conta.
          </p>
          <input
            id={`${id}-cpf`}
            name="cpf"
            inputMode="numeric"
            autoComplete="off"
            value={cpf}
            onChange={(e) => setCpf(e.target.value)}
            aria-invalid={Boolean(erros.cpf)}
            aria-describedby={
              erros.cpf ? `${id}-cpf-dica ${id}-cpf-erro` : `${id}-cpf-dica`
            }
            className={`mt-1.5 max-w-xs ${CONTROLE} ${borda('cpf')}`}
          />
          <ErroDoCampo id={`${id}-cpf-erro`} texto={erros.cpf} />
        </div>
      )}

      <CampoArquivos rotulo="Documentos" recusasDoServidor={estado.recusas} />

      <button type="submit" disabled={enviando} className={classeBotao()}>
        {enviando ? 'Enviando…' : 'Enviar pedido'}
      </button>
    </form>
  );
}
