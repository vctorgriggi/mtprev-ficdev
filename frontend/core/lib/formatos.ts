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

/** Data e hora em Cuiabá; sem data, ou com uma que não se lê, um traço em vez de quebrar a tela. */
export function dataHora(iso: string | null | undefined): string {
  const d = iso ? new Date(iso) : null;
  return d && !Number.isNaN(d.getTime()) ? DATA_HORA.format(d) : TRACO;
}

/** A data sem hora da API ("2026-05-01") como se lê aqui ("01/05/2026"); sem data, traço. */
export function data(iso: string | null | undefined): string {
  const partes = iso?.match(/^(\d{4})-(\d{2})-(\d{2})$/);
  return partes ? `${partes[3]}/${partes[2]}/${partes[1]}` : TRACO;
}

/** "000.000.001-01"; o que não tem 11 dígitos sai como veio. */
export function cpf(digitos: string): string {
  const partes = digitos.match(/^(\d{3})(\d{3})(\d{3})(\d{2})$/);
  return partes
    ? `${partes[1]}.${partes[2]}.${partes[3]}-${partes[4]}`
    : digitos;
}

const NUMERO = new Intl.NumberFormat('pt-BR');

/** "1.234": separador de milhar do Brasil. */
export const numero = (n: number): string => NUMERO.format(n);

const DIA = new Intl.DateTimeFormat('en-CA', { timeZone: 'America/Cuiaba' });
const diaEmCuiaba = (d: Date): number => Date.parse(DIA.format(d));

/** "2026-12-08": o dia em Cuiabá, no formato das datas da API. */
export const diaIso = (d: Date): string => DIA.format(d);

/** "hoje", "ontem", "há 12 dias": dias de calendário em Cuiabá, contados como o prazo. */
export function haQuantoTempo(iso: string, agora: Date): string {
  const dias = Math.round(
    (diaEmCuiaba(agora) - diaEmCuiaba(new Date(iso))) / 86_400_000,
  );
  if (dias <= 0) return 'hoje';
  if (dias === 1) return 'ontem';
  return `há ${NUMERO.format(dias)} dias`;
}

/** "1 anexo", "2 anexos": nunca "anexo(s)". */
export const plural = (n: number, um: string, varios: string): string =>
  `${NUMERO.format(n)} ${n === 1 ? um : varios}`;
