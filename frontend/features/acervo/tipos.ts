import type { Tom } from '@/core/lib/tipos';
import type { CodigoServico } from '@/features/servicos/tipos';

export const SITUACOES_NO_INDICE = [
  'pendente',
  'coletado',
  'indexado',
  'desautorizado',
] as const;
export type SituacaoNoIndice = (typeof SITUACOES_NO_INDICE)[number];

export const ACOES_DO_ACERVO = [
  'suspendeu',
  'autorizou',
  'enviou_arquivo',
  'pediu_coleta',
  'pediu_indexacao',
  'concluiu',
  'falhou',
] as const;
export type AcaoDoAcervo = (typeof ACOES_DO_ACERVO)[number];

export type SituacaoVigencia = 'vigente' | 'revogado';

export interface Vigencia {
  texto: string | null;
  situacao: SituacaoVigencia | null;
  fim: string | null;
}

/** A ficha com os 12 campos do enunciado (Final §6), como está no manifesto. */
export interface DocumentoAcervo {
  identificador: string;
  titulo: string;
  orgao: string;
  tipo: string;
  formato: string;
  url: string;
  dataPublicacao: string | null;
  dataAcesso: string;
  versao: string | null;
  vigencia: Vigencia | null;
  servicosRelacionados: CodigoServico[];
  finalidade: string;
}

export interface EstadoNoIndice {
  situacao: SituacaoNoIndice;
  motivo: string | null;
  paginas: number;
  trechos: number;
  suspenso: boolean;
  foraDeVigencia: boolean;
  naFila: boolean;
  arquivo: string | null;
  coletadoEm: string | null;
  indexadoEm: string | null;
}

export interface DocumentoNoAcervo {
  documento: DocumentoAcervo;
  estado: EstadoNoIndice;
  pendenteNaCuradoria: string | null;
  recorte: boolean;
  recebeArquivo: boolean;
}

export interface EventoDoAcervo {
  acao: AcaoDoAcervo;
  detalhe: string | null;
  /** Nenhum quando foi o worker. */
  autor: string | null;
  em: string;
}

export interface FichaDoAcervo extends DocumentoNoAcervo {
  eventos: EventoDoAcervo[];
}

export const IDENTIFICADOR = /^MTPREV-DOC-\d{2,}$/;

/**
 * O que o curador precisa saber de relance, numa palavra: suspenso vence (é a trava de
 * segurança), depois a vigência encerrada, que nenhuma ação do painel desfaz, depois a fila, depois a situação no índice.
 */
export type Estado =
  | 'na_busca'
  | 'suspenso'
  | 'sem_vigencia'
  | 'na_fila'
  | 'coletado'
  | 'pendente'
  | 'fora';

export const ESTADOS: readonly Estado[] = [
  'na_busca',
  'suspenso',
  'sem_vigencia',
  'na_fila',
  'coletado',
  'pendente',
  'fora',
];

export function estadoDe(e: EstadoNoIndice): Estado {
  if (e.suspenso) return 'suspenso';
  if (e.foraDeVigencia) return 'sem_vigencia';
  if (e.naFila) return 'na_fila';
  switch (e.situacao) {
    case 'indexado':
      return 'na_busca';
    case 'coletado':
      return 'coletado';
    case 'pendente':
      return 'pendente';
    case 'desautorizado':
      return 'fora';
  }
}

export const ROTULO_ESTADO: Record<Estado, string> = {
  na_busca: 'Na busca',
  suspenso: 'Suspenso',
  sem_vigencia: 'Fora de vigência',
  na_fila: 'Na fila',
  coletado: 'Coletado, sem índice',
  pendente: 'Pendente',
  fora: 'Fora do manifesto',
};

/** A situação crua do índice, na ficha; mesmas palavras dos estados da lista. */
export const ROTULO_SITUACAO_NO_INDICE: Record<SituacaoNoIndice, string> = {
  pendente: ROTULO_ESTADO.pendente,
  coletado: ROTULO_ESTADO.coletado,
  indexado: 'Indexado',
  desautorizado: ROTULO_ESTADO.fora,
};

export const TOM_ESTADO: Record<Estado, Tom> = {
  na_busca: 'success',
  suspenso: 'danger',
  sem_vigencia: 'warning',
  na_fila: 'info',
  coletado: 'info',
  pendente: 'warning',
  fora: 'neutral',
};

export const ROTULO_VIGENCIA: Record<SituacaoVigencia, string> = {
  vigente: 'Vigente',
  revogado: 'Revogado',
};

export const ROTULO_ACAO: Record<AcaoDoAcervo, string> = {
  suspendeu: 'Suspendeu da busca',
  autorizou: 'Devolveu à busca',
  enviou_arquivo: 'Enviou o arquivo',
  pediu_coleta: 'Pediu a coleta na origem',
  pediu_indexacao: 'Pediu a reindexação',
  concluiu: 'Worker concluiu',
  falhou: 'Worker não concluiu',
};
