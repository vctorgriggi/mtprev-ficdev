import type { Tom } from '@/core/lib/tipos';
import type { CodigoServico } from '@/features/servicos/tipos';

export const SITUACOES = [
  'recebida',
  'em_processamento',
  'aguardando_complementacao',
  'aguardando_revisao',
  'em_correcao',
  'reprovada',
  'aprovada',
  'respondida',
  'erro_processamento',
] as const;
export type Situacao = (typeof SITUACOES)[number];

export const ehSituacao = (valor: string): valor is Situacao =>
  (SITUACOES as readonly string[]).includes(valor);

export const ROTULO_SITUACAO: Record<Situacao, string> = {
  recebida: 'Recebida',
  em_processamento: 'Em processamento',
  aguardando_complementacao: 'Aguardando complementação',
  aguardando_revisao: 'Aguardando revisão',
  em_correcao: 'Em correção',
  reprovada: 'Reprovada',
  aprovada: 'Aprovada',
  respondida: 'Respondida',
  erro_processamento: 'Erro de processamento',
};

export const TOM_SITUACAO: Record<Situacao, Tom> = {
  recebida: 'info',
  em_processamento: 'info',
  aguardando_complementacao: 'warning',
  aguardando_revisao: 'warning',
  em_correcao: 'warning',
  reprovada: 'danger',
  aprovada: 'success',
  respondida: 'success',
  erro_processamento: 'danger',
};

export const CANAIS = [
  'portal',
  'area_segurado',
  'whatsapp',
  'presencial',
] as const;
export type Canal = (typeof CANAIS)[number];

export const ROTULO_CANAL: Record<Canal, string> = {
  portal: 'Portal',
  area_segurado: 'Área do segurado',
  whatsapp: 'WhatsApp',
  presencial: 'Presencial',
};

export const ATORES = ['sistema', 'agente', 'humano', 'solicitante'] as const;
export type Ator = (typeof ATORES)[number];

export const ROTULO_ATOR: Record<Ator, string> = {
  sistema: 'Sistema',
  agente: 'Agente de IA',
  humano: 'Servidor do MTPrev',
  solicitante: 'Solicitante',
};

export const PROTOCOLO = /^MTP-\d{4}-\d{6}$/;

/** O que o cidadão recebe ao abrir o pedido; os dois juntos abrem o andamento. */
export interface PedidoRegistrado {
  protocolo: string;
  codigo: string;
}

export interface SolicitacaoResumo {
  protocolo: string;
  servico: CodigoServico;
  situacao: Situacao;
  canal: Canal;
  criadaEm: string;
  atualizadaEm: string;
}

export interface EventoHistorico {
  de: Situacao | null;
  para: Situacao;
  ator: Ator;
  perfil: string | null;
  justificativa: string | null;
  em: string;
}

export interface SolicitacaoDetalhe extends SolicitacaoResumo {
  texto: string;
  historico: EventoHistorico[];
}

/** O que o cidadão vê com protocolo e código: sem o texto, sem quem mexeu, sem justificativa interna. */
export interface Andamento {
  protocolo: string;
  servico: CodigoServico;
  situacao: Situacao;
  criadaEm: string;
  etapas: { situacao: Situacao; em: string }[];
}

export interface NovaSolicitacao {
  servico: CodigoServico;
  texto: string;
  cpf: string | null;
}
