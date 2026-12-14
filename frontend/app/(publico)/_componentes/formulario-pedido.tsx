'use client';

import Link from 'next/link';
import { useActionState, useState } from 'react';

import { Aviso, ErroDoCampo } from '@/core/publico/blocos';
import {
  classeBotao,
  CONTROLE,
  CONTROLE_ERRO,
  DICA,
  ROTULO,
} from '@/core/publico/estilos';
import type { EstadoPedido } from '@/features/solicitacoes/acoes';
import {
  ANEXOS_POR_PEDIDO,
  enumerar,
  EXTENSOES_AUDIO,
  EXTENSOES_DOCUMENTOS,
  LIMITE_POR_ANEXO,
  NOMES_DOCUMENTOS,
} from '@/features/solicitacoes/anexos';
import { GRAVACAO_MAXIMA_S } from '@/features/solicitacoes/gravacao';
import { TEXTO_MAXIMO } from '@/features/solicitacoes/validacao';

import { CampoArquivos } from './campo-arquivos';
import { GravadorDeAudio, type SituacaoDoGravador } from './gravador-audio';

interface Opcao {
  codigo: string;
  nome: string;
}

/**
 * O pedido, no portal e na área do segurado. Na área o vínculo vem da sessão, e o campo de CPF
 * some (`comCpf`).
 */
export function FormularioPedido({
  acao,
  comCpf,
  servicos,
  servicoInicial,
  chave,
}: {
  acao: (anterior: EstadoPedido, form: FormData) => Promise<EstadoPedido>;
  comCpf: boolean;
  servicos: Opcao[];
  servicoInicial: string;
  chave: string;
}) {
  const [estado, enviar, enviando] = useActionState<EstadoPedido, FormData>(
    acao,
    {},
  );
  const [gravador, setGravador] = useState<SituacaoDoGravador>('vazio');
  const [servico, setServico] = useState(servicoInicial);
  const erros = estado.erros ?? {};
  const borda = (campo: keyof typeof erros) =>
    erros[campo] ? CONTROLE_ERRO : '';

  return (
    <form action={enviar} noValidate className="max-w-2xl space-y-6">
      <input type="hidden" name="chave" value={chave} />
      {estado.erro && (
        <Aviso tom="erro" titulo="O pedido não foi enviado" id="erro-envio">
          <p>{estado.erro}</p>
        </Aviso>
      )}

      <div>
        <label htmlFor="servico" className={ROTULO}>
          Serviço
        </label>
        <select
          // Depois do envio o React limpa o formulário, e o `select` volta ao `defaultValue`
          // da montagem, mesmo controlado: a chave o monta de novo com o serviço devolvido.
          key={estado.campos?.servico ?? servicoInicial}
          id="servico"
          name="servico"
          defaultValue={estado.campos?.servico ?? servicoInicial}
          onChange={(e) => setServico(e.target.value)}
          aria-invalid={Boolean(erros.servico)}
          aria-describedby={erros.servico ? 'servico-erro' : undefined}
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
        {servico === 'MTP02' && (
          <p className={`mt-1.5 ${DICA}`}>
            Para uma estimativa na hora, use o{' '}
            <Link href="/simulador" className="link-texto">
              simulador
            </Link>
            . Aqui você pede a simulação oficial, feita pelo MTPrev.
          </p>
        )}
        <ErroDoCampo id="servico-erro" texto={erros.servico} />
      </div>

      <fieldset className="space-y-5 rounded-card border border-border bg-surface p-5">
        <legend className="px-1 text-sm font-semibold text-text">
          Descrição do pedido{' '}
          <span className="font-normal text-text-muted">
            (preencha o texto, o áudio ou os dois)
          </span>
        </legend>

        <div>
          <label htmlFor="texto" className={ROTULO}>
            O que você precisa?
          </label>
          <p id="texto-dica" className={DICA}>
            Escreva com as suas palavras ou use o áudio abaixo — pelo menos um
            dos dois precisa estar preenchido. Não inclua senhas nem dados de
            cartão.
          </p>
          <textarea
            id="texto"
            name="texto"
            rows={6}
            maxLength={TEXTO_MAXIMO}
            defaultValue={estado.campos?.texto}
            aria-invalid={Boolean(erros.texto)}
            aria-describedby={
              erros.texto ? 'texto-dica texto-erro' : 'texto-dica'
            }
            className={`mt-1.5 ${CONTROLE} ${borda('texto')}`}
          />
          <ErroDoCampo id="texto-erro" texto={erros.texto} />
        </div>

        <GravadorDeAudio
          aoMudar={setGravador}
          opcional={false}
          dica={`Grave pelo microfone (até ${GRAVACAO_MAXIMA_S / 60} minutos) ou envie um arquivo de áudio (${enumerar(EXTENSOES_AUDIO)}). Dispensa digitar texto.`}
        />
      </fieldset>

      <CampoArquivos
        rotulo="Documentos"
        extensoes={EXTENSOES_DOCUMENTOS}
        dica={`Opcional, separado do texto e do áudio. Até ${ANEXOS_POR_PEDIDO} arquivos no total (de até ${LIMITE_POR_ANEXO} cada): ${enumerar(NOMES_DOCUMENTOS)}.`}
        recusasDoServidor={estado.recusas}
        jaAnexados={gravador === 'gravado' ? 1 : 0}
      />

      {comCpf && (
        <div>
          <label htmlFor="cpf" className={ROTULO}>
            CPF <span className="font-normal text-text-muted">(opcional)</span>
          </label>
          <p id="cpf-dica" className={DICA}>
            Ajuda o servidor a achar o seu cadastro. Não liga o pedido a uma
            conta: para ele ficar em Meus pedidos, entre na Área do segurado
            antes de pedir.
          </p>
          <input
            id="cpf"
            name="cpf"
            inputMode="numeric"
            autoComplete="off"
            defaultValue={estado.campos?.cpf}
            aria-invalid={Boolean(erros.cpf)}
            aria-describedby={erros.cpf ? 'cpf-dica cpf-erro' : 'cpf-dica'}
            className={`mt-1.5 max-w-xs ${CONTROLE} ${borda('cpf')}`}
          />
          <ErroDoCampo id="cpf-erro" texto={erros.cpf} />
        </div>
      )}
      <div>
        <button
          type="submit"
          disabled={enviando || gravador === 'gravando'}
          aria-describedby={gravador === 'gravando' ? 'enviar-dica' : undefined}
          className={classeBotao()}
        >
          {enviando ? 'Enviando…' : 'Enviar pedido'}
        </button>
        {gravador === 'gravando' && (
          <p id="enviar-dica" className={`mt-1.5 ${DICA}`}>
            Pare a gravação para enviar.
          </p>
        )}
      </div>
    </form>
  );
}
