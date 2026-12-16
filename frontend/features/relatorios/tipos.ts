import type { Tom } from '@/core/lib/tipos';
import type { Perfil } from '@/features/autenticacao/tipos';
import type { CodigoServico } from '@/features/servicos/tipos';
import type { Situacao } from '@/features/solicitacoes/tipos';

/** Quem gera, edita e decide o relatório; o gestor só lê os aprovados. A API decide. */
export const REVISAM_RELATORIO: readonly Perfil[] = [
  'analista_gestao',
  'coringa',
];

export const SITUACOES_DO_RELATORIO = [
  'em_revisao',
  'em_correcao',
  'reprovado',
  'aprovado',
] as const;
export type SituacaoRelatorio = (typeof SITUACOES_DO_RELATORIO)[number];

export const ROTULO_SITUACAO: Record<SituacaoRelatorio, string> = {
  em_revisao: 'Em revisão',
  em_correcao: 'Em correção',
  reprovado: 'Reprovado',
  aprovado: 'Aprovado',
};

export const TOM_SITUACAO: Record<SituacaoRelatorio, Tom> = {
  em_revisao: 'info',
  em_correcao: 'warning',
  reprovado: 'danger',
  aprovado: 'success',
};

export const DECISOES = ['aprovar', 'solicitar_correcao', 'reprovar'] as const;
export type Decisao = (typeof DECISOES)[number];

export const ROTULO_DECISAO: Record<Decisao, string> = {
  aprovar: 'Aprovar',
  solicitar_correcao: 'Pedir correção',
  reprovar: 'Reprovar',
};

// As mesmas listas de `relatorios/estados.py`: a tela só oferece o que a API aceitaria.
export const DECIDE_EM: readonly SituacaoRelatorio[] = ['em_revisao'];
export const EDITA_EM: readonly SituacaoRelatorio[] = [
  'em_revisao',
  'em_correcao',
];
export const REGERA_EM: readonly SituacaoRelatorio[] = [
  'em_correcao',
  'reprovado',
];

export const SITUACOES_DO_ATENDIMENTO = [
  'resolvido',
  'nao_resolvido',
  'nao_informado',
] as const;
export type SituacaoAtendimento = (typeof SITUACOES_DO_ATENDIMENTO)[number];

export const ROTULO_ATENDIMENTO: Record<SituacaoAtendimento, string> = {
  resolvido: 'Resolvido',
  nao_resolvido: 'Não resolvido',
  nao_informado: 'Sem desfecho informado',
};

/**
 * O recorte dos indicadores: meses inteiros (AAAA-MM-DD), o par do atendimento (assunto e
 * situação) e o par da solicitação (serviço e situação do pedido).
 */
export interface Filtros {
  de: string | null;
  ate: string | null;
  categoria: string | null;
  situacao: SituacaoAtendimento | null;
  servico: CodigoServico | null;
  situacaoSolicitacao: Situacao | null;
}

export type TipoColuna = 'mes' | 'texto' | 'inteiro' | 'taxa';
export type Valor = string | number | null;

export interface Quadro {
  nome: string;
  titulo: string;
  descricao: string;
  colunas: { nome: string; titulo: string; tipo: TipoColuna }[];
  linhas: Record<string, Valor>[];
  denominador: string;
  tratamento: string;
}

export interface ResumoRelatorio {
  id: number;
  situacao: SituacaoRelatorio;
  filtros: Filtros;
  versaoDados: string;
  versaoAtual: number;
  criadoPor: string;
  criadoEm: string;
  atualizadoEm: string;
}

export interface Versao {
  numero: number;
  texto: string;
  doAgente: boolean;
  editadoPor: string | null;
  alertas: string[];
  criadaEm: string;
}

export interface Revisao {
  versao: number;
  decisao: Decisao;
  justificativa: string | null;
  revisor: string;
  em: string;
}

export interface Relatorio extends ResumoRelatorio {
  texto: string;
  alertas: string[];
  quadros: Quadro[];
  /** Logins de quem gerou ou escreveu o texto atual: a API recusa a aprovação deles. */
  autores: string[];
  versoes: Versao[];
  revisoes: Revisao[];
}

/** O id na URL: só número entra na consulta à API. */
export const ID_RELATORIO = /^[1-9]\d{0,9}$/;

/** A chave que a tela dá à geração, para acompanhar os passos antes de o relatório existir. */
export const GERACAO = /^[0-9a-f]{32}$/;
export const novaGeracao = (): string =>
  crypto.randomUUID().replaceAll('-', '');
