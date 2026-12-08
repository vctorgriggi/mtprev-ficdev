import {
  MAXIMO_DE_TURNOS,
  PERGUNTA_MAXIMO,
  PERGUNTA_MINIMO,
  type Turno,
  TURNO_MAXIMO,
} from './tipos';

export function erroNaPergunta(pergunta: string): string | null {
  if (pergunta.length < PERGUNTA_MINIMO) return 'Escreva a sua pergunta.';
  if (pergunta.length > PERGUNTA_MAXIMO)
    return `Resuma a pergunta em até ${PERGUNTA_MAXIMO} caracteres.`;
  return null;
}

const ehTurno = (t: unknown): t is Turno =>
  typeof t === 'object' &&
  t !== null &&
  'papel' in t &&
  'texto' in t &&
  (t.papel === 'cidadao' || t.papel === 'assistente') &&
  typeof t.texto === 'string';

/** O histórico vem do navegador: fica o que tem a forma certa, cortado nos limites da API. */
export function historicoValido(historico: unknown): Turno[] {
  if (!Array.isArray(historico)) return [];
  return historico
    .filter(ehTurno)
    .map((t) => ({
      papel: t.papel,
      texto: t.texto.trim().slice(0, TURNO_MAXIMO),
    }))
    .filter((t) => t.texto.length > 0)
    .slice(-MAXIMO_DE_TURNOS);
}
