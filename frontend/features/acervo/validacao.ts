/** O mesmo limite do esquema `Suspensao` da API; um teste confere os dois. */
export const MOTIVO_MINIMO = 3;
export const MOTIVO_MAXIMO = 500;

/** O limite da rota de envio na API; o maior documento do acervo tem 8 MB. */
export const ARQUIVO_MAXIMO_MB = 30;
export const ARQUIVO_MAXIMO_BYTES = ARQUIVO_MAXIMO_MB * 1024 * 1024;

export function erroNoMotivo(motivo: string): string | undefined {
  const limpo = motivo.trim();
  if (limpo.length < MOTIVO_MINIMO)
    return 'Diga por que o documento sai da busca.';
  if (limpo.length > MOTIVO_MAXIMO)
    return `Use no máximo ${MOTIVO_MAXIMO} caracteres.`;
  return undefined;
}

export function erroNoArquivo(arquivo: { size: number }): string | undefined {
  if (arquivo.size === 0) return 'Escolha o arquivo do documento.';
  if (arquivo.size > ARQUIVO_MAXIMO_BYTES)
    return `O arquivo passa de ${ARQUIVO_MAXIMO_MB} MB.`;
  return undefined;
}
