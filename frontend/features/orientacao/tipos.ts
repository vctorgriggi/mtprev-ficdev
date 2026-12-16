type Papel = 'cidadao' | 'assistente';

export interface Turno {
  papel: Papel;
  texto: string;
}

export type SituacaoOrientacao =
  | 'respondida'
  | 'sem_base'
  | 'esclarecimento'
  | 'andamento'
  | 'pedido'
  | 'fora_do_escopo'
  | 'apoio';

/** Um documento citado, com os lugares dele (página ou seção) que sustentam a resposta. */
export interface FonteOrientacao {
  documento: string;
  titulo: string;
  versao: string | null;
  url: string;
  lugares: string[];
  /** O que a resposta citou do documento, palavra por palavra; a barreira confere a origem. */
  trechos: { lugar: string | null; texto: string }[];
}

export interface Orientacao {
  situacao: SituacaoOrientacao;
  texto: string;
  fontes: FonteOrientacao[];
  servico: { codigo: string; nome: string } | null;
}

// Os mesmos limites de `ConsultaOrientacao` na API.
export const PERGUNTA_MINIMO = 2;
export const PERGUNTA_MAXIMO = 2000;
export const TURNO_MAXIMO = 2000;
export const MAXIMO_DE_TURNOS = 6;
// `fala_maxima_s` em `config.py` da API.
export const FALA_MAXIMA_S = 120;
