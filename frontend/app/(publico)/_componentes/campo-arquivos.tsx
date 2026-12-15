'use client';

import { useEffect, useId, useRef, useState } from 'react';

import { CONTROLE, CONTROLE_ERRO, DICA, ROTULO } from '@/core/publico/estilos';
import { Icone } from '@/core/publico/icone';
import {
  ANEXOS_POR_PEDIDO,
  enumerar,
  EXTENSOES_ACEITAS,
  fraseDaRecusa,
  juntarArquivos,
  LIMITE_POR_ANEXO,
  NOMES_DOCUMENTOS,
  recusasNaEscolha,
  tamanhoLegivel,
} from '@/features/solicitacoes/anexos';
import { formatoLegivel, tipoDoArquivo } from '@/features/solicitacoes/previa';

import { PreviaDoArquivo, temPrevia } from './previa-arquivo';

const ACAO = 'rounded-btn px-2 py-1 text-link hover:bg-primary/10';

/**
 * O campo `arquivos` dos formulários do site. Confere na escolha o que dá para saber sem abrir o
 * arquivo; depois de enviar, mostra o que o servidor recusou. A lista mostra o que vai no pedido,
 * com prévia, e continua valendo se o envio falhar: a pessoa troca só o arquivo com problema.
 */
export function CampoArquivos({
  rotulo,
  recusasDoServidor,
  jaAnexados = 0,
  comGravacao = false,
  extensoes = EXTENSOES_ACEITAS,
  dica,
}: {
  rotulo: string;
  recusasDoServidor?: string[];
  /** Anexos que vão antes destes no formulário: a gravação de áudio. */
  jaAnexados?: number;
  /** O formulário tem gravador, e a gravação conta no limite de arquivos. */
  comGravacao?: boolean;
  extensoes?: readonly string[];
  dica?: string;
}) {
  // Na conversa do site, o campo pode estar na página duas vezes: os ids não se repetem.
  const id = useId();
  const campo = useRef<HTMLInputElement>(null);
  const [arquivos, setArquivos] = useState<File[]>([]);
  const [aberto, setAberto] = useState<File | null>(null);
  // Resposta nova do servidor vale até a pessoa mexer na lista; aí volta a conferência da tela.
  const [respondidas, setRespondidas] = useState<string[]>();
  const [anterior, setAnterior] = useState(recusasDoServidor);
  if (recusasDoServidor !== anterior) {
    setAnterior(recusasDoServidor);
    setRespondidas(recusasDoServidor);
  }

  const porNoCampo = (lista: readonly File[]) => {
    if (!campo.current) return;
    const dados = new DataTransfer();
    lista.forEach((a) => dados.items.add(a));
    campo.current.files = dados.files;
  };
  // O React limpa o formulário depois de cada envio, e o campo tem de voltar a ter a lista.
  useEffect(() => porNoCampo(arquivos));

  const mudar = (lista: File[]) => {
    // Escolha igual à anterior não renderiza de novo, e o efeito acima não roda.
    porNoCampo(lista);
    setArquivos(lista);
    setRespondidas(undefined);
  };

  const naEscolha = recusasNaEscolha(arquivos, jaAnexados).map(fraseDaRecusa);
  const doServidor = Boolean(respondidas?.length);
  const recusas = respondidas?.length ? respondidas : naEscolha;

  return (
    <div>
      <label htmlFor={`${id}-arquivos`} className={ROTULO}>
        {rotulo} <span className="font-normal text-text-muted">(opcional)</span>
      </label>
      <p id={`${id}-dica`} className={DICA}>
        {dica ??
          `Até ${ANEXOS_POR_PEDIDO} arquivos de até ${LIMITE_POR_ANEXO} cada${comGravacao ? ', contando a gravação' : ''}: ${enumerar([...NOMES_DOCUMENTOS, 'áudio'])}.`}
      </p>
      <input
        ref={campo}
        id={`${id}-arquivos`}
        name="arquivos"
        type="file"
        multiple
        accept={extensoes.join(',')}
        onChange={(e) =>
          mudar(juntarArquivos(arquivos, [...(e.target.files ?? [])]))
        }
        aria-invalid={recusas.length > 0}
        aria-describedby={
          recusas.length > 0 ? `${id}-dica ${id}-erro` : `${id}-dica`
        }
        className={`mt-1.5 ${CONTROLE} ${recusas.length > 0 ? CONTROLE_ERRO : ''} file:mr-3 file:rounded-btn file:border-0 file:bg-surface-muted file:px-3 file:py-1.5 file:font-semibold`}
      />
      {arquivos.length > 0 && (
        <ul
          aria-label="Arquivos escolhidos"
          className="mt-2 divide-y divide-border rounded-btn border border-border bg-surface"
        >
          {arquivos.map((a) => {
            const tipo = tipoDoArquivo(a.name);
            return (
              <li
                key={`${a.name}|${a.size}|${a.lastModified}`}
                className="flex flex-wrap items-center gap-x-3 gap-y-1 px-3 py-2"
              >
                <Icone nome="arquivo" className="size-5 text-link" />
                <div className="min-w-0 flex-1 basis-40">
                  <p className="text-sm font-semibold wrap-anywhere text-text-strong">
                    {a.name}
                  </p>
                  <p className="text-xs text-text-muted">
                    {tipo ? `${formatoLegivel(tipo)} · ` : ''}
                    {tamanhoLegivel(a.size)}
                  </p>
                </div>
                <div className="flex gap-1 text-sm font-semibold">
                  {temPrevia(a) && (
                    <button
                      type="button"
                      onClick={() => setAberto(a)}
                      aria-label={`Ver ${a.name}`}
                      className={ACAO}
                    >
                      Ver
                    </button>
                  )}
                  <button
                    type="button"
                    onClick={() => {
                      mudar(arquivos.filter((outro) => outro !== a));
                      campo.current?.focus();
                    }}
                    aria-label={`Remover ${a.name}`}
                    className={ACAO}
                  >
                    Remover
                  </button>
                </div>
              </li>
            );
          })}
        </ul>
      )}
      {aberto && (
        <PreviaDoArquivo arquivo={aberto} aoFechar={() => setAberto(null)} />
      )}
      {recusas.length > 0 && (
        <div id={`${id}-erro`} className="mt-1.5 text-sm text-danger">
          <p className="font-semibold">
            {doServidor
              ? 'Nada foi enviado. Remova ou troque estes arquivos e envie de novo:'
              : 'Remova ou troque estes arquivos antes de enviar:'}
          </p>
          <ul className="mt-1 list-disc pl-5">
            {recusas.map((r) => (
              <li key={r}>{r}</li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}
