'use client';

import { useActionState } from 'react';

import { Aviso } from '@/core/publico/blocos';
import {
  classeBotao,
  CONTROLE,
  CONTROLE_ERRO,
  DICA,
  ROTULO,
} from '@/core/publico/estilos';
import type { EstadoPedido } from '@/features/solicitacoes/acoes';

import { CampoArquivos } from './campo-arquivos';
import { GravadorDeAudio } from './gravador-audio';

interface Opcao {
  codigo: string;
  nome: string;
}

function Erro({ id, texto }: { id: string; texto?: string }) {
  return texto ? (
    <p id={id} className="mt-1.5 text-sm font-semibold text-danger">
      {texto}
    </p>
  ) : null;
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
          id="servico"
          name="servico"
          defaultValue={estado.campos?.servico ?? servicoInicial}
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
        <Erro id="servico-erro" texto={erros.servico} />
      </div>

      <div>
        <label htmlFor="texto" className={ROTULO}>
          O que você precisa?
        </label>
        <p id="texto-dica" className={DICA}>
          Escreva com as suas palavras. Não inclua senhas nem dados de cartão.
        </p>
        <textarea
          id="texto"
          name="texto"
          rows={6}
          maxLength={5000}
          defaultValue={estado.campos?.texto}
          aria-invalid={Boolean(erros.texto)}
          aria-describedby={
            erros.texto ? 'texto-dica texto-erro' : 'texto-dica'
          }
          className={`mt-1.5 ${CONTROLE} ${borda('texto')}`}
        />
        <Erro id="texto-erro" texto={erros.texto} />
      </div>

      {comCpf && (
        <div>
          <label htmlFor="cpf" className={ROTULO}>
            CPF <span className="font-normal text-text-muted">(opcional)</span>
          </label>
          <p id="cpf-dica" className={DICA}>
            Ajuda o MTPrev a localizar o seu cadastro. Para ver o pedido em
            Minhas solicitações, faça-o pela Área do segurado.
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
          <Erro id="cpf-erro" texto={erros.cpf} />
        </div>
      )}

      <CampoArquivos rotulo="Documentos" recusasDoServidor={estado.recusas} />
      <GravadorDeAudio />

      <button type="submit" disabled={enviando} className={classeBotao()}>
        {enviando ? 'Enviando…' : 'Enviar pedido'}
      </button>
    </form>
  );
}
