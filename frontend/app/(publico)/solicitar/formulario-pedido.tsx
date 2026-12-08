'use client';

import { useActionState, useState } from 'react';

import { Aviso } from '@/core/publico/blocos';
import {
  classeBotao,
  CONTROLE,
  CONTROLE_ERRO,
  DICA,
  ROTULO,
} from '@/core/publico/estilos';
import {
  type EstadoPedido,
  registrarPedido,
} from '@/features/solicitacoes/acoes';
import {
  ANEXOS_POR_PEDIDO,
  EXTENSOES_ACEITAS,
  fraseDaRecusa,
  recusasNaEscolha,
} from '@/features/solicitacoes/anexos';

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

export function FormularioPedido({
  servicos,
  servicoInicial,
  chave,
}: {
  servicos: Opcao[];
  servicoInicial: string;
  chave: string;
}) {
  const [estado, enviar, enviando] = useActionState<EstadoPedido, FormData>(
    registrarPedido,
    {},
  );
  // A escolha conferida na hora; ao enviar, vale o que o servidor devolveu.
  const [naEscolha, setNaEscolha] = useState<string[] | null>(null);
  const recusas = naEscolha ?? estado.recusas ?? [];
  const erros = estado.erros ?? {};
  const borda = (campo: keyof typeof erros) =>
    erros[campo] ? CONTROLE_ERRO : '';

  return (
    <form
      action={enviar}
      onSubmit={() => setNaEscolha(null)}
      noValidate
      className="max-w-2xl space-y-6"
    >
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

      <div>
        <label htmlFor="cpf" className={ROTULO}>
          CPF <span className="font-normal text-text-muted">(opcional)</span>
        </label>
        <p id="cpf-dica" className={DICA}>
          Liga o pedido ao seu cadastro de segurado.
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

      <div>
        <label htmlFor="arquivos" className={ROTULO}>
          Documentos{' '}
          <span className="font-normal text-text-muted">(opcional)</span>
        </label>
        <p id="arquivos-dica" className={DICA}>
          Até {ANEXOS_POR_PEDIDO} arquivos de até 10 MB cada: PDF, Word (.docx),
          Excel (.xlsx), CSV, JSON ou áudio.
        </p>
        <input
          id="arquivos"
          name="arquivos"
          type="file"
          multiple
          accept={EXTENSOES_ACEITAS.join(',')}
          onChange={(e) =>
            setNaEscolha(
              recusasNaEscolha([...(e.target.files ?? [])]).map(fraseDaRecusa),
            )
          }
          aria-invalid={recusas.length > 0}
          aria-describedby={
            recusas.length > 0 ? 'arquivos-dica arquivos-erro' : 'arquivos-dica'
          }
          className={`mt-1.5 ${CONTROLE} ${recusas.length > 0 ? CONTROLE_ERRO : ''} file:mr-3 file:rounded-btn file:border-0 file:bg-surface-muted file:px-3 file:py-1.5 file:font-semibold`}
        />
        {recusas.length > 0 && (
          <div id="arquivos-erro" className="mt-1.5 text-sm text-danger">
            <p className="font-semibold">
              {naEscolha
                ? 'Troque estes arquivos antes de enviar:'
                : 'Nenhum arquivo foi guardado. Escolha os arquivos de novo, sem estes:'}
            </p>
            <ul className="mt-1 list-disc pl-5">
              {recusas.map((r) => (
                <li key={r}>{r}</li>
              ))}
            </ul>
          </div>
        )}
      </div>

      <button type="submit" disabled={enviando} className={classeBotao()}>
        {enviando ? 'Enviando…' : 'Enviar pedido'}
      </button>
    </form>
  );
}
