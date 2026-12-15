'use client';

import { useEffect, useId, useRef, useState } from 'react';

import { plural } from '@/core/lib/formatos';
import { classeBotao, DICA } from '@/core/publico/estilos';
import { tamanhoLegivel } from '@/features/solicitacoes/anexos';
import {
  decodificar,
  formatoLegivel,
  jsonLegivel,
  previaDe,
  tabelaCsv,
  tipoDoArquivo,
} from '@/features/solicitacoes/previa';

const LINHAS_NA_PREVIA = 100;
const CARACTERES_NA_PREVIA = 50_000;

/** Word e Excel não abrem no navegador: ficam na lista, sem o botão de ver. */
export const temPrevia = (arquivo: File): boolean =>
  previaDe(tipoDoArquivo(arquivo.name) ?? '') !== null;

function Tabela({ texto }: { texto: string }) {
  const { linhas, total } = tabelaCsv(texto, LINHAS_NA_PREVIA);
  return (
    <>
      <div className="max-h-[60vh] overflow-auto rounded-btn border border-border">
        <table className="w-full text-left text-sm text-text-strong">
          <tbody>
            {linhas.map((linha, i) => (
              <tr key={i} className="border-b border-border last:border-0">
                {linha.map((celula, j) => {
                  const Celula = i === 0 ? 'th' : 'td';
                  return (
                    <Celula key={j} className="px-3 py-2 whitespace-nowrap">
                      {celula}
                    </Celula>
                  );
                })}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className={`mt-2 ${DICA}`}>
        {total > LINHAS_NA_PREVIA
          ? `Mostrando ${LINHAS_NA_PREVIA} de ${plural(total, 'linha', 'linhas')}.`
          : plural(total, 'linha', 'linhas')}
      </p>
    </>
  );
}

function Texto({ arquivo, tabela }: { arquivo: File; tabela: boolean }) {
  const [texto, setTexto] = useState<string | null>(null);
  const [falhou, setFalhou] = useState(false);
  useEffect(() => {
    let vale = true;
    arquivo.arrayBuffer().then(
      (b) => vale && setTexto(decodificar(b)),
      () => vale && setFalhou(true),
    );
    return () => {
      vale = false;
    };
  }, [arquivo]);

  if (falhou)
    return <p className="text-danger">Não foi possível abrir o arquivo.</p>;
  if (texto === null) return <p className={DICA}>Abrindo…</p>;
  if (tabela) return <Tabela texto={texto} />;
  const legivel = jsonLegivel(texto);
  return (
    <>
      <pre className="max-h-[60vh] overflow-auto rounded-btn bg-surface-muted p-4 text-sm text-text-strong">
        {legivel.slice(0, CARACTERES_NA_PREVIA)}
      </pre>
      {legivel.length > CARACTERES_NA_PREVIA && (
        <p className={`mt-2 ${DICA}`}>Mostrando o começo do arquivo.</p>
      )}
    </>
  );
}

function Original({ arquivo, tipo }: { arquivo: File; tipo: string }) {
  const [url, setUrl] = useState<string>();
  useEffect(() => {
    // O tipo é o da extensão, e não o do arquivo: um HTML com nome de PDF não roda aqui.
    const endereco = URL.createObjectURL(
      tipo === 'application/pdf'
        ? new Blob([arquivo], { type: tipo })
        : arquivo,
    );
    // eslint-disable-next-line react-hooks/set-state-in-effect -- o endereço só existe no navegador e precisa ser liberado ao fechar
    setUrl(endereco);
    return () => URL.revokeObjectURL(endereco);
  }, [arquivo, tipo]);

  if (!url) return null;
  if (tipo !== 'application/pdf')
    return (
      <audio
        controls
        src={url}
        aria-label={`Ouvir ${arquivo.name}`}
        className="w-full"
      />
    );
  return (
    <>
      <iframe
        src={url}
        title={`Prévia de ${arquivo.name}`}
        className="block h-[62vh] w-full rounded-btn border border-border"
      />
      {/* O navegador do celular costuma não mostrar PDF dentro da página. */}
      <p className={`mt-2 ${DICA}`}>
        Não apareceu?{' '}
        <a href={url} target="_blank" rel="noreferrer" className="link-texto">
          Abrir em outra aba
        </a>
      </p>
    </>
  );
}

/** O arquivo que a pessoa escolheu, aberto do próprio aparelho: nada é enviado para mostrar. */
export function PreviaDoArquivo({
  arquivo,
  aoFechar,
}: {
  arquivo: File;
  aoFechar: () => void;
}) {
  const id = useId();
  const janela = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    // Sem `close()` na limpeza: o evento chegaria depois da segunda montagem do modo estrito e
    // fecharia a janela recém-aberta.
    if (!janela.current?.open) janela.current?.showModal();
  }, []);

  const tipo = tipoDoArquivo(arquivo.name) ?? '';
  const previa = previaDe(tipo);
  return (
    <dialog
      ref={janela}
      aria-labelledby={`${id}-titulo`}
      onClose={aoFechar}
      // Dentro da conversa, o Esc fecharia também o painel dela, e o Tab voltaria para ele.
      onKeyDown={(e) => e.stopPropagation()}
      // O clique no fundo escuro chega no próprio dialog; o do conteúdo, nos filhos.
      onClick={(e) => e.target === e.currentTarget && janela.current?.close()}
      className="m-auto w-[min(56rem,calc(100vw-2rem))] rounded-card border border-border bg-surface p-0 text-text shadow-card backdrop:bg-black/60"
    >
      <div className="p-5">
        <div className="mb-4 flex items-start justify-between gap-4">
          <div className="min-w-0">
            <p
              id={`${id}-titulo`}
              className="font-bold wrap-anywhere text-text-strong"
            >
              {arquivo.name}
            </p>
            <p className={DICA}>
              {formatoLegivel(tipo)} · {tamanhoLegivel(arquivo.size)} · ainda
              não enviado
            </p>
          </div>
          <button
            type="button"
            onClick={() => janela.current?.close()}
            className={classeBotao('ghost')}
          >
            Fechar
          </button>
        </div>
        {previa === 'tabela' || previa === 'json' ? (
          <Texto arquivo={arquivo} tabela={previa === 'tabela'} />
        ) : (
          <Original arquivo={arquivo} tipo={tipo} />
        )}
      </div>
    </dialog>
  );
}
