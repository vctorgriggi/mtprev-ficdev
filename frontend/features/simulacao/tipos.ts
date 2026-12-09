export type Sexo = 'homem' | 'mulher';
export type Categoria = 'geral' | 'professor' | 'policial';
export type Bloco = 'transicao' | 'geral';
export type Media = 'maiores_80' | 'todas';
export type TipoRequisito =
  | 'idade'
  | 'contribuicao'
  | 'magisterio'
  | 'atividade_policial'
  | 'servico_publico'
  | 'cargo'
  | 'pontos';

export interface Duracao {
  anos: number;
  meses: number;
}

export interface PedidoSimulacao {
  nascimento: string;
  sexo: Sexo;
  categoria: Categoria;
  ingressoServicoPublico: string;
  ingressoEstado: string | null;
  ingressoCargo: string;
  contribuicaoAnterior: Duracao;
  tempoEspecificoAnterior: Duracao;
}

/** Tempos em anos com fração; pontos em pontos. */
export interface Requisito {
  tipo: TipoRequisito;
  exigido: number;
  pedagio: number | null;
  atual: number;
  cumprido: boolean;
}

export interface Provento {
  integral: boolean;
  percentual: number | null;
  media: Media | null;
}

export interface Divergencia {
  descricao: string;
  fonte: string;
  cumpreEm: string | null;
}

export interface ResultadoRegra {
  codigo: string;
  nome: string;
  fundamento: string;
  cumpreHoje: boolean;
  cumpreEm: string | null;
  requisitos: Requisito[];
  provento: Provento | null;
  divergencias: Divergencia[];
}

export interface Criterio {
  descricao: string;
  fonte: string;
}

export interface Leitura {
  criterios: Criterio[];
  bloco: Bloco;
  regras: ResultadoRegra[];
  melhorHoje: ResultadoRegra | null;
  maisProxima: ResultadoRegra | null;
}

export interface Simulacao {
  referencia: string;
  compulsoriaEm: string;
  leituras: Leitura[];
  conflitoDeFontes: boolean;
}

export const CATEGORIAS: { valor: Categoria; rotulo: string; dica: string }[] =
  [
    {
      valor: 'geral',
      rotulo: 'Servidor em geral',
      dica: 'Qualquer cargo efetivo fora das duas opções abaixo.',
    },
    {
      valor: 'professor',
      rotulo: 'Professor da educação básica',
      dica: 'Educação infantil, ensino fundamental ou médio.',
    },
    {
      valor: 'policial',
      rotulo: 'Policial civil ou penal, ou agente socioeducativo',
      dica: 'Policiais militares têm sistema próprio e não entram aqui.',
    },
  ];

/** O tempo que conta à parte em cada cargo; null onde só a contribuição conta. */
export const TEMPO_ESPECIFICO: Record<
  Categoria,
  { rotulo: string; dica: string } | null
> = {
  geral: null,
  professor: {
    rotulo: 'Magistério antes do cargo atual',
    dica: 'Em sala de aula ou em direção, coordenação e assessoramento pedagógico na escola.',
  },
  policial: {
    rotulo: 'Atividade policial antes da carreira atual',
    dica: 'Inclui o tempo nas Forças Armadas, na Polícia Militar, nos bombeiros e como agente penitenciário ou socioeducativo.',
  },
};

export const ehSexo = (v: string): v is Sexo => v === 'homem' || v === 'mulher';
export const ehCategoria = (v: string): v is Categoria =>
  CATEGORIAS.some((c) => c.valor === v);
