'use client';

import { useId, useState } from 'react';

import { CONTROLE, CONTROLE_ERRO, DICA, ROTULO } from '@/core/publico/estilos';
import {
  ANEXOS_POR_PEDIDO,
  enumerar,
  EXTENSOES_ACEITAS,
  fraseDaRecusa,
  LIMITE_POR_ANEXO,
  NOMES_DOCUMENTOS,
  recusasNaEscolha,
} from '@/features/solicitacoes/anexos';

/**
 * O campo `arquivos` dos formulários do site. Confere na escolha o que dá para saber sem abrir o
 * arquivo; depois de enviar, mostra o que o servidor recusou. O navegador limpa a escolha ao
 * enviar, então a recusa pede que o cidadão escolha de novo.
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
  // A escolha, e não a recusa, fica guardada: gravar ou descartar um áudio muda o limite.
  const [escolhidos, setEscolhidos] = useState<File[] | null>(null);
  // Resposta nova do servidor vale mais que a escolha conferida antes dela.
  const [anterior, setAnterior] = useState(recusasDoServidor);
  if (recusasDoServidor !== anterior) {
    setAnterior(recusasDoServidor);
    setEscolhidos(null);
  }
  const naEscolha = escolhidos
    ? recusasNaEscolha(escolhidos, jaAnexados).map(fraseDaRecusa)
    : null;
  const recusas = naEscolha ?? recusasDoServidor ?? [];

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
        id={`${id}-arquivos`}
        name="arquivos"
        type="file"
        multiple
        accept={extensoes.join(',')}
        onChange={(e) => setEscolhidos([...(e.target.files ?? [])])}
        aria-invalid={recusas.length > 0}
        aria-describedby={
          recusas.length > 0 ? `${id}-dica ${id}-erro` : `${id}-dica`
        }
        className={`mt-1.5 ${CONTROLE} ${recusas.length > 0 ? CONTROLE_ERRO : ''} file:mr-3 file:rounded-btn file:border-0 file:bg-surface-muted file:px-3 file:py-1.5 file:font-semibold`}
      />
      {recusas.length > 0 && (
        <div id={`${id}-erro`} className="mt-1.5 text-sm text-danger">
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
  );
}
