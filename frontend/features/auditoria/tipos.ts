import type { Tom } from '@/core/lib/tipos';
import type { Perfil } from '@/features/autenticacao/tipos';
import type { Ator } from '@/features/solicitacoes/tipos';

/** Quem lê a trilha de execuções: o controle interno (plano do produto, §2). A API decide. */
export const LEEM_A_TRILHA: readonly Perfil[] = ['auditor', 'coringa'];

export const STATUS_EXECUCAO = ['ok', 'erro', 'abortado'] as const;
export type StatusExecucao = (typeof STATUS_EXECUCAO)[number];

export const ROTULO_STATUS: Record<StatusExecucao, string> = {
  ok: 'Concluída',
  erro: 'Erro',
  abortado: 'Interrompida',
};

export const TOM_STATUS: Record<StatusExecucao, Tom> = {
  ok: 'success',
  erro: 'danger',
  abortado: 'warning',
};

/** Uma execução de etapa registrada pela auditoria (RF12). */
export interface Execucao {
  id: number;
  etapa: string;
  ferramenta: string | null;
  ator: Ator;
  /** O login do servidor, quando o ator é humano. */
  responsavel: string | null;
  modelo: string | null;
  versaoPrompt: string | null;
  fontes: string[];
  inicio: string;
  duracaoMs: number;
  tentativa: number;
  status: StatusExecucao;
  erro: string | null;
  tokensEntrada: number | null;
  tokensSaida: number | null;
  /** Decimal em texto, como a API manda: não perde centavo de dólar no caminho. */
  custoUsd: string | null;
  hashEntrada: string | null;
  hashSaida: string | null;
}

// Etapa nova aparece com o nome técnico até ganhar rótulo aqui.
const ROTULO_ETAPA: Partial<Record<string, string>> = {
  'ingestao.extrair': 'Leitura dos anexos',
  'agente.propor': 'Proposta do agente',
  'agente.ferramenta': 'Ferramenta do agente',
  'agente.verificar': 'Verificação da minuta',
  'agente.encaminhar': 'Encaminhamento à revisão',
  'worker.entregar': 'Entrega da resposta',
  'relatorio.gerar': 'Geração do relatório',
  'revisao.editar': 'Minuta reescrita',
  'revisao.decidir': 'Decisão sobre a minuta',
  'relatorio.editar': 'Relatório reescrito',
  'relatorio.decidir': 'Decisão sobre o relatório',
  'whatsapp.enviar': 'Envio pelo WhatsApp',
};

export const rotuloDaEtapa = (etapa: string): string =>
  ROTULO_ETAPA[etapa] ?? etapa;
