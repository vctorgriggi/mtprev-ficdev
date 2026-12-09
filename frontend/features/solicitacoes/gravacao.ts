/** Formatos que o navegador grava e a API aceita, na ordem de preferência. */
const FORMATOS = [
  { mime: 'audio/webm;codecs=opus', extensao: '.webm' },
  { mime: 'audio/ogg;codecs=opus', extensao: '.ogg' },
  // Safari grava em MP4; a API reconhece o cabeçalho `ftyp` como áudio .m4a.
  { mime: 'audio/mp4', extensao: '.m4a' },
] as const;

export type FormatoGravacao = (typeof FORMATOS)[number];

/** O primeiro formato que o navegador grava; `null` quando nenhum serve. */
export function formatoDaGravacao(
  suporta: (mime: string) => boolean,
): FormatoGravacao | null {
  return FORMATOS.find((f) => suporta(f.mime)) ?? null;
}

/** Cinco minutos cabem com folga nos 10 MB de um anexo, em qualquer dos três formatos. */
export const GRAVACAO_MAXIMA_S = 5 * 60;

export const duracao = (segundos: number): string =>
  `${Math.floor(segundos / 60)}:${String(Math.floor(segundos % 60)).padStart(2, '0')}`;
