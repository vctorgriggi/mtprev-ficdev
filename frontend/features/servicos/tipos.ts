export const CODIGOS_SERVICO = [
  'MTP01',
  'MTP02',
  'MTP03',
  'MTP04',
  'MTP05',
  'MTP06',
  'MTP07',
  'MTP08',
  'MTP09',
  'MTP10',
  'OUTROS',
] as const;
export type CodigoServico = (typeof CODIGOS_SERVICO)[number];

export const ehCodigoServico = (valor: string): valor is CodigoServico =>
  (CODIGOS_SERVICO as readonly string[]).includes(valor);

/**
 * Andamento não vira pedido: a consulta pelo protocolo e a área do segurado respondem na hora,
 * e um pedido gastaria o agente e o tempo de um analista para dizer o mesmo.
 */
export const viraPedido = (codigo: string): boolean => codigo !== 'MTP10';
export const ACOMPANHAR = '/acompanhar';

/** Os serviços que a conversa oferece para pedir, com o que o cartão do pedido mostra. */
export const servicosDoPedido = (servicos: readonly Servico[]) =>
  servicos
    .filter((s) => s.codigo !== 'OUTROS' && viraPedido(s.codigo))
    .map(({ codigo, nome, documentos }) => ({ codigo, nome, documentos }));

export type NomesServico = Partial<Record<CodigoServico, string>>;

export interface Servico {
  codigo: CodigoServico;
  nome: string;
  perguntaExemplo: string;
  quemPode: string | null;
  documentos: string[];
  comoPedir: string[];
  /** Como a fonte oficial escreve; `null` quando não foi localizado. */
  prazo: string | null;
  canais: string[];
  fontes: string[];
  cobertura: 'completa' | 'parcial';
  lacunas: string[];
}
