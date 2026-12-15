/** O que o agente fez num pedido ou relatório, em passos que a tela mostra enquanto ele trabalha. */

export const TIPOS_DE_PASSO = [
  'leitura',
  'ficha',
  'busca',
  'calculo',
  'redacao',
  'barreira',
  'verificacao',
  'encaminhamento',
  'erro',
] as const;
export type TipoPasso = (typeof TIPOS_DE_PASSO)[number];

export interface PassoDoAgente {
  tipo: TipoPasso;
  titulo: string;
  detalhe: string | null;
  fontes: string[];
  inicio: string;
  fim: string;
  duracaoMs: number;
  ok: boolean;
  tentativa: number;
  modelo: string | null;
}

export interface ExecucaoDoAgente {
  emAndamento: boolean;
  /** Quando a última rodada do agente começou. */
  desde: string | null;
  /** O que ele faz neste instante, enquanto `emAndamento`. */
  agora: string | null;
  passos: PassoDoAgente[];
}

/** A geração de relatório recém-pedida, antes de a primeira consulta voltar. */
export const GERACAO_COMECANDO: ExecucaoDoAgente = {
  emAndamento: true,
  desde: null,
  agora: 'O agente começou a gerar o relatório',
  passos: [],
};

/** De quanto em quanto a ficha pergunta de novo enquanto o agente trabalha. */
export const INTERVALO_DE_CONSULTA_MS = 1500;

const MINIMO_MS = 600;
const MAXIMO_MS = 4000;

/**
 * Quanto cada passo dura na reprodução: o tempo real, apertado entre um mínimo (o passo
 * instantâneo ainda se vê) e um máximo (a chamada longa ao modelo não para a apresentação).
 */
export const tempoNaReproducao = (duracaoMs: number): number =>
  Math.min(MAXIMO_MS, Math.max(MINIMO_MS, duracaoMs));

/** O tempo total da rodada, do primeiro início ao último fim. */
export function tempoDaRodada(passos: readonly PassoDoAgente[]): number | null {
  if (passos.length === 0) return null;
  const inicio = Math.min(...passos.map((p) => Date.parse(p.inicio)));
  const fim = Math.max(...passos.map((p) => Date.parse(p.fim)));
  return fim - inicio;
}
