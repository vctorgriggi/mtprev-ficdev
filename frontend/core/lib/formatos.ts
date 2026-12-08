/** O traço de "sem valor": nunca célula vazia nem "null". */
export const TRACO = '—';

export const ouTraco = (valor: string | number | null | undefined): string =>
  valor == null || String(valor).trim() === '' ? TRACO : String(valor);

// Fuso de MT fixo: servidor e navegador mostram o mesmo dia e a mesma hora.
const DATA_HORA = new Intl.DateTimeFormat('pt-BR', {
  timeZone: 'America/Cuiaba',
  dateStyle: 'short',
  timeStyle: 'short',
});

export const dataHora = (iso: string): string =>
  DATA_HORA.format(new Date(iso));
