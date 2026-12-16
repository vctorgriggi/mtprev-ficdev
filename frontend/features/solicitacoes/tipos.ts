import type { Tom } from '@/core/lib/tipos';
import type { Perfil } from '@/features/autenticacao/tipos';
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

/** O que o cidadão vê: a situação interna (revisão, correção, reprovação, erro) aparece como
 * análise. A API decide a etapa (`nucleo/estados.py`); aqui só o rótulo. */
export const ETAPAS = [
  'protocolado',
  'em_analise',
  'aguardando_complementacao',
  'respondido',
] as const;
export type Etapa = (typeof ETAPAS)[number];

export const ROTULO_ETAPA: Record<Etapa, string> = {
  protocolado: 'Protocolado',
  em_analise: 'Em análise',
  aguardando_complementacao: 'Aguardando complementação',
  respondido: 'Respondido',
};

export const TOM_ETAPA: Record<Etapa, Tom> = {
  protocolado: 'info',
  em_analise: 'info',
  aguardando_complementacao: 'warning',
  respondido: 'success',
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

export const PROTOCOLO = /^MTP-\d{4}-\d{6,}$/;

/** O que o cidadão recebe ao abrir o pedido; os dois juntos abrem o andamento. */
export interface PedidoRegistrado {
  protocolo: string;
  codigo: string;
  avisoNoWhatsapp?: AvisoNoWhatsapp;
}

/** O pedido aberto pela conta: a pessoa o acha em Meus pedidos, sem código. */
export type MeuPedidoRegistrado = Omit<PedidoRegistrado, 'codigo'>;

/** Só quando a pessoa informou um número: o link está a caminho, ou não vai sair. */
export type AvisoNoWhatsapp = 'a_caminho' | 'nao_saiu';

export const ehAvisoNoWhatsapp = (valor: unknown): valor is AvisoNoWhatsapp =>
  valor === 'a_caminho' || valor === 'nao_saiu';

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
  perfil: Perfil | null;
  justificativa: string | null;
  em: string;
}

export const DECISOES = [
  'aprovada',
  'em_correcao',
  'aguardando_complementacao',
  'reprovada',
] as const;
export type Decisao = (typeof DECISOES)[number];

export const ROTULO_DECISAO: Record<Decisao, string> = {
  aprovada: 'Aprovar e enviar',
  em_correcao: 'Devolver para correção',
  aguardando_complementacao: 'Pedir complementação',
  reprovada: 'Reprovar',
};

/** Espelha a tabela de transições da API (`nucleo/estados.py`), que é quem decide. */
/** Quem reescreve a minuta; a API (`PUT /solicitacoes/{protocolo}/minuta`) decide. */
export const EDITAM_MINUTA: readonly Perfil[] = [
  'analista_beneficios',
  'coringa',
];

export const DECISOES_DO_PERFIL: Partial<Record<Perfil, readonly Decisao[]>> = {
  analista_beneficios: DECISOES,
  atendente: ['aguardando_complementacao'],
  coringa: DECISOES,
};

/** Quem põe de volta na fila o pedido em erro de processamento; a API decide. */
export const REPROCESSAM: readonly Perfil[] = [
  'atendente',
  'analista_beneficios',
  'coringa',
];

export interface FonteCitada {
  documento: string;
  titulo: string;
  versao: string | null;
  pagina: number | null;
  /** Artigo, ficha ou pergunta, quando o documento não tem página. */
  secao: string | null;
  trecho: string;
}

export interface Verificacao {
  regra: string;
  resultado: 'ok' | 'falhou' | 'inconclusivo';
  detalhe: string;
}

/** O dicionário de resposta (Final §9) na versão que o painel revisa. */
/** De onde o agente tirou um dado: o texto do pedido, um anexo (com página e linha) ou uma base. */
export interface OrigemDoDado {
  tipo: 'texto_solicitacao' | 'anexo' | 'base_segurado' | 'base_solicitacao';
  arquivoSha256: string | null;
  pagina: number | null;
  linha: number | null;
  trecho: string | null;
}

export interface DadoExtraido {
  campo: string;
  valor: string | number | boolean | null;
  origem: OrigemDoDado;
}

export interface Minuta {
  versao: number;
  texto: string | null;
  conclusao: string | null;
  /** O que o agente leu do pedido e dos anexos, cada dado com a origem. */
  dados: DadoExtraido[];
  fontes: FonteCitada[];
  verificacoes: Verificacao[];
  pendencias: string[];
  revisao: {
    decisao: Decisao;
    responsavel: string;
    em: string;
    justificativa: string | null;
    /** No pedido de complementação: o que o solicitante vê. */
    pendencias: string[];
  } | null;
  /** Presente quando um servidor reescreveu a minuta nesta versão. */
  edicao: { responsavel: string; em: string } | null;
}

export interface Anexo {
  id: number;
  sha256: string;
  nome: string;
  tipo: string;
  tamanho: number;
  /** Nulo: veio na abertura do pedido. */
  complementacaoId: number | null;
}

/** O que o solicitante respondeu quando o pedido esperava por ele. */
export interface Complementacao {
  id: number;
  texto: string;
  /** As pendências como ele as viu. */
  pendencias: string[];
  em: string;
}

/** Verificado só no pedido da área do segurado; no portal o CPF é o que a pessoa digitou. */
export interface Solicitante {
  cpf: string;
  verificado: boolean;
  cadastro: { matricula: string; nome: string } | null;
}

export interface SolicitacaoDetalhe extends SolicitacaoResumo {
  texto: string;
  historico: EventoHistorico[];
  anexos: Anexo[];
  complementacoes: Complementacao[];
  minuta: Minuta | null;
  /** Logins de quem escreveu a minuta atual: a API recusa a aprovação deles. */
  autoresDaMinuta: string[];
  solicitante: Solicitante | null;
}

/** O que o cidadão vê com protocolo e código: sem o texto, sem quem mexeu, sem justificativa interna. */
export interface Andamento {
  protocolo: string;
  servico: CodigoServico;
  etapa: Etapa;
  criadaEm: string;
  etapas: { etapa: Etapa; em: string }[];
  /** Só depois de aprovada por um analista e entregue. */
  resposta: string | null;
  fontes: string[];
  pendencias: string[];
  assistente: AssistenteNoPedido;
}

/** Um passo do assistente no pedido, como o solicitante o vê: o que leu e consultou. */
export interface PassoDoAssistente {
  titulo: string;
  detalhe: string | null;
  em: string;
}

export interface AssistenteNoPedido {
  /** A página pergunta de novo enquanto o assistente trabalha. */
  trabalhando: boolean;
  agora: string | null;
  passos: PassoDoAssistente[];
}

/** De quanto em quanto a página de acompanhamento se atualiza enquanto o assistente trabalha. */
export const INTERVALO_DO_ACOMPANHAMENTO_MS = 2000;

export interface NovaSolicitacao {
  servico: CodigoServico;
  texto: string;
  /** DDD e celular, só dígitos. */
  whatsapp: string | null;
  anexos: File[];
}

export interface NovaComplementacao {
  texto: string;
  anexos: File[];
}
