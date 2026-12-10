import type { Execucao } from './tipos';

export interface ResumoDaTrilha {
  execucoes: number;
  /** Com erro ou interrompidas. */
  semSucesso: number;
  tokensEntrada: number;
  tokensSaida: number;
  /** Nulo se nenhuma execução registrou custo: zero diria que saiu de graça. */
  custoUsd: number | null;
}

const soma = (valores: number[]): number => valores.reduce((a, b) => a + b, 0);

export function resumir(execucoes: readonly Execucao[]): ResumoDaTrilha {
  const custos = execucoes.flatMap((e) =>
    e.custoUsd == null ? [] : [Number(e.custoUsd)],
  );
  return {
    execucoes: execucoes.length,
    semSucesso: execucoes.filter((e) => e.status !== 'ok').length,
    tokensEntrada: soma(execucoes.map((e) => e.tokensEntrada ?? 0)),
    tokensSaida: soma(execucoes.map((e) => e.tokensSaida ?? 0)),
    custoUsd: custos.length > 0 ? soma(custos) : null,
  };
}

const SEGUNDOS = new Intl.NumberFormat('pt-BR', { maximumFractionDigits: 1 });

/** "850 ms", "12,3 s", "2 min 05 s". */
export function duracao(ms: number): string {
  if (ms < 1000) return `${ms} ms`;
  if (ms < 60_000) return `${SEGUNDOS.format(ms / 1000)} s`;
  const s = Math.round(ms / 1000);
  return `${Math.floor(s / 60)} min ${String(s % 60).padStart(2, '0')} s`;
}

const DOLAR = new Intl.NumberFormat('pt-BR', {
  style: 'currency',
  currency: 'USD',
  maximumFractionDigits: 4,
});

/** "US$ 0,0123": custo de modelo tem frações de centavo. */
export const dolares = (valor: number): string => DOLAR.format(valor);
