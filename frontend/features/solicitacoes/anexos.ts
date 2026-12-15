/**
 * Os limites da API (`anexo_max_bytes`, `anexos_por_solicitacao` em `config.py`) e a frase de
 * cada recusa. A tela confere antes de enviar; quem decide é a API, que lê o conteúdo.
 */
export const ANEXOS_POR_PEDIDO = 5;
export const ANEXO_MAX_BYTES = 10 * 1024 * 1024;

export const EXTENSOES_DOCUMENTOS = [
  '.pdf',
  '.docx',
  '.xlsx',
  '.csv',
  '.json',
] as const;

export const EXTENSOES_AUDIO = [
  '.ogg',
  '.oga',
  '.opus',
  '.mp3',
  '.wav',
  '.m4a',
  '.webm',
] as const;

export const EXTENSOES_ACEITAS = [
  ...EXTENSOES_DOCUMENTOS,
  ...EXTENSOES_AUDIO,
] as const;

/** "a, b ou c". */
export const enumerar = (itens: readonly string[]): string =>
  itens.length < 2
    ? (itens[0] ?? '')
    : `${itens.slice(0, -1).join(', ')} ou ${itens.at(-1)}`;

/** O limite de cada anexo como a tela o diz: "10 MB". */
export const LIMITE_POR_ANEXO = `${ANEXO_MAX_BYTES / (1024 * 1024)} MB`;
export const NOMES_DOCUMENTOS = [
  'PDF',
  'Word (.docx)',
  'Excel (.xlsx)',
  'CSV',
  'JSON',
] as const;

export const MOTIVOS_RECUSA = [
  'formato_nao_aceito',
  'extensao_nao_confere',
  'vazio',
  'grande_demais',
  'corrompido',
  'protegido_por_senha',
  'muitos_arquivos',
] as const;
export type MotivoRecusa = (typeof MOTIVOS_RECUSA)[number];

const FRASE_MOTIVO: Record<MotivoRecusa, string> = {
  formato_nao_aceito: `formato não aceito. Envie ${enumerar([...NOMES_DOCUMENTOS, 'áudio'])}.`,
  extensao_nao_confere:
    'o conteúdo não é do tipo que o nome indica. Salve de novo no formato certo.',
  vazio: 'o arquivo está vazio.',
  grande_demais: `passa de ${LIMITE_POR_ANEXO}.`,
  corrompido: 'não foi possível abrir o arquivo. Ele pode estar corrompido.',
  protegido_por_senha: 'o arquivo tem senha. Envie uma cópia sem senha.',
  muitos_arquivos: `passa do limite de ${ANEXOS_POR_PEDIDO} arquivos por pedido.`,
};

export interface AnexoRecusado {
  nome: string;
  motivo: MotivoRecusa;
}

export const fraseDaRecusa = (r: AnexoRecusado): string =>
  `${r.nome}: ${FRASE_MOTIVO[r.motivo]}`;

export const extensao = (nome: string): string => {
  const ponto = nome.lastIndexOf('.');
  return ponto < 0 ? '' : nome.slice(ponto).toLowerCase();
};

export const ehArquivoDeAudio = (arquivo: {
  name: string;
  type?: string;
}): boolean =>
  (EXTENSOES_AUDIO as readonly string[]).includes(extensao(arquivo.name)) ||
  Boolean(arquivo.type?.toLowerCase().startsWith('audio/'));

/** Os arquivos do campo `arquivos`. Campo sem escolha manda uma parte vazia com `filename=""`;
 * no servidor de actions do Next (busboy + React) ela vira um File de 0 bytes chamado
 * "undefined", e o navegador a mostra com nome vazio. */
export const arquivosEscolhidos = (form: FormData): File[] =>
  form
    .getAll('arquivos')
    .filter(
      (a): a is File =>
        a instanceof File &&
        !(a.size === 0 && (a.name === '' || a.name === 'undefined')),
    );

interface ArquivoNoAparelho {
  name: string;
  size: number;
  lastModified: number;
}

/** Escolher de novo soma à lista, sem repetir o arquivo que já está nela. */
export function juntarArquivos<T extends ArquivoNoAparelho>(
  atuais: readonly T[],
  novos: readonly T[],
): T[] {
  const chave = (a: T) => `${a.name}|${a.size}|${a.lastModified}`;
  return [...new Map([...atuais, ...novos].map((a) => [chave(a), a])).values()];
}

/**
 * O que dá para saber sem abrir o arquivo: quantidade, tamanho e extensão. `jaAnexados` conta o
 * que vai antes destes no formulário (a gravação), para a tela recusar os mesmos que a action.
 */
export function recusasNaEscolha(
  arquivos: readonly { name: string; size: number }[],
  jaAnexados = 0,
): AnexoRecusado[] {
  return arquivos.flatMap((a, i): AnexoRecusado[] => {
    const motivo: MotivoRecusa | null =
      i + jaAnexados >= ANEXOS_POR_PEDIDO
        ? 'muitos_arquivos'
        : !(EXTENSOES_ACEITAS as readonly string[]).includes(extensao(a.name))
          ? 'formato_nao_aceito'
          : a.size === 0
            ? 'vazio'
            : a.size > ANEXO_MAX_BYTES
              ? 'grande_demais'
              : null;
    return motivo ? [{ nome: a.name, motivo }] : [];
  });
}

export function tamanhoLegivel(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${Math.round(bytes / 1024)} KB`;
  return `${(bytes / (1024 * 1024)).toLocaleString('pt-BR', { maximumFractionDigits: 1 })} MB`;
}
