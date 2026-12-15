import { extensao, EXTENSOES_AUDIO } from './anexos';

/**
 * Como o painel mostra um anexo sem baixar. O tipo vem da API, que o leu do conteúdo; DOCX e XLSX
 * não têm prévia sem conversor, ficam só no download.
 */
export type Previa = 'pdf' | 'audio' | 'tabela' | 'json' | null;

export function previaDe(tipoMime: string): Previa {
  if (tipoMime === 'application/pdf') return 'pdf';
  if (tipoMime.startsWith('audio/')) return 'audio';
  if (tipoMime === 'text/csv') return 'tabela';
  if (tipoMime === 'application/json') return 'json';
  return null;
}

const FORMATO: Record<string, string> = {
  'application/pdf': 'PDF',
  'application/vnd.openxmlformats-officedocument.wordprocessingml.document':
    'Word',
  'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet': 'Excel',
  'text/csv': 'CSV',
  'application/json': 'JSON',
};

export const formatoLegivel = (tipoMime: string): string =>
  FORMATO[tipoMime] ?? (tipoMime.startsWith('audio/') ? 'Áudio' : tipoMime);

const TIPO_DA_EXTENSAO: Record<string, string> = {
  '.pdf': 'application/pdf',
  '.docx':
    'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
  '.xlsx': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
  '.csv': 'text/csv',
  '.json': 'application/json',
};

/**
 * O tipo de um arquivo que ainda está no aparelho, para a prévia antes de enviar. Sai da extensão
 * porque o tipo que o navegador dá muda com o sistema (CSV vira Excel no Windows).
 */
export function tipoDoArquivo(nome: string): string | null {
  const ext = extensao(nome);
  if ((EXTENSOES_AUDIO as readonly string[]).includes(ext)) return 'audio/*';
  return TIPO_DA_EXTENSAO[ext] ?? null;
}

/** A API aceita CSV em UTF-8 ou em Windows-1252 (o do Excel em português): a prévia também. */
export function decodificar(bytes: ArrayBuffer): string {
  try {
    return new TextDecoder('utf-8', { fatal: true })
      .decode(bytes)
      .replace(/^﻿/, '');
  } catch {
    return new TextDecoder('windows-1252').decode(bytes);
  }
}

function celulas(linha: string, separador: string): string[] {
  const saida: string[] = [];
  let atual = '';
  let aspas = false;
  for (let i = 0; i < linha.length; i++) {
    const c = linha[i];
    if (aspas) {
      if (c === '"' && linha[i + 1] === '"') {
        atual += '"';
        i++;
      } else if (c === '"') aspas = false;
      else atual += c;
    } else if (c === '"') aspas = true;
    else if (c === separador) {
      saida.push(atual);
      atual = '';
    } else atual += c;
  }
  saida.push(atual);
  return saida;
}

/**
 * As primeiras linhas do CSV em células. O separador é o que mais aparece na primeira linha
 * (`;` no Excel em português, `,` no resto). Quebra de linha dentro de aspas não é tratada: a
 * prévia mostra a linha partida, e o original continua no download.
 */
export function tabelaCsv(
  texto: string,
  maximo: number,
): { linhas: string[][]; total: number } {
  const todas = texto.split(/\r?\n/).filter((l) => l.trim() !== '');
  const primeira = todas[0] ?? '';
  const separador =
    primeira.split(';').length > primeira.split(',').length ? ';' : ',';
  return {
    linhas: todas.slice(0, maximo).map((l) => celulas(l, separador)),
    total: todas.length,
  };
}

/** JSON indentado; se não abrir (a API já conferiu, mas o arquivo pode ser enorme), o texto cru. */
export function jsonLegivel(texto: string): string {
  try {
    return JSON.stringify(JSON.parse(texto), null, 2);
  } catch {
    return texto;
  }
}
